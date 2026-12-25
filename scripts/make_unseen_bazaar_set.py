"""
make_unseen_bazaar_set.py — Dựng tập kiểm chứng "CÙNG NGUỒN, CHƯA TỪNG THẤY" từ dữ liệu
đã thu cho nhánh phân loại hành vi.

MỤC ĐÍCH — tách bạch nguyên nhân cú sụt recall 0,976 (test nội bộ) -> 0,814 (URLhaus):
là do **nguồn khác** hay chỉ do **mẫu chưa từng thấy**? Tập này cố định yếu tố nguồn
(đều là MalwareBazaar, một trong ba nguồn đã train) và chỉ đổi yếu tố "chưa từng thấy".

    recall cao (~0,97) -> cú sụt ở URLhaus đúng là do dịch chuyển nguồn/phân bố
    recall thấp (~0,85) -> chính tập test nội bộ đang ước lượng lạc quan

⚠️  KHÔNG dùng tập này thay cho URLhaus/Triage: cùng nguồn với train nên KHÔNG đo được
    khả năng khái quát sang nguồn lạ.

⚠️  CHỐNG RÒ RỈ — lý do chính phải có script này: trong 9.384 mẫu của nhánh hành vi có
    915 mẫu đã nằm trong `labels_clean.csv`, trong đó **644 mẫu nằm trong TRAIN của model
    phát hiện**. Đưa chúng vào test sẽ cho recall đẹp giả tạo. Script loại sạch cả 915.

Usage (trong Kali — cần PE thô):
    python3 scripts/make_unseen_bazaar_set.py
    python3 scripts/preprocess.py --input data/interim/external_unseen_bazaar.csv \
        --sizes 224 --channel-mode full --skip-existing
"""
from __future__ import annotations

import argparse
import collections
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_shas(p: Path, col: str = "sha256") -> set[str]:
    if not p.exists():
        print(f"  [!] Không thấy {p}")
        return set()
    with open(p, encoding="utf-8") as f:
        return {r[col].lower() for r in csv.DictReader(f) if r.get(col)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Dựng tập cùng-nguồn-chưa-từng-thấy.")
    ap.add_argument("--behavior", type=Path,
                    default=ROOT / "data/interim/behavior_labels.csv")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw/malware",
                    help="Thư mục gốc chứa PE thô để dò đường dẫn theo sha256.")
    ap.add_argument("--out", type=Path,
                    default=ROOT / "data/interim/external_unseen_bazaar.csv")
    ap.add_argument("--limit", type=int, default=0, help="0 = lấy hết.")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.behavior, encoding="utf-8")))
    print(f"Nhánh hành vi: {len(rows):,} mẫu")

    known = read_shas(args.labels)
    print(f"labels_clean : {len(known):,} mẫu (dùng để loại rò rỉ)")

    # dò đường dẫn PE thô theo sha256 (file đặt tên <sha>.bin hoặc <sha>.<ext>)
    index: dict[str, Path] = {}
    for p in args.raw_dir.rglob("*"):
        if p.is_file():
            index.setdefault(p.stem.lower(), p)
    print(f"Đã lập chỉ mục {len(index):,} file PE thô trong {args.raw_dir}")

    out, n_leak, n_missing = [], 0, 0
    for r in rows:
        sha = r["sha256"].lower()
        if sha in known:                      # RÒ RỈ -> loại
            n_leak += 1
            continue
        p = index.get(sha)
        if p is None:
            n_missing += 1
            continue
        try:
            size = p.stat().st_size
        except OSError:
            n_missing += 1
            continue
        out.append({"path": str(p.relative_to(ROOT)), "sha256": sha, "label": 1,
                    "family": r.get("signature") or "", "source": "MalwareBazaar-unseen",
                    "first_seen": "", "size": size,
                    "roles": r.get("roles") or ""})
        if args.limit and len(out) >= args.limit:
            break

    cols = ["path", "sha256", "label", "family", "source", "first_seen", "size", "roles"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    print(f"\n✓ Tập cùng-nguồn-chưa-từng-thấy: {len(out):,} mẫu")
    print(f"  Loại vì đã có trong labels_clean (chống rò rỉ): {n_leak:,}")
    print(f"  Không tìm thấy PE thô                         : {n_missing:,}")
    if out:
        fam = collections.Counter(r["family"] or "(không rõ)" for r in out)
        print("\n  Top họ:")
        for k, v in fam.most_common(10):
            print(f"    {k:26s} {v:,}")
    print(f"\n→ {args.out}")
    print("\nBước tiếp:")
    print("  python3 scripts/preprocess.py --input data/interim/external_unseen_bazaar.csv \\")
    print("      --sizes 224 --channel-mode full --skip-existing")


if __name__ == "__main__":
    main()
