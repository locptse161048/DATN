"""
collect_urlhaus.py — Tải payload malware từ URLhaus (abuse.ch) làm TẬP KIỂM TRA NGOÀI.

MỤC ĐÍCH: đo khả năng tổng quát THẬT của model phát hiện — nó đạt F1 ~0,98 trên test nội
bộ (cùng 3 kho đã train), nhưng gặp mã độc **đang phát tán ngoài đời** thì bắt được bao nhiêu?

⚠️  TRUNG THỰC VỀ NGUỒN (ghi đúng trong báo cáo):
    URLhaus **cùng tổ chức abuse.ch** với MalwareBazaar -> KHÔNG phải nguồn độc lập hoàn toàn.
    Nhưng **cơ chế thu thập khác hẳn**:
      - MalwareBazaar: nhà nghiên cứu SUBMIT mẫu
      - URLhaus: payload THU TỰ ĐỘNG từ các URL đang phát tán mã độc
    Cộng với dedup SHA-256 (loại sạch mẫu đã có trong labels_clean.csv), phần còn lại là
    một lát cắt phân bố khác thật sự. Mô tả: "nguồn khác cơ chế thu thập, không trùng mẫu".

    (MalShare đã thử nhưng gần như ngừng hoạt động: ~13 mẫu/24h, chỉ 2 PE.)

⚠️  AN TOÀN: MÃ ĐỘC THẬT. Chỉ chạy trong Kali VM cô lập. Không mở, không thực thi.
    URLhaus trả file trong ZIP mã hoá, mật khẩu "infected".

API: https://urlhaus.abuse.ch/api/  — dùng CHUNG Auth-Key của abuse.ch (giống MB_API_KEY).

Usage:
    export ABUSECH_API_KEY="$MB_API_KEY"        # hoặc key abuse.ch của bạn
    python3 scripts/collect_urlhaus.py --limit 500
    python3 scripts/collect_urlhaus.py --limit 500 --append    # gom thêm lần sau
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Thiếu requests:  pip install requests")
try:
    import pyzipper
except ImportError:
    sys.exit("Thiếu pyzipper:  pip install pyzipper")

ROOT = Path(__file__).resolve().parents[1]
API = "https://urlhaus-api.abuse.ch/v1"
MIN_BYTES, MAX_BYTES = 4096, 31_457_280        # khớp configs/data.yaml
ZIP_PWD = b"infected"
# URLhaus gắn nhãn file_type; chỉ lấy loại có thể là PE
PE_HINTS = {"exe", "dll", "msi", "scr", "sys"}


def recent_payloads(key: str, limit: int) -> list[dict]:
    """Lấy payload mới nhất (API trả tối đa 1000/lượt)."""
    out: list[dict] = []
    hdr = {"Auth-Key": key}
    n = min(max(limit * 3, 100), 1000)          # xin dư vì sẽ lọc PE + trùng
    r = requests.get(f"{API}/payloads/recent/limit/{n}/", headers=hdr, timeout=90)
    r.raise_for_status()
    js = r.json()
    if js.get("query_status") != "ok":
        sys.exit(f"API lỗi: {js.get('query_status')} — kiểm tra Auth-Key.")
    for p in js.get("payloads", []):
        ft = (p.get("file_type") or "").lower()
        if ft in PE_HINTS:
            out.append(p)
    print(f"  API trả {len(js.get('payloads', []))} payload -> {len(out)} loại PE")
    return out


def download(key: str, sha: str) -> bytes | None:
    """Tải payload; URLhaus trả ZIP mã hoá (mật khẩu 'infected')."""
    r = requests.get(f"{API}/download/{sha}/", headers={"Auth-Key": key}, timeout=120)
    if r.status_code != 200 or not r.content:
        return None
    if r.content[:2] == b"PK":                  # ZIP -> giải nén
        try:
            with pyzipper.AESZipFile(io.BytesIO(r.content)) as z:
                z.setpassword(ZIP_PWD)
                names = z.namelist()
                if not names:
                    return None
                return z.read(names[0])
        except Exception:
            return None
    return r.content                            # một số trường hợp trả raw


def load_known(labels_csv: Path) -> set[str]:
    if not labels_csv.exists():
        print(f"[!] Không thấy {labels_csv} — BỎ QUA chống trùng (NGUY HIỂM cho thí nghiệm!)")
        return set()
    with open(labels_csv, encoding="utf-8") as f:
        return {r["sha256"].lower() for r in csv.DictReader(f)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Tải payload malware từ URLhaus (tập ngoài).")
    ap.add_argument("--api-key", default=os.environ.get("ABUSECH_API_KEY")
                    or os.environ.get("MB_API_KEY", ""))
    ap.add_argument("--limit", type=int, default=500)
    ap.add_argument("--out", type=Path, default=ROOT / "data/raw/malware/URLhaus")
    ap.add_argument("--csv", type=Path, default=ROOT / "data/interim/external_urlhaus.csv")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--sleep", type=float, default=0.3)
    ap.add_argument("--append", action="store_true")
    args = ap.parse_args()

    if not args.api_key:
        sys.exit("Thiếu Auth-Key abuse.ch.\n  export ABUSECH_API_KEY=\"$MB_API_KEY\"")

    known = load_known(args.labels)
    print(f"Dataset hiện có: {len(known)} hash (chống trùng)")

    done: set[str] = set()
    if args.append and args.csv.exists():
        with open(args.csv, encoding="utf-8") as f:
            done = {r["sha256"].lower() for r in csv.DictReader(f)}
        print(f"Đã tải trước đó: {len(done)}")

    print("\nLấy danh sách payload mới nhất từ URLhaus...")
    cands = recent_payloads(args.api_key, args.limit)

    args.out.mkdir(parents=True, exist_ok=True)
    rows, n_dup, n_bad, n_err = [], 0, 0, 0
    t0 = time.time()

    for p in cands:
        if len(rows) >= args.limit:
            break
        sha_api = (p.get("sha256_hash") or "").lower()
        if not sha_api or sha_api in done:
            continue
        if sha_api in known:                    # trùng dữ liệu đã train -> loại NGAY
            n_dup += 1
            continue

        raw = download(args.api_key, sha_api)
        if raw is None:
            n_err += 1
            time.sleep(args.sleep)
            continue

        sha = hashlib.sha256(raw).hexdigest()   # tự tính lại, không tin API
        if sha in known or sha in done:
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
                     "family": p.get("signature") or "", "source": "URLhaus",
                     "first_seen": p.get("firstseen") or "", "size": len(raw)})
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

    print(f"\n✓ Tải mới: {len(rows)} mẫu PE (nguồn URLhaus)")
    print(f"  Trùng dataset cũ (đã loại): {n_dup}")
    print(f"  Không hợp lệ (không PE / sai kích thước): {n_bad}")
    print(f"  Lỗi tải/giải nén: {n_err}")
    if rows:
        import collections
        fam = collections.Counter(r["family"] or "(không rõ)" for r in rows)
        print("\n  Top họ (theo nhãn URLhaus):")
        for k, v in fam.most_common(10):
            print(f"    {k:24s} {v}")
    print(f"\n→ {args.csv}")
    if len(rows) < args.limit:
        print(f"[!] Chưa đủ {args.limit} — chạy lại với --append sau vài giờ "
              f"(URLhaus cập nhật payload liên tục).")


if __name__ == "__main__":
    main()
