"""
collect_triage.py — Tải mẫu PE từ Hatching Triage (tria.ge) làm TẬP KIỂM TRA NGOÀI THỨ HAI.

VÌ SAO NGUỒN NÀY: URLhaus và MalwareBazaar **cùng tổ chức abuse.ch** — điểm yếu đã ghi trong
`docs/EXPERIMENT_BASELINE.md`. Triage thuộc **Recorded Future**, tổ chức hoàn toàn khác, và cơ
chế thu thập cũng khác hẳn: mẫu do người dùng toàn cầu **nộp vào sandbox công khai**, không
phải thu tự động từ URL phát tán. Đây là nguồn độc lập thật sự.

Dự án đã dùng Triage để gán nhãn hành vi (`fetch_triage.py`) nên **token đã có sẵn**.

⚠️  AN TOÀN: đây là MÃ ĐỘC THẬT và API trả file **KHÔNG nén, KHÔNG mã hoá** (khác URLhaus).
    CHỈ chạy trong Kali VM cô lập. Không mở, không thực thi, không đưa PE thô sang host.

⚠️  CHỐNG TRÙNG 3 LỚP: loại hash đã có trong labels_clean.csv, trong external_urlhaus.csv,
    và tự tính lại SHA-256 từ bytes (không tin hash API trả về).

API: https://tria.ge/docs/cloud-api/samples/
    GET /api/v0/samples?subset=public        -> danh sách mẫu công khai (mới nhất trước)
    GET /api/v0/samples/{id}/overview.json   -> sha256, size, family, tags
    GET /api/v0/samples/{id}/sample          -> file gốc

Usage (trong Kali):
    export TRIAGE_TOKEN="..."
    python3 scripts/collect_triage.py --limit 300
    python3 scripts/collect_triage.py --limit 300 --append     # gom thêm đợt sau
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Thiếu requests:  pip install requests")

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://tria.ge/api/v0"
MIN_BYTES, MAX_BYTES = 4096, 31_457_280          # khớp configs/data.yaml


def get(s: requests.Session, url: str, timeout: int = 60, retries: int = 4):
    """GET có xử lý rate-limit 429 (giống fetch_triage.py)."""
    for i in range(1, retries + 1):
        try:
            r = s.get(url, timeout=timeout)
            if r.status_code == 429:
                time.sleep(5 * i)
                continue
            return r
        except requests.exceptions.RequestException:
            if i == retries:
                return None
            time.sleep(2 * i)
    return None


def iter_public(s: requests.Session, query: str | None, max_pages: int):
    """Duyệt mẫu công khai; con trỏ `next` lùi dần về quá khứ -> tự trải nhiều ngày."""
    cursor, page = None, 0
    while page < max_pages:
        if query:
            url = f"{BASE}/search?query={requests.utils.quote(query)}"
        else:
            url = f"{BASE}/samples?subset=public"
        if cursor:
            url += f"&offset={requests.utils.quote(cursor)}"
        r = get(s, url)
        if r is None or r.status_code != 200:
            print(f"  [!] Dừng duyệt (HTTP {getattr(r, 'status_code', 'lỗi')})")
            return
        js = r.json()
        data = js.get("data") or []
        if not data:
            return
        for item in data:
            yield item
        cursor = js.get("next")
        page += 1
        if not cursor:
            return


def load_known(*csvs: Path) -> set[str]:
    known: set[str] = set()
    for p in csvs:
        if not p.exists():
            print(f"  [!] Không thấy {p.name} — bỏ qua lớp chống trùng này.")
            continue
        with open(p, encoding="utf-8") as f:
            n0 = len(known)
            known |= {r["sha256"].lower() for r in csv.DictReader(f) if r.get("sha256")}
            print(f"  {p.name}: +{len(known) - n0} hash")
    return known


def main() -> None:
    ap = argparse.ArgumentParser(description="Tải mẫu PE từ Triage (tập ngoài thứ hai).")
    ap.add_argument("--token", default=os.environ.get("TRIAGE_TOKEN", ""))
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--query", default=None,
                    help="Truy vấn Triage (bỏ trống = lấy toàn bộ feed công khai, không thiên lệch).")
    ap.add_argument("--max-pages", type=int, default=200)
    ap.add_argument("--out", type=Path, default=ROOT / "data/raw/malware/Triage")
    ap.add_argument("--csv", type=Path, default=ROOT / "data/interim/external_triage.csv")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--also-exclude", type=Path,
                    default=ROOT / "data/interim/external_urlhaus.csv")
    ap.add_argument("--min-score", type=int, default=8,
                    help="Điểm Triage tối thiểu (0-10) để coi là malware.")
    ap.add_argument("--sleep", type=float, default=0.4)
    ap.add_argument("--append", action="store_true")
    args = ap.parse_args()

    if not args.token:
        sys.exit("Thiếu token.  export TRIAGE_TOKEN=\"...\"  (tria.ge -> Account -> API key)")

    print("Nạp danh sách hash đã có (chống trùng):")
    known = load_known(args.labels, args.also_exclude)
    done: set[str] = set()
    if args.append and args.csv.exists():
        with open(args.csv, encoding="utf-8") as f:
            done = {r["sha256"].lower() for r in csv.DictReader(f)}
        print(f"  đã tải đợt trước: {len(done)}")

    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {args.token}"})

    args.out.mkdir(parents=True, exist_ok=True)
    rows, n_dup, n_bad, n_err, n_low, seen = [], 0, 0, 0, 0, 0
    t0 = time.time()

    print(f"\nDuyệt mẫu công khai trên Triage"
          f"{f' (query: {args.query})' if args.query else ''}...")

    for item in iter_public(s, args.query, args.max_pages):
        if len(rows) >= args.limit:
            break
        seen += 1
        if item.get("kind") != "file" or item.get("status") != "reported":
            continue
        sid = item.get("id")
        if not sid:
            continue

        ov = get(s, f"{BASE}/samples/{sid}/overview.json")
        time.sleep(args.sleep)
        if ov is None or ov.status_code != 200:
            n_err += 1
            continue
        try:
            o = ov.json()
        except Exception:
            n_err += 1
            continue

        smp = o.get("sample") or {}
        sha_api = (smp.get("sha256") or "").lower()
        size = int(smp.get("size") or 0)
        score = int((o.get("analysis") or {}).get("score") or 0)

        if sha_api and (sha_api in known or sha_api in done):
            n_dup += 1
            continue
        if size and not (MIN_BYTES <= size <= MAX_BYTES):
            n_bad += 1
            continue
        if score < args.min_score:            # điểm thấp -> không chắc là malware
            n_low += 1
            continue

        # họ + tag (gộp từ mọi target)
        fams, tags = set(), set()
        for t in o.get("targets") or []:
            fams |= {str(x) for x in (t.get("family") or [])}
            tags |= {str(x) for x in (t.get("tags") or [])}

        dl = get(s, f"{BASE}/samples/{sid}/sample", timeout=180)
        time.sleep(args.sleep)
        if dl is None or dl.status_code != 200 or not dl.content:
            n_err += 1
            continue
        raw = dl.content

        sha = hashlib.sha256(raw).hexdigest()      # tự tính lại, không tin API
        if sha in known or sha in done:
            n_dup += 1
            continue
        if raw[:2] != b"MZ" or not (MIN_BYTES <= len(raw) <= MAX_BYTES):
            n_bad += 1                              # không phải PE (doc/script/archive)
            continue

        fp = args.out / f"{sha}.bin"
        fp.write_bytes(raw)
        rows.append({"path": str(fp.relative_to(ROOT)), "sha256": sha, "label": 1,
                     "family": ";".join(sorted(fams)), "source": "Triage",
                     "first_seen": item.get("submitted") or "", "size": len(raw),
                     "triage_id": sid, "triage_score": score,
                     "tags": ";".join(sorted(tags))})
        done.add(sha)
        if len(rows) % 25 == 0:
            print(f"  {len(rows)}/{args.limit} | duyệt {seen} | trùng {n_dup} "
                  f"| không-PE {n_bad} | điểm thấp {n_low} | lỗi {n_err} "
                  f"| {time.time()-t0:.0f}s")

    cols = ["path", "sha256", "label", "family", "source", "first_seen", "size",
            "triage_id", "triage_score", "tags"]
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    write_header = not (args.append and args.csv.exists())
    with open(args.csv, "a" if args.append else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if write_header:
            w.writeheader()
        w.writerows(rows)

    print(f"\n✓ Tải mới: {len(rows)} mẫu PE (nguồn Triage / Recorded Future)")
    print(f"  Đã duyệt              : {seen}")
    print(f"  Trùng dữ liệu cũ      : {n_dup}")
    print(f"  Không phải PE/sai cỡ  : {n_bad}")
    print(f"  Điểm < {args.min_score} (bỏ)        : {n_low}")
    print(f"  Lỗi tải/API           : {n_err}")
    if rows:
        import collections
        fam = collections.Counter(r["family"] or "(không rõ)" for r in rows)
        print("\n  Top họ (nhãn Triage):")
        for k, v in fam.most_common(12):
            print(f"    {k:28s} {v}")
        days = collections.Counter((r["first_seen"] or "?")[:10] for r in rows)
        print(f"\n  Trải trên {len(days)} ngày khác nhau: "
              f"{', '.join(f'{d}({n})' for d, n in sorted(days.items())[:8])}")
    print(f"\n→ {args.csv}")
    if len(rows) < args.limit:
        print(f"[!] Chưa đủ {args.limit} — tăng --max-pages hoặc chạy lại với --append sau.")


if __name__ == "__main__":
    main()
