"""
make_family_split.py — Chia CSV cho bài toán PHÂN LOẠI HỌ (S5.4, Phương án B).

Từ labels_clean.csv (malware) -> family_split_{train,val,test}.csv + family_map.json.

Thiết kế (Phương án B — chốt 2026-07-27, xem docs/EXPERIMENT_FAMILY.md):
  * CHỈ malware (label=1). Benign không tham gia.
  * Family: figshare/Bazaar giữ nguyên; RAT tách theo THƯ MỤC builder.
    Alias: Heodo->Emotet, njrat(Bazaar)->NjRat.
  * Giữ lớp >= MIN_PER_CLASS (150) -> 16 lớp.
  * Cap MAX_PER_CLASS (mặc định 1000, seed) để giảm mất cân bằng.
  * Loại các hash trong demo_holdout.csv (để demo trung thực).
  * Stratified theo family (70/15/15), KHÔNG group theo builder (builder giờ LÀ lớp).
  * Cột `label` = class_id (0..15) để train.py dùng với num_classes=16.

Usage:
    python scripts/make_family_split.py --preview
    python scripts/make_family_split.py
"""

from __future__ import annotations
import argparse, csv, json, os, random, re
from collections import Counter, defaultdict
from pathlib import Path

INTERIM = Path("data/interim")
MIN_PER_CLASS = 150
MAX_PER_CLASS = 1000
SEED = 42
IMG_DIR = Path("data/processed/224")


def fam_of(r):
    if r["source"] == "RAT":
        m = re.search(r"/RAT/([^/]+)/", r["path"].replace("\\", "/"))
        return m.group(1) if m else None
    f = r["family"]
    if f == "Heodo":
        return "Emotet"
    if f == "njrat":
        return "NjRat"
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--min-per-class", type=int, default=MIN_PER_CLASS)
    ap.add_argument("--max-per-class", type=int, default=MAX_PER_CLASS)
    args = ap.parse_args()
    rng = random.Random(SEED)

    demo = set()
    dp = INTERIM / "demo_holdout.csv"
    if dp.exists():
        demo = {r["sha256"] for r in csv.DictReader(open(dp))}

    mal = [r for r in csv.DictReader(open(INTERIM / "labels_clean.csv")) if r["label"] == "1"]
    # gán family, loại demo
    by_fam = defaultdict(list)
    for r in mal:
        if r["sha256"] in demo:
            continue
        f = fam_of(r)
        if f:
            by_fam[f].append(r)

    # giữ lớp >=min, cap <=max
    keep = {f: rows for f, rows in by_fam.items() if len(rows) >= args.min_per_class}
    classes = sorted(keep)                              # thứ tự ổn định
    cls_id = {f: i for i, f in enumerate(classes)}

    capped = {}
    for f in classes:
        rows = keep[f][:]
        rng.shuffle(rows)
        capped[f] = rows[:args.max_per_class]

    # stratified split 70/15/15 theo family
    splits = {"train": [], "val": [], "test": []}
    for f in classes:
        rows = capped[f][:]
        rng.shuffle(rows)
        n = len(rows); ntr = int(n * 0.70); nva = int(n * 0.15)
        parts = {"train": rows[:ntr], "val": rows[ntr:ntr + nva], "test": rows[ntr + nva:]}
        for s, rr in parts.items():
            for r in rr:
                splits[s].append((r, f))

    # thống kê + ảnh
    print("=== PHÂN LOẠI HỌ — Phương án B ===")
    print(f"Lớp giữ (>={args.min_per_class}, cap {args.max_per_class}): {len(classes)}")
    have_img = 0; total = 0
    print(f"{'family':18}{'train':>7}{'val':>6}{'test':>6}{'tổng':>7}")
    per = {f: Counter() for f in classes}
    for s in ["train", "val", "test"]:
        for r, f in splits[s]:
            per[f][s] += 1
    for f in classes:
        c = per[f]; tot = sum(c.values())
        print(f"{f:18}{c['train']:>7}{c['val']:>6}{c['test']:>6}{tot:>7}")
    # đếm ảnh có sẵn
    allrows = [r for s in splits for r, f in splits[s]]
    for r in allrows:
        total += 1
        p = IMG_DIR / r["sha256"][:2] / (r["sha256"] + ".png")
        if p.exists():
            have_img += 1
    print(f"\nTổng mẫu: {total} | có ảnh @224 sẵn: {have_img} | THIẾU ẢNH: {total-have_img}")
    if total - have_img:
        print(f"  -> cần sinh {total-have_img} ảnh (chạy preprocess trong VM) trước khi train S5.4c")

    if args.preview:
        print("\n[PREVIEW] chưa ghi.")
        return

    cols = ["sha256", "label", "family", "source", "image_path", "split"]
    for s in ["train", "val", "test"]:
        with open(INTERIM / f"family_split_{s}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(cols)
            for r, fam in splits[s]:
                img = str(IMG_DIR / r["sha256"][:2] / (r["sha256"] + ".png")).replace("\\", "/")
                w.writerow([r["sha256"], cls_id[fam], fam, r["source"], img, s])
    json.dump({"classes": classes, "class_id": cls_id,
               "min_per_class": args.min_per_class, "max_per_class": args.max_per_class},
              open(INTERIM / "family_map.json", "w"), indent=2, ensure_ascii=False)
    print("\nĐã ghi: family_split_{train,val,test}.csv + family_map.json")


if __name__ == "__main__":
    main()
