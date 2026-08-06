"""
scan_figshare_vt.py — Kiem chung nhan figshare bang VirusTotal (CA HAI LOP)
==========================================================================
figshare khac RAT / MalwareBazaar o cho no co CA benign LAN malware:
    970 benign  + 8,970 malware = 9,940 mau

=> Phai kiem CA HAI CHIEU:
  * Phia MALWARE (8,970): VT >=5 engine  -> nhan dung.
                          VT 0 engine    -> nghi nhan sai (file that ra sach).
  * Phia BENIGN  (970)  : VT 0 engine    -> nhan dung (sach).
                          VT >2 engine   -> NGUY HIEM: gan benign nhung la MALWARE.

Vi sao uu tien BENIGN truoc:
  Mot file malware bi gan nham "benign" nguy hiem hon nhieu so voi chieu nguoc lai
  — no day model rang ma doc la vo hai, dau doc chinh lop benign von da khan hiem.
  Lai chi co 970 mau -> xong nhanh (~2 ngay). Nen hang doi = benign truoc, malware sau.
  Trong moi nhom da XAO TRON (seed 42) -> dung giua chung van uoc luong khong thien lech.

An toan: chi gui HASH, khong gui file PE. Tai dung engine verify_virustotal.py
(xoay nhieu key, cache chung vt_cache.json, dung sach khi het quota).

CAI DAT KEY (PowerShell):
    $env:VT_API_KEYS="key1,key2,key3"

CACH DUNG:
    .\datn-env\Scripts\python.exe scripts\scan_figshare_vt.py
    .\datn-env\Scripts\python.exe scripts\scan_figshare_vt.py --only benign   # chi 970 benign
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


def _load_engine():
    spec = importlib.util.spec_from_file_location(
        "vvt", str(ROOT / "scripts" / "verify_virustotal.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build_queue(labels_csv: Path, source: str, only: str) -> list[dict]:
    """benign TRUOC (it, rui ro cao), roi malware. Xao tron trong tung nhom."""
    benign, malware = [], []
    with open(labels_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("source") != source:
                continue
            item = {
                "sha256": r["sha256"].lower(),
                "label": "benign" if str(r.get("label")) == "0" else "malware",
                "source": r.get("source", ""),
                "family": r.get("family", ""),
            }
            (benign if item["label"] == "benign" else malware).append(item)
    rng = random.Random(42)
    rng.shuffle(benign); rng.shuffle(malware)
    if only == "benign":
        return benign
    if only == "malware":
        return malware
    return benign + malware          # uu tien benign


def print_two_sided_summary(rows: list[dict]) -> None:
    ben = [r for r in rows if r.get("label") == "benign"]
    mal = [r for r in rows if r.get("label") == "malware"]

    print("\n" + "=" * 78)
    print("KIEM CHUNG NHAN figshare — HAI CHIEU")
    print("=" * 78)

    if ben:
        ok = sum(1 for r in ben if r["verdict"] == "confirmed_clean")
        low = sum(1 for r in ben if r["verdict"] == "low_detection_benign")
        bad = sum(1 for r in ben if r["verdict"] == "detected_as_malware")
        nf = sum(1 for r in ben if r["verdict"] == "not_found")
        n = len(ben)
        print("\n  [BENIGN] da tra %d mau" % n)
        print("    0 engine        -> nhan DUNG (sach)      : %4d  (%.1f%%)" % (ok, ok / n * 100))
        print("    1-2 engine      -> nhieu kha nang van sach: %4d" % low)
        print("    >2 engine       -> NHAN SAI (that ra MALWARE) : %4d  <== NGUY HIEM" % bad)
        print("    khong co tren VT-> khong ket luan        : %4d" % nf)
        if bad:
            print("    => %d mau nay dang day model rang ma doc la vo hai. CAN LOAI/DOI NHAN." % bad)

    if mal:
        ok = sum(1 for r in mal if r["verdict"] == "confirmed_malware")
        low = sum(1 for r in mal if r["verdict"] == "low_detection")
        zero = sum(1 for r in mal if r["verdict"] == "clean_but_labeled_malware")
        nf = sum(1 for r in mal if r["verdict"] == "not_found")
        n = len(mal)
        print("\n  [MALWARE] da tra %d mau" % n)
        print("    >=5 engine      -> nhan DUNG             : %4d  (%.1f%%)" % (ok, ok / n * 100))
        print("    1-4 engine      -> vung xam              : %4d" % low)
        print("    0 engine        -> nghi NHAN SAI (sach)  : %4d" % zero)
        print("    khong co tren VT-> khong ket luan        : %4d" % nf)

    print("\n" + "-" * 78)
    print("  figshare la dataset hoc thuat da cong bo -> ky vong ty le nhan sai THAP.")
    print("  Neu dung vay: ghi vao bao cao rang nhan figshare da duoc kiem chung doc lap.")
    print("=" * 78)


def main():
    ap = argparse.ArgumentParser(description="Kiem chung nhan figshare qua VirusTotal (2 chieu).")
    ap.add_argument("--labels", type=Path, default=INTERIM / "labels.csv")
    ap.add_argument("--source", default="figshare")
    ap.add_argument("--only", choices=["all", "benign", "malware"], default="all",
                    help="Chi tra mot phia. Mac dinh 'all' = benign truoc roi malware.")
    ap.add_argument("--report", type=Path, default=INTERIM / "vt_figshare.csv")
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
    print("So API key: %d -> %.1f req/phut." % (len(keys), pool.RATE_PER_KEY_PER_MIN * len(keys)))

    items = build_queue(args.labels, args.source, args.only)
    n_ben = sum(1 for i in items if i["label"] == "benign")
    print("Hang doi '%s': %d mau (%d benign uu tien truoc, %d malware)."
          % (args.source, len(items), n_ben, len(items) - n_ben))

    cache = eng.load_cache(args.cache)
    print("Cache hien co: %d hash." % len(cache))

    existing: dict[str, dict] = {}
    if args.report.exists():
        with open(args.report, encoding="utf-8") as f:
            existing = {r["sha256"]: r for r in csv.DictReader(f)}

    todo = [it for it in items if it["sha256"] not in existing]
    if args.limit:
        todo = todo[:args.limit]
    print("Da xong: %d | con lai: %d | lan nay xu ly: %d"
          % (len(items) - (len(items) - len(existing)), len(items) - len(existing), len(todo)))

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
                  % (n_net + n_cache, len(todo), sha[:12], it["label"],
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

    # mau can xem lai: benign bi phat hien, hoac malware 0-engine / khong ro
    sus = [r for r in report_rows if r.get("verdict") in
           ("detected_as_malware", "clean_but_labeled_malware", "low_detection", "not_found")]
    sus_path = args.report.with_name(args.report.stem + "_suspicious.csv")
    with open(sus_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sus:
            w.writerow(r)

    print("\nDa luu: %s (%d dong) | %s (%d dong)"
          % (args.report, len(report_rows), sus_path, len(sus)))
    print("Query that: %d | tu cache: %d | %s" % (n_net, n_cache, pool.report()))
    print_two_sided_summary(report_rows)
    remaining = len(items) - len(existing)
    if remaining > 0:
        print("\nCon %d mau chua tra. Chay lai lenh nay (tu cong don)." % remaining)


if __name__ == "__main__":
    main()
