"""
dedup_near_duplicates.py — Gom cụm mẫu GẦN trùng lặp trong tập kiểm chứng ngoài.

VÌ SAO CẦN: dự án dedup bằng SHA-256, nhưng các biến thể của **cùng một chương trình** chỉ
chênh nhau vài chục byte (vd ConnectWise ScreenConnect: cùng client, khác cấu hình relay
nhúng) -> SHA-256 khác hoàn toàn, dedup không bắt được. Hệ quả: 70 mẫu URLhaus thực chất chỉ
là **41 chương trình phân biệt**, làm recall bị chi phối bởi việc một chiến dịch tình cờ phát
tán bao nhiêu biến thể trong ngày lấy mẫu.

Tiêu chí gom cụm (giao của cả hai, cố tình chặt để tránh gom nhầm):
  - cosine giữa hai ảnh 3 kênh 224x224 > --cos   (mặc định 0,999)
  - chênh lệch kích thước file < --size-tol      (mặc định 5%)

Usage:
    python3 scripts/dedup_near_duplicates.py
    python3 scripts/dedup_near_duplicates.py --preds results/external/external_urlhaus_preds.csv
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def load_vec(sha: str, image_root: Path) -> np.ndarray | None:
    p = image_root / sha[:2] / f"{sha}.png"
    if not p.exists():
        return None
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32).ravel() / 255.0
    n = np.linalg.norm(a)
    return a / n if n else None


def main() -> None:
    ap = argparse.ArgumentParser(description="Gom cụm mẫu gần trùng lặp.")
    ap.add_argument("--input", type=Path,
                    default=ROOT / "data/interim/external_urlhaus.csv")
    ap.add_argument("--preds", type=Path,
                    default=ROOT / "results/external/external_urlhaus_preds.csv",
                    help="Tuỳ chọn — để tính thêm recall theo cụm.")
    ap.add_argument("--image-root", type=Path, default=ROOT / "data/processed/224")
    ap.add_argument("--cos", type=float, default=0.999)
    ap.add_argument("--size-tol", type=float, default=0.05)
    ap.add_argument("--out", type=Path,
                    default=ROOT / "results/external/near_duplicate_clusters.json")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.input, encoding="utf-8")))
    items = []
    for r in rows:
        v = load_vec(r["sha256"].lower(), args.image_root)
        if v is not None:
            items.append((r, v))
    print(f"Đọc {len(items)}/{len(rows)} mẫu có ảnh.")

    clusters: list[list[tuple[dict, np.ndarray]]] = []
    for r, v in items:
        for c in clusters:
            r0, v0 = c[0]
            s, s0 = int(r["size"]), int(r0["size"])
            if abs(s - s0) / max(s, s0) < args.size_tol and float(v @ v0) > args.cos:
                c.append((r, v))
                break
        else:
            clusters.append([(r, v)])

    pred = {}
    if args.preds.exists():
        pred = {x["sha256"].lower(): int(x["pred"])
                for x in csv.DictReader(open(args.preds, encoding="utf-8"))}

    print(f"\n{len(items)} mẫu  ->  {len(clusters)} chương trình phân biệt\n")
    out = []
    for c in sorted(clusters, key=len, reverse=True):
        fam = c[0][0].get("family") or "(không rõ)"
        shas = [r["sha256"].lower() for r, _ in c]
        hits = sum(pred.get(s, 0) for s in shas) if pred else None
        out.append({"family": fam, "size": int(c[0][0]["size"]),
                    "n": len(c), "detected": hits, "sha256": shas})
        if len(c) > 1:
            extra = f" | model bắt {hits}/{len(c)}" if hits is not None else ""
            print(f"  cụm {len(c):2d} mẫu | {fam:14s} | ~{int(c[0][0]['size']):>9,d} B{extra}")
    print(f"  ... và {sum(1 for c in clusters if len(c) == 1)} mẫu đơn lẻ")

    if pred:
        by_sample = sum(pred.get(r["sha256"].lower(), 0) for r, _ in items)
        by_cluster = sum(1 for c in clusters
                         if sum(pred.get(r["sha256"].lower(), 0) for r, _ in c) * 2 >= len(c))
        print(f"\nRecall theo MẪU : {by_sample}/{len(items)} = {by_sample/len(items):.3f}")
        print(f"Recall theo CỤM : {by_cluster}/{len(clusters)} = {by_cluster/len(clusters):.3f}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n→ {args.out}")


if __name__ == "__main__":
    main()
