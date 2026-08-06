"""
make_behavior_hashlist.py — Tạo/CẬP NHẬT CSV hash-list từ thư mục behavior_dataset để quét VT.
Chạy TRONG KALI (nơi có file). Tên file PE = sha256 → không cần đọc nội dung file.

CHẾ ĐỘ CỘNG DỒN: mỗi lần chạy chỉ THÊM hash của file MỚI (chưa có trong CSV), giữ nguyên
các dòng cũ. Chạy lại sau mỗi đợt tải để bổ sung dần. Xuất CSV (chỉ hash + metadata) —
an toàn scp sang host chạy scan_malwarebazaar_vt.py.

Usage:
    python3 scripts/make_behavior_hashlist.py \
        --root data/raw/behavior_dataset \
        --out data/interim/behavior_hashlist.csv
"""
from __future__ import annotations
import argparse, csv
from collections import Counter
from pathlib import Path

COLS = ["sha256", "label", "source", "family"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("data/raw/behavior_dataset"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/behavior_hashlist.csv"))
    ap.add_argument("--source", default="behavior_bazaar")
    args = ap.parse_args()

    if not args.root.exists():
        raise SystemExit(f"Không thấy {args.root} — chạy trong Kali.")

    # 1) Hash đã có trong CSV (nếu file tồn tại) → để chỉ thêm cái mới
    existing: set[str] = set()
    if args.out.exists():
        with open(args.out, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("sha256"):
                    existing.add(r["sha256"].lower())

    # 2) Quét thư mục, gom file MỚI
    new_rows, seen = [], set(existing)
    for fam_dir in sorted(p for p in args.root.iterdir() if p.is_dir()):
        for p in fam_dir.glob("*"):
            if p.suffix.lower() not in (".exe", ".dll"):
                continue
            sha = p.stem.lower()
            if len(sha) != 64 or sha in seen:      # bỏ hash không hợp lệ / đã có
                continue
            seen.add(sha)
            new_rows.append({"sha256": sha, "label": "malware",
                             "source": args.source, "family": fam_dir.name})

    # 3) Ghi nối tiếp (chỉ thêm dòng mới; ghi header nếu file chưa có)
    new_file = not args.out.exists()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new_file:
            w.writeheader()
        w.writerows(new_rows)

    total = len(existing) + len(new_rows)
    print(f"Đã có: {len(existing)} | THÊM mới: {len(new_rows)} | tổng: {total} → {args.out}")
    if new_rows:
        for fam, n in Counter(r["family"] for r in new_rows).most_common():
            print(f"  + {fam:16s} {n}")


if __name__ == "__main__":
    main()
