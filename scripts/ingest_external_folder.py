"""
ingest_external_folder.py — Nhận MỘT THƯ MỤC file đã tải về (nguồn bất kỳ) và dựng CSV
tập kiểm chứng ngoài, tương thích `preprocess.py`.

VÌ SAO KHÔNG GẮN VỚI API: các nguồn còn lấy được mà không cần phê duyệt (VX-Underground,
VirusSign, VirusShare torrent...) đều phân phối dạng **kho nén tải thủ công**, không có API
ổn định. Script này tách khâu "lấy file" khỏi khâu "dựng dataset" — em tải bằng cách nào
cũng được, giải nén vào một thư mục rồi trỏ script vào đó.

VIỆC SCRIPT LÀM:
  1. Duyệt đệ quy thư mục, đọc từng file.
  2. Giữ lại PE hợp lệ: magic 'MZ' + kích thước 4KB..30MB (khớp configs/data.yaml).
  3. Tự tính SHA-256 TỪ BYTES (không tin tên file — nhiều kho đặt tên theo MD5).
  4. Loại mọi hash đã có trong labels_clean.csv và các CSV ngoài khác -> chống rò rỉ.
  5. Loại trùng lặp NGAY TRONG thư mục (cùng nội dung, khác tên).
  6. Ghi CSV chuẩn: path, sha256, label, family, source, first_seen, size.

⚠️  AN TOÀN: chỉ chạy trong Kali VM cô lập. Script CHỈ đọc bytes, không thực thi gì.
    Nếu kho nén có mật khẩu (thường là `infected`), giải nén trước:
        7z x collection.7z -pinfected -o/duong/dan/thu-muc

⚠️  TRUNG THỰC VỀ NGUỒN khi viết báo cáo: nếu kho có nguồn gốc một phần từ MalwareBazaar
    (vd bộ Bazaar Collection của VX-Underground), dedup SHA-256 vẫn loại sạch mẫu trùng —
    nhưng **phân bố** thì vẫn giống dữ liệu đã train. Khi đó phải mô tả là "mẫu chưa từng
    thấy", KHÔNG được gọi là "nguồn độc lập". Ưu tiên các bộ không phải Bazaar.

Usage (trong Kali):
    python3 scripts/ingest_external_folder.py --dir ~/downloads/vxug_virusshare \\
        --source "VX-Underground/VirusShare" --limit 500
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_BYTES, MAX_BYTES = 4096, 31_457_280          # khớp configs/data.yaml
MAX_READ = 31_457_280


def read_known(paths: list[Path]) -> set[str]:
    known: set[str] = set()
    for p in paths:
        if not p.exists():
            print(f"  [!] Không thấy {p.name} — bỏ qua lớp chống trùng này.")
            continue
        with open(p, encoding="utf-8") as f:
            n0 = len(known)
            known |= {r["sha256"].lower() for r in csv.DictReader(f) if r.get("sha256")}
            print(f"  {p.name}: +{len(known) - n0:,} hash")
    return known


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Dựng CSV tập ngoài từ một thư mục file đã tải.")
    ap.add_argument("--dir", type=Path, required=True,
                    help="Thư mục chứa file đã giải nén (duyệt đệ quy).")
    ap.add_argument("--source", default="external",
                    help="Tên nguồn ghi vào CSV, vd 'VX-Underground/VirusShare'.")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="Nơi chép PE hợp lệ tới (mặc định data/raw/malware/<source>).")
    ap.add_argument("--csv", type=Path, default=None,
                    help="CSV đầu ra (mặc định data/interim/external_<source>.csv).")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--also-exclude", type=Path, nargs="*", default=[
        ROOT / "data/interim/external_urlhaus.csv",
        ROOT / "data/interim/external_triage.csv",
    ])
    ap.add_argument("--limit", type=int, default=0, help="0 = lấy hết.")
    ap.add_argument("--move", action="store_true",
                    help="Di chuyển thay vì chép (tiết kiệm đĩa).")
    args = ap.parse_args()

    slug = args.source.replace("/", "_").replace(" ", "_").lower()
    out_dir = args.out_dir or (ROOT / "data/raw/malware" / slug)
    out_csv = args.csv or (ROOT / f"data/interim/external_{slug}.csv")

    if not args.dir.is_dir():
        raise SystemExit(f"Không thấy thư mục: {args.dir}")

    print("Nạp hash đã có (chống rò rỉ):")
    known = read_known([args.labels, *args.also_exclude])
    print(f"  tổng cộng: {len(known):,}\n")

    files = [p for p in args.dir.rglob("*") if p.is_file()]
    print(f"Duyệt {len(files):,} file trong {args.dir}\n")

    out_dir.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    n_notpe, n_size, n_dup, n_selfdup, n_err = 0, 0, 0, 0, 0

    for i, p in enumerate(files, 1):
        if args.limit and len(rows) >= args.limit:
            break
        try:
            size = p.stat().st_size
        except OSError:
            n_err += 1
            continue
        if not (MIN_BYTES <= size <= MAX_BYTES):
            n_size += 1
            continue
        try:
            raw = p.open("rb").read(MAX_READ)
        except OSError:
            n_err += 1
            continue
        if raw[:2] != b"MZ":                      # không phải PE (doc/script/elf/archive)
            n_notpe += 1
            continue

        sha = hashlib.sha256(raw).hexdigest()
        if sha in known:                          # đã có trong dữ liệu train -> LOẠI
            n_dup += 1
            continue
        if sha in seen:                           # trùng ngay trong thư mục
            n_selfdup += 1
            continue

        dst = out_dir / f"{sha}.bin"
        try:
            if args.move:
                shutil.move(str(p), dst)
            else:
                shutil.copyfile(p, dst)
        except OSError:
            n_err += 1
            continue

        seen.add(sha)
        rows.append({"path": str(dst.relative_to(ROOT)), "sha256": sha, "label": 1,
                     "family": "", "source": args.source, "first_seen": "",
                     "size": len(raw)})
        if len(rows) % 100 == 0:
            print(f"  giữ {len(rows):,} | duyệt {i:,}/{len(files):,} "
                  f"| trùng-train {n_dup:,} | không-PE {n_notpe:,}")

    cols = ["path", "sha256", "label", "family", "source", "first_seen", "size"]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    print(f"\n✓ Giữ lại {len(rows):,} mẫu PE hợp lệ, chưa từng thấy")
    print(f"  Trùng dữ liệu đã train (loại) : {n_dup:,}")
    print(f"  Trùng ngay trong thư mục      : {n_selfdup:,}")
    print(f"  Không phải PE                 : {n_notpe:,}")
    print(f"  Sai kích thước (<4KB / >30MB) : {n_size:,}")
    print(f"  Lỗi đọc/chép                  : {n_err:,}")
    print(f"\n→ {out_csv}")
    if n_dup and rows:
        print(f"\n[i] {n_dup:,} mẫu trùng dữ liệu train -> kho này CÓ chồng lấn nguồn cũ."
              f"\n    Mô tả trong báo cáo là 'mẫu chưa từng thấy', KHÔNG phải 'nguồn độc lập'.")
    print("\nBước tiếp:")
    print(f"  python3 scripts/preprocess.py --input {out_csv.relative_to(ROOT)} \\")
    print("      --sizes 224 --channel-mode full --skip-existing")


if __name__ == "__main__":
    main()
