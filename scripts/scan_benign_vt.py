"""
scan_benign_vt.py — Kiem chung nhan BENIGN con lai bang VirusTotal
=================================================================
Tra VirusTotal (theo HASH) cho cac file BENIGN chua duoc kiem chung (win10_*,
program_files, sysinternals, ...). figshare benign da tra roi (vt_figshare.csv)
nen tu dong bo qua.

MUC DICH (chieu benign): xac nhan file "benign" that su sach.
  * VT 0 engine                 -> nhan DUNG (sach)
  * VT 1..BENIGN_MAX engine     -> gan nhu sach (false positive cua AV)
  * VT > BENIGN_MAX engine      -> NHAN SAI: benign nhung that ra MALWARE (nguy hiem)
  * VT khong co tren VT         -> khong ket luan (file it pho bien)

An toan: chi gui HASH, khong gui file. Tai dung engine verify_virustotal.py
(xoay nhieu key, cache CHUNG vt_cache.json, dung sach khi het quota).

Chay SONG SONG voi ClamAV (Kali) -> hai nguon doc lap cho benign.

CAI KEY (PowerShell):
    $env:VT_API_KEYS="key1,key2,key3"

CACH DUNG:
    .\datn-env\Scripts\python.exe scripts\scan_benign_vt.py
    .\datn-env\Scripts\python.exe scripts\scan_benign_vt.py --sources win10_system32 sysinternals
    # chay lai moi ngay de cong don (tu bo qua hash da tra).
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import os
import random
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
PRIOR_VT = ["vt_rat_full.csv", "vt_malwarebazaar.csv", "vt_figshare.csv"]
BENIGN_MAX = 2   # <=2 engine coi la sach (false positive AV); >2 = that ra malware


def _load_engine():
    spec = importlib.util.spec_from_file_location(
        "vvt", str(ROOT / "scripts" / "verify_virustotal.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def already_scanned() -> set:
    s = set()
    for name in PRIOR_VT:
        p = INTERIM / name
        if p.exists():
            with open(p, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    s.add(r["sha256"].lower())
    return s


def build_queue(labels_csv: Path, sources, skip: set) -> list[dict]:
    items = []
    with open(labels_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if str(r.get("label")) != "0":
                continue
            if sources and r.get("source") not in sources:
                continue
            h = r["sha256"].lower()
            if h in skip:
                continue
            items.append({"sha256": h, "label": "benign",
                          "source": r.get("source", ""), "family": r.get("family", "")})
    random.Random(42).shuffle(items)      # ngat giua chung van uoc luong khong thien lech
    return items


def print_summary(rows):
    print("\n" + "=" * 74)
    print("KIEM CHUNG NHAN BENIGN qua VirusTotal (muc tieu: xac nhan SACH)")
    print("=" * 74)
    n = len(rows)
    ok = sum(1 for r in rows if r["verdict"] == "confirmed_clean")
    low = sum(1 for r in rows if r["verdict"] == "low_detection_benign")
    bad = sum(1 for r in rows if r["verdict"] == "detected_as_malware")
    nf = sum(1 for r in rows if r["verdict"] == "not_found")
    if not n:
        print("  (chua co ket qua)"); print("=" * 74); return
    print("  Tong da tra                 : %d" % n)
    print("  0 engine  -> nhan DUNG sach : %d  (%.1f%%)" % (ok, ok / n * 100))
    print("  1-2 engine-> gan nhu sach   : %d" % low)
    print("  >2 engine -> NHAN SAI (malware!) : %d  <== NGUY HIEM" % bad)
    print("  khong co tren VT            : %d" % nf)
    if bad:
        print("  => %d file gan 'benign' that ra la MALWARE -> can loai/doi nhan." % bad)
    print("=" * 74)


def main():
    ap = argparse.ArgumentParser(description="Kiem chung benign con lai qua VirusTotal.")
    ap.add_argument("--labels", type=Path, default=INTERIM / "labels.csv")
    ap.add_argument("--sources", nargs="+", default=None,
                    help="Chi tra cac source nay (mac dinh: moi benign chua kiem chung).")
    ap.add_argument("--report", type=Path, default=INTERIM / "vt_benign.csv")
    ap.add_argument("--cache", type=Path, default=INTERIM / "vt_cache.json")
    ap.add_argument("--api-keys", default=os.environ.get("VT_API_KEYS", ""))
    ap.add_argument("--api-key", default=os.environ.get("VT_API_KEY", ""))
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    eng = _load_engine()

    keys = [k.strip() for k in args.api_keys.split(",") if k.strip()]
    if not keys and args.api_key:
        keys = [args.api_key.strip()]
    if not keys:
        raise SystemExit("Thieu key. Dat VT_API_KEYS (nhieu) hoac VT_API_KEY (mot).")
    pool = eng.KeyPool(keys)
    print("So API key: %d -> %.1f req/phut, ~%d/ngay." % (
        len(keys), pool.RATE_PER_KEY_PER_MIN * len(keys), 500 * len(keys)))

    skip = already_scanned()
    items = build_queue(args.labels, args.sources, skip)
    import collections
    bysrc = collections.Counter(i["source"] for i in items)
    print("Benign chua kiem chung: %d mau" % len(items))
    for s, c in bysrc.most_common():
        print("   %-20s %d" % (s, c))

    cache = eng.load_cache(args.cache)
    print("Cache hien co: %d hash." % len(cache))

    existing = {}
    if args.report.exists():
        with open(args.report, encoding="utf-8") as f:
            existing = {r["sha256"]: r for r in csv.DictReader(f)}

    todo = [it for it in items if it["sha256"] not in existing]
    if args.limit:
        todo = todo[:args.limit]
    print("Da xong: %d | con lai: %d | lan nay xu ly: %d"
          % (len(existing), len(items) - len(existing), len(todo)))

    report_rows = list(existing.values())
    n_net = n_cache = 0
    for it in todo:
        sha = it["sha256"]
        if sha in cache:
            raw = cache[sha]; n_cache += 1
        else:
            try:
                raw = pool.fetch(sha)
            except eng.QuotaExhausted:
                print("TAT CA key het quota ngay. Dung, luu tien do. Chay lai mai de tiep.")
                break
            if raw is None:
                continue
            cache[sha] = raw; n_net += 1
            if n_net % 10 == 0:
                eng.save_cache(cache, args.cache)
            time.sleep(pool.sleep_between)
        row = eng.parse_vt_response(raw, sha, it["label"], it["source"])
        row["family"] = it["family"]
        report_rows.append(row); existing[sha] = row
        if (n_net + n_cache) % 20 == 0:
            print("  [%d/%d] %s (%s) verdict=%s %s"
                  % (n_net + n_cache, len(todo), sha[:12], it["source"],
                     row["verdict"], row["detection_ratio"]))

    eng.save_cache(cache, args.cache)

    cols = ["sha256", "label", "source", "found_on_vt", "malicious", "suspicious",
            "harmless", "undetected", "total_engines", "detection_ratio", "verdict",
            "av_families", "first_submission", "last_analysis_date", "family"]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with open(args.report, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in report_rows:
            w.writerow(r)
    sus = [r for r in report_rows if r.get("verdict") in ("detected_as_malware", "not_found")]
    sus_path = args.report.with_name(args.report.stem + "_suspicious.csv")
    with open(sus_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sus:
            w.writerow(r)

    print("\nDa luu: %s (%d dong) | %s (%d dong)"
          % (args.report, len(report_rows), sus_path, len(sus)))
    print("Query that: %d | tu cache: %d | %s" % (n_net, n_cache, pool.report()))
    print_summary(report_rows)
    remaining = len(items) - len(existing)
    if remaining > 0:
        print("\nCon %d mau chua tra. Chay lai lenh nay (tu cong don)." % remaining)


if __name__ == "__main__":
    main()
