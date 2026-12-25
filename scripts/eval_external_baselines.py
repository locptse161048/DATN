"""
eval_external_baselines.py — Chạy ClamAV + LightGBM trên CÙNG tập ngoài (URLhaus).

Mục đích: lấp hai ô "chưa đo" trong bảng kết luận của `docs/EXPERIMENT_BASELINE.md`.
Model ảnh đã có recall trên URLhaus (0,8143) và phân tích theo họ; giờ đo nốt hai baseline
trên ĐÚNG 70 mẫu đó để so sánh công bằng.

Tập ngoài chỉ có malware -> chỉ đo **Recall** (không Precision/AUC). Xuất thêm bảng theo HỌ
để đối chiếu hiện tượng ConnectWise (RMM hợp pháp bị lạm dụng) và CoinMiner (loại mới).

CHẠY TRONG KALI (cần PE thô + clamscan):
    python3 scripts/eval_external_baselines.py
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


# ------------------------------------------------------------------ ClamAV
def run_clamav(paths: list[str], batch: int = 300) -> set[str]:
    flagged: set[str] = set()
    pat = re.compile(r"^(?P<path>.+?):\s+(?P<sig>.+?)\s+FOUND$")
    for i in range(0, len(paths), batch):
        chunk = paths[i:i + batch]
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                         encoding="utf-8") as tf:
            tf.write("\n".join(chunk)); lf = tf.name
        proc = subprocess.run(
            ["clamscan", f"--file-list={lf}", "--no-summary", "--infected"],
            capture_output=True, text=True)
        Path(lf).unlink(missing_ok=True)
        for line in proc.stdout.splitlines():
            m = pat.match(line.strip())
            if m:
                flagged.add(m.group("path"))
    return flagged


# ------------------------------------------------------------------ LightGBM
def run_lightgbm(rows: list[dict], model_path: Path, thr: float):
    try:
        import lightgbm as lgb
    except ImportError:
        print("  [!] Thiếu lightgbm -> bỏ qua baseline này."); return None, None
    from baseline_ember_features import extract           # noqa: E402

    X, keep, n_fail = [], [], 0
    t0 = time.time()
    for i, r in enumerate(rows, 1):
        p = ROOT / r["path"]
        if not p.is_file():
            continue
        try:
            v, ok = extract(p)
        except Exception:
            continue
        X.append(v); keep.append(r); n_fail += (not ok)
        if i % 20 == 0:
            print(f"    trích đặc trưng {i}/{len(rows)} | {time.time()-t0:.0f}s")
    if not X:
        return None, None
    booster = lgb.Booster(model_file=str(model_path))
    prob = booster.predict(np.vstack(X))
    print(f"    PE parse lỗi: {n_fail}/{len(keep)}")
    return keep, (prob >= thr).astype(int)


# ------------------------------------------------------------------ báo cáo
def per_family(rows: list[dict], pred) -> dict:
    tot, hit = collections.Counter(), collections.Counter()
    for r, p in zip(rows, pred):
        f = r.get("family") or "(không rõ)"
        tot[f] += 1; hit[f] += int(p)
    return {f: (hit[f], tot[f]) for f in tot}


def main() -> None:
    ap = argparse.ArgumentParser(description="ClamAV + LightGBM trên tập ngoài URLhaus.")
    ap.add_argument("--input", type=Path,
                    default=ROOT / "data/interim/external_urlhaus.csv")
    ap.add_argument("--lgbm-model", type=Path,
                    default=ROOT / "results/baseline/lightgbm_model.txt")
    ap.add_argument("--lgbm-metrics", type=Path,
                    default=ROOT / "results/baseline/lightgbm_test_metrics.json")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/external")
    ap.add_argument("--tag", default="urlhaus")
    ap.add_argument("--skip-clamav", action="store_true",
                    help="Bỏ qua ClamAV (đã đo rồi) — chỉ chạy lại LightGBM.")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.input, encoding="utf-8")))
    print(f"Tập ngoài: {len(rows)} mẫu (toàn malware -> chỉ đo Recall)\n")

    res = {"n_samples": len(rows), "source": args.tag}

    # --- ClamAV ---
    print("[1/2] ClamAV...")
    paths = [str(ROOT / r["path"]) for r in rows]
    t0 = time.time()
    flagged = set() if args.skip_clamav else run_clamav(paths)
    pred_clam = [1 if str(ROOT / r["path"]) in flagged else 0 for r in rows]
    rec_clam = sum(pred_clam) / len(rows)
    res["clamav"] = {"recall": rec_clam, "detected": sum(pred_clam),
                     "missed": len(rows) - sum(pred_clam),
                     "seconds": round(time.time() - t0, 1)}
    print(f"  Recall = {rec_clam:.4f} ({sum(pred_clam)}/{len(rows)})\n")

    # --- LightGBM ---
    print("[2/2] EMBER-style + LightGBM...")
    thr = 0.5
    if args.lgbm_metrics.exists():
        thr = json.loads(args.lgbm_metrics.read_text(encoding="utf-8")).get("threshold", 0.5)
    print(f"  Ngưỡng (chọn trên val của test nội bộ): {thr}")
    keep, pred_lgb = (None, None)
    if args.lgbm_model.exists():
        keep, pred_lgb = run_lightgbm(rows, args.lgbm_model, thr)
    else:
        print(f"  [!] Không thấy {args.lgbm_model}")
    if pred_lgb is not None:
        rec_lgb = float(pred_lgb.sum()) / len(pred_lgb)
        res["lightgbm"] = {"recall": rec_lgb, "detected": int(pred_lgb.sum()),
                           "missed": int(len(pred_lgb) - pred_lgb.sum()),
                           "threshold": thr, "n_scored": len(pred_lgb)}
        print(f"  Recall = {rec_lgb:.4f} ({int(pred_lgb.sum())}/{len(pred_lgb)})")

    # --- bảng theo họ ---
    fam_clam = per_family(rows, pred_clam)
    fam_lgb = per_family(keep, pred_lgb) if pred_lgb is not None else {}
    res["per_family"] = {f: {"clamav": list(fam_clam[f]),
                             "lightgbm": list(fam_lgb.get(f, (0, 0)))}
                         for f in fam_clam}

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / f"external_{args.tag}_baselines.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # dự đoán TỪNG MẪU -> cần cho kiểm định ghép cặp (McNemar) với model ảnh
    lgb_by_sha = {}
    if pred_lgb is not None:
        lgb_by_sha = {r["sha256"].lower(): int(p) for r, p in zip(keep, pred_lgb)}
    with open(args.out_dir / f"external_{args.tag}_baseline_preds.csv", "w",
              newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sha256", "family", "pred_clamav", "pred_lightgbm"])
        for r, pc in zip(rows, pred_clam):
            sha = r["sha256"].lower()
            w.writerow([sha, r.get("family") or "", pc,
                        lgb_by_sha.get(sha, "")])

    print(f"\n=== RECALL TRÊN NGUỒN NGOÀI ({args.tag}, {len(rows)} mẫu) ===")
    print(f"  ClamAV                 : {res['clamav']['recall']:.4f}")
    if "lightgbm" in res:
        print(f"  EMBER-style + LightGBM : {res['lightgbm']['recall']:.4f}")

    # số của model ảnh: đọc từ file kết quả thật, KHÔNG hardcode
    img = args.out_dir / f"external_{args.tag}_metrics.json"
    if img.exists():
        m = json.loads(img.read_text(encoding="utf-8"))
        n_img = m.get("n_samples", 0)
        if n_img == len(rows):
            print(f"  Ảnh 3 kênh ({m.get('model','?')}) : {m.get('recall', 0):.4f}")
        else:
            print(f"  Ảnh 3 kênh             : CŨ ({n_img} mẫu, không phải {len(rows)})"
                  f" -> chạy lại eval_external.py")
    else:
        print(f"  Ảnh 3 kênh             : CHƯA ĐO -> chạy scripts/eval_external.py")

    print(f"\n=== THEO HỌ ===")
    print(f"{'Họ':22s}{'ClamAV':>14s}{'LightGBM':>14s}{'tổng':>7s}")
    for f, (h, t) in sorted(fam_clam.items(), key=lambda kv: -kv[1][1]):
        hl, tl = fam_lgb.get(f, (0, 0))
        s_l = f"{hl}/{tl}" if tl else "—"
        print(f"{f:22s}{f'{h}/{t}':>14s}{s_l:>14s}{t:>7d}")
    print(f"\n→ {args.out_dir}/external_{args.tag}_baselines.json")


if __name__ == "__main__":
    main()
