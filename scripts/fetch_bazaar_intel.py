"""
fetch_bazaar_intel.py — Lấy sandbox intel (Triage...) qua MalwareBazaar get_info theo HASH.
Né tria.ge (dùng Auth-Key MalwareBazaar sẵn có). get_info là QUERY, KHÔNG dính hạn mức
2000 tải/ngày. Chạy host hoặc Kali (chỉ gửi hash).

vendor_intel trong get_info gồm kết quả sandbox liên thông (Triage, ANY.RUN...) —
trích ATT&CK (ttp), tags, family, score.

    export MB_API_KEY=...   (hoặc $env:MB_API_KEY=... trên Windows)
Usage:
    python scripts/fetch_bazaar_intel.py --hashlist data/interim/behavior_hashlist.csv \
        --out data/interim/bazaar_intel.csv --limit 1000 --sleep 1
"""
from __future__ import annotations
import argparse, csv, os, time
from pathlib import Path
import requests

API_URL = "https://mb-api.abuse.ch/api/v1/"
COLS = ["sha256", "status", "mb_tags", "vi_tags", "family", "score", "attack_ids"]


def walk(obj, key, out: set):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() == key:
                if isinstance(v, list):
                    out.update(str(x) for x in v if x and not isinstance(x, (dict, list)))
                elif v and not isinstance(v, (dict, list)):
                    out.add(str(v))
            else:
                walk(v, key, out)
    elif isinstance(obj, list):
        for x in obj:
            walk(x, key, out)


def _post(s, data, retries=5, backoff=4.0):
    last = None
    for i in range(1, retries + 1):
        try:
            return s.post(API_URL, data=data, timeout=60)
        except requests.exceptions.RequestException as e:
            last = e; time.sleep(backoff * i)
    raise last


def fetch_one(s, sha: str) -> dict:
    row = {c: "" for c in COLS}; row["sha256"] = sha
    try:
        r = _post(s, {"query": "get_info", "hash": sha})
    except requests.exceptions.RequestException:
        row["status"] = "net_fail"; return row
    try:
        js = r.json()
    except Exception:
        row["status"] = "parse_fail"; return row
    if js.get("query_status") != "ok" or not js.get("data"):
        row["status"] = js.get("query_status", "no_data"); return row
    d = js["data"][0]
    vi = d.get("vendor_intel") or {}
    ttp, vtags, fam, score = set(), set(), set(), set()
    walk(vi, "ttp", ttp)
    walk(vi, "attack_id", ttp)
    walk(vi, "tags", vtags)
    walk(vi, "malware_family", fam)
    walk(vi, "family", fam)
    walk(vi, "score", score)
    row["status"] = "ok"
    row["mb_tags"] = "|".join(str(t) for t in (d.get("tags") or []))
    row["vi_tags"] = "|".join(sorted(vtags))
    row["family"] = "|".join(sorted(fam))
    row["score"] = "|".join(sorted(score))
    row["attack_ids"] = "|".join(sorted(t for t in ttp if str(t).upper().startswith("T")))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashlist", type=Path, default=Path("data/interim/behavior_hashlist.csv"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/bazaar_intel.csv"))
    ap.add_argument("--api-key", default=os.environ.get("MB_API_KEY", ""))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=1.0)
    args = ap.parse_args()
    if not args.api_key:
        raise SystemExit("Thiếu MB_API_KEY (dùng chung key MalwareBazaar).")

    hashes = [r["sha256"].lower() for r in csv.DictReader(open(args.hashlist, encoding="utf-8"))]
    done = set()
    new_file = not args.out.exists()
    if not new_file:
        done = {r["sha256"] for r in csv.DictReader(open(args.out, encoding="utf-8"))}
    todo = [h for h in hashes if h not in done]
    if args.limit:
        todo = todo[:args.limit]
    print(f"Tổng {len(hashes)} | đã tra {len(done)} | lần này {len(todo)}")

    s = requests.Session(); s.headers.update({"Auth-Key": args.api_key})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    n_att = 0
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new_file:
            w.writeheader()
        for i, sha in enumerate(todo, 1):
            row = fetch_one(s, sha)
            if row["attack_ids"]:
                n_att += 1
            w.writerow(row)
            if i % 25 == 0:
                f.flush()
                print(f"  [{i}/{len(todo)}] {sha[:12]} status={row['status']} "
                      f"attack={row['attack_ids'][:24]}")
            time.sleep(args.sleep)
    print(f"Xong → {args.out} ({n_att} mẫu có ATT&CK)")


if __name__ == "__main__":
    main()
