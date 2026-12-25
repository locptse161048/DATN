"""
make_combined_external.py — Gộp tập ngoài URLhaus + mẫu chưa từng thấy từ nhánh hành vi
thành MỘT CSV (tiện sinh ảnh một lượt), nhưng GIỮ cột `source` để báo cáo tách riêng.

⚠️  VÌ SAO KHÔNG ĐƯỢC BÁO CÁO MỘT CON SỐ RECALL GỘP:
    hai tập trả lời hai câu hỏi khác nhau —

      URLhaus            : nguồn KHÁC, cơ chế thu thập khác  -> đo khái quát hoá SANG NGUỒN LẠ
      MalwareBazaar-unseen: CÙNG nguồn với train, mẫu chưa thấy -> đo khái quát hoá SANG MẪU MỚI

    Gộp lại thì phần MalwareBazaar (đông hơn ~12 lần) sẽ át phần URLhaus, và recall gộp
    trông đẹp hơn chỉ vì bị pha loãng bằng dữ liệu cùng phân bố với train. Luôn báo cáo
    **tách theo `source`** — dùng `eval_external.py --by source`.

    Giá trị thật của việc chạy chung: so hai con số cạnh nhau sẽ TÁCH BẠCH được nguyên nhân
    cú sụt 0,976 -> 0,814:
      - nếu MalwareBazaar-unseen ~0,97 -> cú sụt là do ĐỔI NGUỒN
      - nếu MalwareBazaar-unseen ~0,85 -> chính test nội bộ đang ước lượng lạc quan

⚠️  CHỐNG RÒ RỈ: loại mọi hash đã có trong labels_clean.csv (915 mẫu của nhánh hành vi nằm
    trong đó, riêng 644 mẫu nằm trong TRAIN của model phát hiện).

Usage (trong Kali — cần PE thô):
    python3 scripts/make_combined_external.py --n-bazaar 1000
    python3 scripts/preprocess.py --input data/interim/external_combined.csv \\
        --sizes 224 --channel-mode full --skip-existing
"""
from __future__ import annotations

import argparse
import collections
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

COLS = ["path", "sha256", "label", "family", "source", "first_seen", "size"]


def main() -> None:
    ap = argparse.ArgumentParser(description="Gộp URLhaus + mẫu chưa thấy từ nhánh hành vi.")
    ap.add_argument("--urlhaus", type=Path,
                    default=ROOT / "data/interim/external_urlhaus.csv")
    ap.add_argument("--behavior", type=Path,
                    default=ROOT / "data/interim/behavior_labels.csv")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw/malware")
    ap.add_argument("--out", type=Path, default=ROOT / "data/interim/external_combined.csv")
    ap.add_argument("--n-bazaar", type=int, default=1000)
    ap.add_argument("--max-per-family", type=int, default=0,
                    help="0 = không giới hạn (giữ phân bố tự nhiên).")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()

    # ---- 1. URLhaus (đã sẵn sàng) ----
    url_rows = []
    if args.urlhaus.exists():
        for r in csv.DictReader(open(args.urlhaus, encoding="utf-8")):
            url_rows.append({k: r.get(k, "") for k in COLS} | {"source": "URLhaus"})
    print(f"URLhaus: {len(url_rows):,} mẫu")

    # ---- 2. Mẫu nhánh hành vi chưa từng thấy ----
    known = set()
    if args.labels.exists():
        known = {r["sha256"].lower()
                 for r in csv.DictReader(open(args.labels, encoding="utf-8"))}
    print(f"labels_clean: {len(known):,} hash (dùng chống rò rỉ)")

    beh = list(csv.DictReader(open(args.behavior, encoding="utf-8")))
    unseen = [r for r in beh if r["sha256"].lower() not in known]
    print(f"Nhánh hành vi: {len(beh):,} -> chưa từng thấy {len(unseen):,} "
          f"(loại {len(beh) - len(unseen):,} vì rò rỉ)")

    print(f"Lập chỉ mục PE thô trong {args.raw_dir} ...")
    index: dict[str, Path] = {}
    for p in args.raw_dir.rglob("*"):
        if p.is_file():
            index.setdefault(p.stem.lower(), p)
    print(f"  {len(index):,} file")

    avail = [r for r in unseen if r["sha256"].lower() in index]
    print(f"  tìm thấy PE thô cho {len(avail):,}/{len(unseen):,} mẫu")

    rng = random.Random(args.seed)
    rng.shuffle(avail)

    picked, per_fam = [], collections.Counter()
    for r in avail:
        if len(picked) >= args.n_bazaar:
            break
        fam = r.get("signature") or ""
        if args.max_per_family and per_fam[fam] >= args.max_per_family:
            continue
        sha = r["sha256"].lower()
        p = index[sha]
        try:
            size = p.stat().st_size
        except OSError:
            continue
        per_fam[fam] += 1
        picked.append({"path": str(p.relative_to(ROOT)), "sha256": sha, "label": 1,
                       "family": fam, "source": "MalwareBazaar-unseen",
                       "first_seen": "", "size": size})

    # ---- 3. Ghi ra ----
    seen, out = set(), []
    for r in url_rows + picked:
        s = r["sha256"].lower()
        if s in seen:
            continue
        seen.add(s)
        out.append(r)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out)

    print(f"\n✓ Tổng: {len(out):,} mẫu")
    for src, n in collections.Counter(r["source"] for r in out).most_common():
        print(f"    {src:24s} {n:,}")
    print("\n  Top họ (phần MalwareBazaar-unseen):")
    for k, v in per_fam.most_common(12):
        print(f"    {k or '(không rõ)':26s} {v:,}")
    print(f"\n→ {args.out}")
    print("\nBước tiếp:")
    print(f"  python3 scripts/preprocess.py --input {args.out.relative_to(ROOT)} \\")
    print("      --sizes 224 --channel-mode full --skip-existing")
    print("  # rồi trên host — LUÔN tách theo nguồn:")
    print("  python3 scripts/eval_external.py --ckpt <ckpt> \\")
    print(f"      --input {args.out.relative_to(ROOT)} --tag combined --by source")


if __name__ == "__main__":
    main()
