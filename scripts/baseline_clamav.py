"""
baseline_clamav.py — BASELINE 1: ClamAV (phát hiện dựa trên CHỮ KÝ).

So sánh với model ảnh 3 kênh trên CÙNG tập test (`split_clean_test.csv`).

Cách làm:
  - Đọc split test -> nối sha256 với `labels_clean.csv` để lấy đường dẫn PE thô.
  - Gọi `clamscan --file-list` (nạp CSDL 1 LẦN cho cả lô -> nhanh hơn quét từng file).
  - File bị gắn cờ (FOUND) = dự đoán MALWARE (1); còn lại = BENIGN (0).
  - Tính Accuracy / Precision / Recall / F1 + confusion matrix.

LƯU Ý PHƯƠNG PHÁP (ghi vào báo cáo):
  * ClamAV KHÔNG cho điểm xác suất -> KHÔNG tính được ROC-AUC, chỉ có 1 điểm vận hành.
  * ClamAV không "train" -> chỉ chạy trên test; không dùng train/val.
  * Tập benign gồm phần mềm hệ thống/phổ biến -> mọi phương pháp đều có specificity rất
    cao; khác biệt giữa các phương pháp thể hiện chủ yếu ở RECALL.

CHẠY TRONG KALI (cần PE thô):
    sudo freshclam                     # cập nhật CSDL virus (làm 1 lần)
    python3 scripts/baseline_clamav.py
    python3 scripts/baseline_clamav.py --split val     # nếu muốn thêm tập khác
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_paths(split_csv: Path, labels_csv: Path) -> list[dict]:
    """Nối sha256 (split) -> path PE thô (labels_clean)."""
    meta = {}
    with open(labels_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            meta[r["sha256"].lower()] = r["path"]

    rows, miss = [], 0
    with open(split_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            sha = r["sha256"].lower()
            p = meta.get(sha)
            if not p:
                miss += 1
                continue
            fp = ROOT / p
            if not fp.exists():                       # đường dẫn đổi -> dò theo tên
                found = next(ROOT.joinpath("data/raw").rglob(f"{sha}*"), None)
                if found is None:
                    miss += 1
                    continue
                fp = found
            rows.append({"sha256": sha, "label": int(r["label"]),
                         "source": r.get("source", ""), "path": str(fp)})
    if miss:
        print(f"[!] Bỏ qua {miss} mẫu không tìm thấy file PE")
    return rows


def run_clamscan(paths: list[str], batch: int = 500) -> set[str]:
    """Trả về tập đường dẫn bị ClamAV gắn cờ. Dùng --file-list để nạp CSDL 1 lần/lô."""
    flagged: set[str] = set()
    pat = re.compile(r"^(?P<path>.+?):\s+(?P<sig>.+?)\s+FOUND$")

    for i in range(0, len(paths), batch):
        chunk = paths[i:i + batch]
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                         encoding="utf-8") as tf:
            tf.write("\n".join(chunk))
            listfile = tf.name
        t0 = time.time()
        # --no-summary: bớt nhiễu; --infected: chỉ in file nhiễm
        proc = subprocess.run(
            ["clamscan", f"--file-list={listfile}", "--no-summary", "--infected"],
            capture_output=True, text=True,
        )
        Path(listfile).unlink(missing_ok=True)
        for line in proc.stdout.splitlines():
            m = pat.match(line.strip())
            if m:
                flagged.add(m.group("path"))
        print(f"  lô {i//batch + 1}: {len(chunk)} file, "
              f"{len(flagged)} gắn cờ (cộng dồn), {time.time()-t0:.0f}s")
    return flagged


def metrics(y_true: list[int], y_pred: list[int]) -> dict:
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn,
            "accuracy": (tp + tn) / len(y_true),
            "precision": prec, "recall": rec, "f1": f1,
            "specificity": tn / (tn + fp) if tn + fp else 0.0}


def main() -> None:
    ap = argparse.ArgumentParser(description="Baseline ClamAV trên tập test detect.")
    ap.add_argument("--split", default="test", choices=["train", "val", "test"])
    ap.add_argument("--split-prefix", default="split_clean")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/baseline")
    ap.add_argument("--batch", type=int, default=500)
    args = ap.parse_args()

    split_csv = ROOT / f"data/interim/{args.split_prefix}_{args.split}.csv"
    rows = load_paths(split_csv, args.labels)
    print(f"Tổng {len(rows)} mẫu "
          f"(malware {sum(r['label'] for r in rows)}, "
          f"benign {sum(1 for r in rows if r['label'] == 0)})")

    print("Đang quét ClamAV...")
    t0 = time.time()
    flagged = run_clamscan([r["path"] for r in rows], args.batch)
    elapsed = time.time() - t0

    for r in rows:
        r["pred"] = 1 if r["path"] in flagged else 0

    m = metrics([r["label"] for r in rows], [r["pred"] for r in rows])
    m["n_samples"] = len(rows)
    m["scan_seconds"] = round(elapsed, 1)
    m["ms_per_file"] = round(elapsed * 1000 / len(rows), 1)
    m["note"] = "ClamAV không cho điểm xác suất -> không có ROC-AUC"

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / f"clamav_{args.split}_metrics.json").write_text(
        json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")

    with open(args.out_dir / f"clamav_{args.split}_preds.csv", "w",
              newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sha256", "label", "pred", "source"])
        for r in rows:
            w.writerow([r["sha256"], r["label"], r["pred"], r["source"]])

    print("\n=== KẾT QUẢ ClamAV ===")
    for k in ["accuracy", "precision", "recall", "f1", "specificity"]:
        print(f"  {k:12s}: {m[k]:.4f}")
    print(f"  TP={m['TP']} FP={m['FP']} FN={m['FN']} TN={m['TN']}")
    print(f"  Tốc độ: {m['ms_per_file']} ms/file")
    print(f"→ {args.out_dir}/clamav_{args.split}_metrics.json")

    # FN theo nguồn: cho biết ClamAV bỏ lọt malware ở kho nào
    fn_src: dict[str, int] = {}
    for r in rows:
        if r["label"] == 1 and r["pred"] == 0:
            fn_src[r["source"]] = fn_src.get(r["source"], 0) + 1
    if fn_src:
        print("\n  Bỏ lọt (FN) theo nguồn:")
        for k, v in sorted(fn_src.items(), key=lambda t: -t[1]):
            print(f"    {k:24s} {v}")


if __name__ == "__main__":
    main()
