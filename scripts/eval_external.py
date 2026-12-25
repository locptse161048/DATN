"""
eval_external.py — Đánh giá model PHÁT HIỆN trên tập NGOÀI (nguồn chưa từng train).

Trả lời câu hỏi: model đạt F1 ~0,98 trên test nội bộ — nhưng gặp mã độc từ **kho hoàn
toàn khác** (URLhaus — payload đang phát tán ngoài đời) thì bắt được bao nhiêu phần trăm?

Vì tập ngoài **toàn malware** (không có benign) nên chỉ đo được **RECALL** (tỉ lệ bắt
được) — KHÔNG có Precision/Specificity/ROC-AUC. Đó đúng là chỉ số ta cần: đo mức BỎ LỌT.

Tiền xử lý: dùng LẠI đúng pipeline đã train (ảnh 3 kênh 224, chuẩn hoá per-channel từ
`channel_stats.json`) — sai một mảnh là kết quả rác (xem docs/MODEL_HANDOFF.md).

Chạy TRƯỚC:
    python3 scripts/preprocess.py --input data/interim/external_urlhaus.csv \\
        --sizes 224 --channel-mode full --skip-existing

Usage:
    python3 scripts/eval_external.py \\
        --ckpt experiments/detect_densenet121_224_clean_s42_.../best.pt
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.models.factory import build_model                      # noqa: E402

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def load_model(ckpt_path: Path):
    ck = torch.load(ckpt_path, map_location=DEVICE, weights_only=False)
    cfg = ck.get("config", ck.get("cfg", {}))
    mcfg = cfg.get("model", {})
    name = mcfg.get("name", "densenet121")
    model = build_model(name, num_classes=2, pretrained=False,
                        in_chans=mcfg.get("in_chans", 3))
    model.load_state_dict(ck["model_state"])
    model.eval().to(DEVICE)
    return model, name


def main() -> None:
    ap = argparse.ArgumentParser(description="Đánh giá model detect trên tập ngoài.")
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--input", type=Path, default=ROOT / "data/interim/external_urlhaus.csv")
    ap.add_argument("--tag", default="urlhaus", help="Tên nguồn để đặt tên file kết quả.")
    ap.add_argument("--image-root", type=Path, default=ROOT / "data/processed/224")
    ap.add_argument("--stats", type=Path, default=ROOT / "data/interim/channel_stats.json")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/external")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--threshold", type=float, default=0.5,
                    help="P(malware) >= thr -> malware (hoà -> malware, an toàn hơn argmax).")
    ap.add_argument("--by", default=None,
                    help="Cột để tách kết quả (vd 'source', 'family'). "
                         "BẮT BUỘC dùng khi CSV trộn nhiều nguồn — xem make_combined_external.py.")
    args = ap.parse_args()

    st = json.loads(args.stats.read_text(encoding="utf-8"))
    mean = np.array(st["mean"], dtype=np.float32).reshape(3, 1, 1)
    std = np.array(st["std"], dtype=np.float32).reshape(3, 1, 1)

    rows = list(csv.DictReader(open(args.input, encoding="utf-8")))
    print(f"Tập ngoài: {len(rows)} mẫu | thiết bị: {DEVICE}")

    # cảnh báo nếu CSV trộn nhiều nguồn mà không tách -> con số gộp gây hiểu nhầm
    srcs = {r.get("source", "") for r in rows}
    if len(srcs) > 1 and args.by is None:
        print(f"\n[!] CSV chứa {len(srcs)} nguồn: {', '.join(sorted(srcs))}")
        print("[!] Recall GỘP sẽ bị nguồn đông mẫu áp đảo và KHÔNG dùng được cho báo cáo.")
        print("[!] Chạy lại với --by source.\n")

    model, mname = load_model(args.ckpt)
    print(f"Model: {mname} | {args.ckpt.parent.name}")

    shas, probs, missing = [], [], 0
    batch_imgs, batch_shas = [], []
    t0 = time.time()

    def flush():
        if not batch_imgs:
            return
        x = torch.from_numpy(np.stack(batch_imgs)).to(DEVICE)
        with torch.no_grad():
            p = torch.softmax(model(x), dim=1)[:, 1].cpu().numpy()
        probs.extend(p.tolist()); shas.extend(batch_shas)
        batch_imgs.clear(); batch_shas.clear()

    for i, r in enumerate(rows, 1):
        sha = r["sha256"].lower()
        p = args.image_root / sha[:2] / f"{sha}.png"
        if not p.exists():
            missing += 1
            continue
        a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0
        a = np.transpose(a, (2, 0, 1))
        batch_imgs.append((a - mean) / std); batch_shas.append(sha)
        if len(batch_imgs) >= args.batch_size:
            flush()
        if i % 200 == 0:
            print(f"  {i}/{len(rows)} | {time.time()-t0:.0f}s")
    flush()

    probs_a = np.array(probs)
    pred = (probs_a >= args.threshold).astype(int)
    n = len(pred)
    tp = int(pred.sum())            # nhãn thật đều = 1 (malware)
    fn = n - tp
    recall = tp / n if n else 0.0

    res = {
        "model": mname, "ckpt": str(args.ckpt),
        "source": f"{args.tag} (ngoài, không trùng mẫu đã train)",
        "n_samples": n, "n_missing_image": missing,
        "threshold": args.threshold,
        "detected_malware": tp, "missed": fn,
        "recall": recall,
        "mean_prob_malware": float(probs_a.mean()) if n else 0.0,
        "note": "Tập chỉ có malware -> chỉ đo Recall; không có Precision/AUC.",
    }
    # phân bố độ tự tin: model 'chắc' hay 'lưỡng lự'?
    for lo, hi in [(0.0, 0.1), (0.1, 0.5), (0.5, 0.9), (0.9, 1.01)]:
        res[f"prob_{lo}-{hi}"] = int(((probs_a >= lo) & (probs_a < hi)).sum())

    # tách theo nhóm (nguồn/họ) — con số dùng cho báo cáo
    groups: dict[str, list[int]] = {}
    if args.by:
        key = {r["sha256"].lower(): (r.get(args.by) or "(trống)") for r in rows}
        for s, q in zip(shas, pred):
            groups.setdefault(key.get(s, "(trống)"), []).append(int(q))
        res["by"] = args.by
        res["groups"] = {g: {"n": len(v), "detected": sum(v),
                             "recall": sum(v) / len(v)} for g, v in groups.items()}

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / f"external_{args.tag}_metrics.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(args.out_dir / f"external_{args.tag}_preds.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["sha256", "prob_malware", "pred"])
        for s, p_, q in zip(shas, probs, pred):
            w.writerow([s, f"{p_:.6f}", int(q)])

    print(f"\n=== KẾT QUẢ TRÊN NGUỒN NGOÀI ({args.tag}) ===")
    print(f"  Số mẫu           : {n}   (thiếu ảnh: {missing})")
    print(f"  Bắt được         : {tp}")
    print(f"  BỎ LỌT           : {fn}")
    print(f"  RECALL           : {recall:.4f}")
    print(f"  P(malware) trung bình: {res['mean_prob_malware']:.4f}")
    print("\n  Phân bố độ tự tin:")
    for lo, hi in [(0.0, 0.1), (0.1, 0.5), (0.5, 0.9), (0.9, 1.01)]:
        k = f"prob_{lo}-{hi}"
        print(f"    {lo:.1f}–{hi:.1f}: {res[k]:5d}  "
              f"({res[k]/max(1,n)*100:5.1f}%)")
    if groups:
        print(f"\n  === TÁCH THEO '{args.by}' (dùng con số NÀY cho báo cáo) ===")
        print(f"  {args.by:26s}{'n':>7s}{'bắt':>7s}{'recall':>9s}")
        for g, v in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            print(f"  {g:26s}{len(v):>7d}{sum(v):>7d}{sum(v)/len(v):>9.4f}")
        print("\n  → Recall tổng ở trên là con số GỘP, chỉ để tham khảo:"
              " nguồn đông mẫu sẽ áp đảo.")

    print(f"\n  SO SÁNH: recall trên test NỘI BỘ ≈ 0,976–0,980")
    print(f"           recall trên nguồn NGOÀI = {recall:.4f}  "
          f"({(recall-0.978)*100:+.1f} điểm)")
    print(f"\n→ {args.out_dir}/external_{args.tag}_metrics.json")


if __name__ == "__main__":
    main()
