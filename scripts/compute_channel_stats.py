"""compute_channel_stats.py — Tính mean/std per-channel trên tập train của 1 split.
Usage: python scripts/compute_channel_stats.py --split data/interim/family_split_train.csv --out data/interim/channel_stats_family.json
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--image-root", default="data/processed")
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--ignore-image-path", action="store_true",
                    help="Bỏ qua cột image_path trong CSV, luôn dựng từ image_root/img_size "
                         "(dùng khi CSV trỏ ảnh 448 nhưng muốn tính trên ảnh width khác, vd 512).")
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.split, encoding="utf-8")))
    n = 0
    s = np.zeros(3); ss = np.zeros(3)
    for r in rows:
        sha = r["sha256"]
        if args.ignore_image_path:
            p = f"{args.image_root}/{args.img_size}/{sha[:2]}/{sha}.png"
        else:
            p = r.get("image_path") or f"{args.image_root}/{args.img_size}/{sha[:2]}/{sha}.png"
        if not Path(p).exists():
            p = f"{args.image_root}/{args.img_size}/{sha[:2]}/{sha}.png"
        try:
            a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64) / 255.0  # HxWx3
        except Exception:
            continue
        s += a.reshape(-1, 3).sum(0)
        ss += (a.reshape(-1, 3) ** 2).sum(0)
        n += a.shape[0] * a.shape[1]
    mean = s / n
    std = np.sqrt(np.maximum(ss / n - mean ** 2, 1e-12))
    out = {"mean": mean.tolist(), "std": std.tolist(), "n_images": len(rows), "n_pixels": int(n)}
    json.dump(out, open(args.out, "w"), indent=2)
    print("mean =", [round(x, 4) for x in out["mean"]])
    print("std  =", [round(x, 4) for x in out["std"]])
    print("->", args.out)

if __name__ == "__main__":
    main()
