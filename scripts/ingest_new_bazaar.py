"""
ingest_new_bazaar.py — Nhập mẫu MalwareBazaar mới vào labels_clean.csv (dedup SHA-256).
Chạy TRONG KALI (nơi có PE thô). Chỉ đọc byte để tính hash, KHÔNG thực thi file.

Quét data/raw/malware/MalwareBazaar/<signature>/*.exe → mẫu nào SHA-256 chưa có trong
labels_clean.csv thì thêm dòng mới: path, sha256, label=1, family=<signature>, source=MalwareBazaar.
fam_of() ở make_family_split sẽ tự gộp Heodo→Emotet, njrat→NjRat.

Usage:
    python3 scripts/ingest_new_bazaar.py --dry-run          # xem sẽ thêm bao nhiêu, không ghi
    python3 scripts/ingest_new_bazaar.py                    # ghi thật (tự backup labels_clean)
    python3 scripts/ingest_new_bazaar.py --signatures Emotet Heodo Trickbot RedLineStealer njrat
"""
from __future__ import annotations
import argparse, csv, hashlib, shutil, sys
from pathlib import Path

RAW = Path("data/raw/malware/MalwareBazaar")
LABELS = Path("data/interim/labels_clean.csv")
COLS = ["path", "sha256", "label", "family", "source", "first_seen", "size"]


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_meta(sig_dir: Path) -> dict:
    """first_seen theo sha nếu có metadata.csv."""
    meta = {}
    mp = sig_dir.parent / "metadata.csv"
    if mp.exists():
        for r in csv.DictReader(open(mp, encoding="utf-8")):
            if r.get("sha256"):
                meta[r["sha256"]] = r.get("first_seen", "")
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, default=RAW)
    ap.add_argument("--labels", type=Path, default=LABELS)
    ap.add_argument("--signatures", nargs="*", default=None,
                    help="Chỉ nhập các signature này; mặc định = tất cả thư mục con.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.raw_dir.exists():
        sys.exit(f"Không thấy {args.raw_dir} — chạy trong Kali (nơi có PE thô).")
    rows = list(csv.DictReader(open(args.labels, encoding="utf-8")))
    have = {r["sha256"] for r in rows}
    print(f"labels_clean hiện có: {len(rows)} dòng ({len(have)} sha duy nhất)")

    sig_dirs = [d for d in sorted(args.raw_dir.iterdir()) if d.is_dir()]
    if args.signatures:
        want = set(args.signatures)
        sig_dirs = [d for d in sig_dirs if d.name in want]

    added, per_sig, dup, bad = [], {}, 0, 0
    seen_new = set()
    for sd in sig_dirs:
        meta = load_meta(sd)
        cnt = 0
        for p in sd.rglob("*"):
            if not p.is_file() or p.suffix.lower() in (".zip", ".csv"):
                continue
            try:
                sha = sha256_of(p)
            except Exception:
                bad += 1; continue
            if sha in have or sha in seen_new:
                dup += 1; continue
            seen_new.add(sha)
            added.append({"path": str(p).replace("\\", "/"), "sha256": sha, "label": "1",
                          "family": sd.name, "source": "MalwareBazaar",
                          "first_seen": meta.get(sha, ""), "size": p.stat().st_size})
            cnt += 1
        if cnt:
            per_sig[sd.name] = cnt
    print(f"\nMẫu MỚI (chưa có trong labels): {len(added)} | trùng bỏ qua: {dup} | lỗi đọc: {bad}")
    for s, c in sorted(per_sig.items(), key=lambda x: -x[1]):
        print(f"  + {s:16s} {c}")

    if args.dry_run:
        print("\n[dry-run] Không ghi. Bỏ --dry-run để thêm thật.")
        return
    if not added:
        print("\nKhông có mẫu mới để thêm.")
        return
    bak = args.labels.with_suffix(".csv.bak")
    shutil.copy2(args.labels, bak)
    with open(args.labels, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        for r in added:
            w.writerow(r)
    print(f"\nĐã thêm {len(added)} dòng vào {args.labels} (backup: {bak})")
    print("Bước tiếp: sinh ảnh cho sha mới (preprocess.py) → make_family_split.py → compute_channel_stats.py → train.")


if __name__ == "__main__":
    main()
