"""
collect_malshare.py — Tải mẫu malware từ MalShare (NGUỒN NGOÀI, chưa từng dùng).

MỤC ĐÍCH: dựng tập **validation ngoài** để kiểm tra khả năng tổng quát thật của model
phát hiện. Khác với test set nội bộ (cùng 3 kho đã train), MalShare là kho **độc lập**:
cộng đồng submit, phân bố họ/packer/thời điểm khác hẳn.

⚠️  Vì sao KHÔNG dùng VX-Underground: kho đó **export lại từ MalwareBazaar** -> không phải
    nguồn mới, sẽ trùng phân bố với dữ liệu đã train.

⚠️  AN TOÀN: đây là MÃ ĐỘC THẬT, tải về dạng RAW (không nén). CHỈ chạy trong Kali VM cô lập.
    Không mở, không thực thi, không đưa file sang host.

API: https://malshare.com/doc.php  — đăng ký key free tại https://malshare.com/register.php
     (2.000 lượt gọi/ngày; `action=type&type=PE32` chỉ liệt kê mẫu trong 24h GẦN NHẤT)

Quy trình:
  1. Lấy danh sách hash PE32/PE32+ mới nhất (24h qua).
  2. LOẠI mọi hash đã có trong dataset (đối chiếu SHA-256 với labels_clean.csv).
  3. Tải file, kiểm tra MZ magic + kích thước hợp lệ (4KB..30MB, khớp cấu hình dự án).
  4. Ghi CSV tương thích `preprocess.py` (cột: path, sha256, label, family, source, size).

Usage:
    export MALSHARE_API_KEY="<key>"
    python3 scripts/collect_malshare.py --limit 500
    # chạy nhiều ngày để gom đủ (mỗi lần chỉ có mẫu 24h gần nhất):
    python3 scripts/collect_malshare.py --limit 500 --append
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Thiếu requests:  pip install requests")

ROOT = Path(__file__).resolve().parents[1]
API = "https://malshare.com/api.php"
MIN_BYTES, MAX_BYTES = 4096, 31_457_280        # khớp configs/data.yaml
PE_TYPES = ["PE32", "PE32+"]


def api_get(key: str, **params):
    params = {"api_key": key, **params}
    r = requests.get(API, params=params, timeout=60)
    r.raise_for_status()
    return r


def check_quota(key: str) -> None:
    try:
        print("Quota:", api_get(key, action="getlimit").text.strip())
    except Exception as e:
        print(f"[!] Không đọc được quota: {e}")


def list_pe_hashes(key: str) -> list[str]:
    """Hash PE trong 24h qua. API trả JSON list các dict có md5/sha1/sha256."""
    out: list[str] = []
    for t in PE_TYPES:
        try:
            data = api_get(key, action="type", type=t).json()
        except Exception as e:
            print(f"  [!] type={t}: {e}")
            continue
        n = 0
        for item in data if isinstance(data, list) else []:
            h = item.get("sha256") or item.get("md5") if isinstance(item, dict) else item
            if h:
                out.append(h.lower()); n += 1
        print(f"  {t}: {n} hash")
    return list(dict.fromkeys(out))          # bỏ trùng, giữ thứ tự


def load_known(labels_csv: Path) -> set[str]:
    if not labels_csv.exists():
        print(f"[!] Không thấy {labels_csv} — BỎ QUA bước chống trùng (nguy hiểm!)")
        return set()
    with open(labels_csv, encoding="utf-8") as f:
        return {r["sha256"].lower() for r in csv.DictReader(f)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Tải mẫu malware từ MalShare (nguồn ngoài).")
    ap.add_argument("--api-key", default=os.environ.get("MALSHARE_API_KEY", ""))
    ap.add_argument("--limit", type=int, default=500)
    ap.add_argument("--out", type=Path, default=ROOT / "data/raw/malware/MalShare")
    ap.add_argument("--csv", type=Path, default=ROOT / "data/interim/external_malshare.csv")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--sleep", type=float, default=0.4)
    ap.add_argument("--append", action="store_true", help="Cộng dồn vào CSV cũ.")
    args = ap.parse_args()

    if not args.api_key:
        sys.exit("Thiếu API key. Đăng ký free: https://malshare.com/register.php\n"
                 "  export MALSHARE_API_KEY=xxxx")

    check_quota(args.api_key)
    known = load_known(args.labels)
    print(f"Dataset hiện có: {len(known)} hash (dùng để chống trùng)")

    # hash đã tải ở lần chạy trước
    done: set[str] = set()
    if args.append and args.csv.exists():
        with open(args.csv, encoding="utf-8") as f:
            done = {r["sha256"].lower() for r in csv.DictReader(f)}
        print(f"Đã tải trước đó: {len(done)}")

    print("\nLấy danh sách PE mới nhất từ MalShare...")
    hashes = [h for h in list_pe_hashes(args.api_key) if h not in done]
    print(f"→ {len(hashes)} hash ứng viên\n")

    args.out.mkdir(parents=True, exist_ok=True)
    rows, n_dup, n_bad, n_err = [], 0, 0, 0
    t0 = time.time()

    for h in hashes:
        if len(rows) >= args.limit:
            break
        try:
            raw = api_get(args.api_key, action="getfile", hash=h).content
        except Exception:
            n_err += 1
            time.sleep(args.sleep)
            continue

        sha = hashlib.sha256(raw).hexdigest()
        if sha in known or sha in done:      # TRÙNG với dữ liệu đã train -> loại
            n_dup += 1
            time.sleep(args.sleep)
            continue
        if raw[:2] != b"MZ" or not (MIN_BYTES <= len(raw) <= MAX_BYTES):
            n_bad += 1
            time.sleep(args.sleep)
            continue

        fp = args.out / f"{sha}.bin"
        fp.write_bytes(raw)
        rows.append({"path": str(fp.relative_to(ROOT)), "sha256": sha, "label": 1,
                     "family": "", "source": "MalShare", "first_seen": "",
                     "size": len(raw)})
        done.add(sha)
        if len(rows) % 25 == 0:
            print(f"  {len(rows)}/{args.limit} | trùng {n_dup} | loại {n_bad} "
                  f"| lỗi {n_err} | {time.time()-t0:.0f}s")
        time.sleep(args.sleep)

    args.csv.parent.mkdir(parents=True, exist_ok=True)
    cols = ["path", "sha256", "label", "family", "source", "first_seen", "size"]
    write_header = not (args.append and args.csv.exists())
    with open(args.csv, "a" if args.append else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if write_header:
            w.writeheader()
        w.writerows(rows)

    print(f"\n✓ Tải mới: {len(rows)} mẫu PE")
    print(f"  Trùng dataset cũ (đã loại): {n_dup}")
    print(f"  Không hợp lệ (không PE / sai kích thước): {n_bad}")
    print(f"  Lỗi tải: {n_err}")
    print(f"→ {args.csv}")
    if len(rows) < args.limit:
        print(f"\n[!] Chưa đủ {args.limit}. MalShare chỉ liệt kê mẫu 24h gần nhất —"
              f" chạy lại lệnh với --append vào ngày hôm sau để gom thêm.")


if __name__ == "__main__":
    main()
