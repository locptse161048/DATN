"""
fetch_triage.py — Tra Hatching Triage (tria.ge) theo HASH → MITRE ATT&CK + tags + family.
Chạy trên HOST (chỉ gửi hash, không upload file; Triage đã chạy sandbox sẵn trên cloud).

Cần API token: đăng ký free tại https://tria.ge → Account → API key.
    PowerShell:  $env:TRIAGE_TOKEN="..."
Resumable: bỏ qua sha đã có trong --out. --limit để chạy từng đợt.

Usage:
    python scripts/fetch_triage.py --hashlist data/interim/behavior_hashlist.csv \
        --out data/interim/triage_attack.csv --limit 500 --sleep 1.5
"""
from __future__ import annotations
import argparse, csv, json, os, time
from pathlib import Path
import requests

BASE = "https://tria.ge/api/v0"
COLS = ["sha256", "triage_id", "status", "score", "family", "tags", "attack_ids"]


def walk_collect(obj, key, out: set):
    """Gom đệ quy mọi giá trị dưới `key` (vd 'ttp', 'tags', 'family')."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                if isinstance(v, list):
                    out.update(str(x) for x in v if x)
                elif v:
                    out.add(str(v))
            else:
                walk_collect(v, key, out)
    elif isinstance(obj, list):
        for x in obj:
            walk_collect(x, key, out)


def get(s, url, timeout=60, retries=4):
    for i in range(1, retries + 1):
        try:
            r = s.get(url, timeout=timeout)
            if r.status_code == 429:                 # rate limit
                time.sleep(5 * i); continue
            return r
        except requests.exceptions.RequestException:
            time.sleep(3 * i)
    return None


def fetch_one(s, sha: str) -> dict:
    row = {"sha256": sha, "triage_id": "", "status": "", "score": "",
           "family": "", "tags": "", "attack_ids": ""}
    r = get(s, f"{BASE}/search?query={sha}")
    if r is None or r.status_code != 200:
        row["status"] = f"search_fail_{getattr(r,'status_code','net')}"; return row
    data = (r.json() or {}).get("data") or []
    if not data:
        row["status"] = "not_found"; return row
    # ưu tiên mẫu đã có report
    item = next((d for d in data if d.get("status") == "reported"), data[0])
    sid = item.get("id", "")
    row["triage_id"] = sid
    ov = get(s, f"{BASE}/samples/{sid}/overview.json")
    if ov is None or ov.status_code != 200:
        row["status"] = f"overview_fail_{getattr(ov,'status_code','net')}"; return row
    doc = ov.json() or {}
    ttp, tags, fam = set(), set(), set()
    walk_collect(doc, "ttp", ttp)
    walk_collect(doc, "tags", tags)
    walk_collect(doc, "family", fam)
    score = ((doc.get("analysis") or {}).get("score"))
    row["status"] = "ok"
    row["score"] = "" if score is None else str(score)
    row["family"] = "|".join(sorted(fam))
    row["tags"] = "|".join(sorted(tags))
    row["attack_ids"] = "|".join(sorted(t for t in ttp if t.upper().startswith("T")))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashlist", type=Path, default=Path("data/interim/behavior_hashlist.csv"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/triage_attack.csv"))
    ap.add_argument("--token", default=os.environ.get("TRIAGE_TOKEN", ""))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=1.5)
    args = ap.parse_args()
    if not args.token:
        raise SystemExit("Thiếu token. $env:TRIAGE_TOKEN=... (lấy tại https://tria.ge → Account → API).")

    hashes = [r["sha256"].lower() for r in csv.DictReader(open(args.hashlist, encoding="utf-8"))]
    done = set()
    new_file = not args.out.exists()
    if not new_file:
        done = {r["sha256"] for r in csv.DictReader(open(args.out, encoding="utf-8"))}
    todo = [h for h in hashes if h not in done]
    if args.limit:
        todo = todo[:args.limit]
    print(f"Tổng {len(hashes)} | đã tra {len(done)} | lần này {len(todo)}")

    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {args.token}"})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new_file:
            w.writeheader()
        for i, sha in enumerate(todo, 1):
            row = fetch_one(s, sha)
            w.writerow(row)
            if i % 20 == 0:
                f.flush()
                print(f"  [{i}/{len(todo)}] {sha[:12]} status={row['status']} "
                      f"attack={row['attack_ids'][:30]}")
            time.sleep(args.sleep)
    print("Xong →", args.out)


if __name__ == "__main__":
    main()
