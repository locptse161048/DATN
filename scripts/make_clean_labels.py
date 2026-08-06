"""
make_clean_labels.py — Lam sach nhan theo VirusTotal (S6.3).

Ap CUNG MOT quy tac cho MOI nguon da kiem chung (RAT + MalwareBazaar + figshare),
XU LY HAI CHIEU:

  Dong MALWARE (label=1):
    VT 0 engine            -> NHAN SAI -> doi thanh BENIGN (label 0)
    VT 1..DROP_MAX / not_found -> vung xam -> LOAI
    VT >= KEEP_MIN         -> dung malware -> giu
  Dong BENIGN (label=0):
    VT > BENIGN_MAX engine -> that ra la MALWARE (nguy hiem) -> LOAI
    VT <= BENIGN_MAX / not_found / khong co verdict -> giu benign

Sinh file MOI, KHONG ghi de ban goc:
  labels.csv                    -> labels_clean.csv
  split_{train,val,test}.csv    -> split_clean_*.csv
  sweep_{train,val,test}.csv    -> sweep_clean_*.csv

Usage:
    python scripts/make_clean_labels.py --preview
    python scripts/make_clean_labels.py
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

INTERIM = Path("data/interim")
VT_FILES = ["vt_rat_full.csv", "vt_malwarebazaar.csv", "vt_figshare.csv", "vt_benign.csv"]

DROP_MAX = 4       # malware 1..4 engine = vung xam
KEEP_MIN = 5       # malware >=5 = giu
BENIGN_MAX = 2     # benign chap nhan toi da 2 engine; >2 = coi la malware -> loai


def load_vt(files):
    vt = {}
    for name in files:
        p = INTERIM / name
        if not p.exists():
            print("  [bo qua] chua co %s" % name)
            continue
        with open(p, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            vt[r["sha256"].lower()] = r
        print("  nap %-26s %6d verdict" % (name, len(rows)))
    return vt


def _mal(rec):
    try:
        return int(rec.get("malicious") or 0)
    except (ValueError, AttributeError):
        return 0


def decide(r, vt):
    """Tra ve (action, new_row). action: 'keep' | 'drop' | 'to_benign' | 'to_drop_benign'."""
    rec = vt.get(r["sha256"].lower())
    lab = r.get("label")
    if lab == "1":                                   # MALWARE
        if not rec:
            return "keep", r                          # chua kiem chung -> giu
        if rec.get("verdict") == "not_found":
            return "drop", None
        m = _mal(rec)
        if m == 0:
            nr = dict(r); nr["label"] = "0"
            nr["family"] = "benign_from_" + (r.get("family") or r.get("source", "?"))
            return "to_benign", nr
        if m <= DROP_MAX:
            return "drop", None
        return "keep", r                              # >=5 -> dung malware
    if lab == "0":                                   # BENIGN
        if not rec or rec.get("verdict") == "not_found":
            return "keep", r                          # khong co bang chung -> giu benign
        if _mal(rec) > BENIGN_MAX:
            return "drop_benign", None                # that ra la malware -> loai (nguy hiem)
        return "keep", r
    return "keep", r


def process_rows(rows):
    kept, st, by_src = [], Counter(), {}
    for r in rows:
        act, nr = decide(r, VT)
        s = r.get("source", "?")
        by_src.setdefault(s, Counter())
        if act == "keep":
            kept.append(nr); st["keep"] += 1
        elif act == "to_benign":
            kept.append(nr); st["mal_to_benign"] += 1; by_src[s]["mal_to_benign"] += 1
        elif act == "drop":
            st["mal_dropped"] += 1; by_src[s]["mal_dropped"] += 1
        elif act == "drop_benign":
            st["benign_dropped"] += 1; by_src[s]["benign_dropped"] += 1
    st["after_benign"] = sum(1 for r in kept if r["label"] == "0")
    st["after_malware"] = sum(1 for r in kept if r["label"] == "1")
    st["after_total"] = len(kept)
    st["by_src"] = by_src
    return kept, st


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fields))
        w.writeheader()
        for r in rows:
            w.writerow(r)


def process_split_file(prefix, part, preview):
    src = INTERIM / ("%s_%s.csv" % (prefix, part))
    with open(src, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    kept, st = process_rows(rows)
    if not preview:
        write_csv(INTERIM / ("%s_clean_%s.csv" % (prefix, part.replace("split_", "").replace("sweep_", ""))),
                  kept, fields)
    return st


def process_prefix(prefix, preview):
    print("\n=== %s ===" % prefix.upper())
    print("part   mal->ben  mal-loai  ben-loai |  benign malware   tong   ty-le")
    print("-" * 72)
    agg = Counter()
    for part in ["train", "val", "test"]:
        src = INTERIM / ("%s_%s.csv" % (prefix, part))
        with open(src, encoding="utf-8") as f:
            reader = csv.DictReader(f); fields = reader.fieldnames; rows = list(reader)
        kept, s = process_rows(rows)
        if not preview:
            write_csv(INTERIM / ("%s_clean_%s.csv" % (prefix, part)), kept, fields)
        for k in ["mal_to_benign", "mal_dropped", "benign_dropped"]:
            agg[k] += s[k]
        ratio = s["after_malware"] / max(1, s["after_benign"])
        print("%-6s %8d %9d %9d |  %6d %7d %7d %6.2f:1" % (
            part, s["mal_to_benign"], s["mal_dropped"], s["benign_dropped"],
            s["after_benign"], s["after_malware"], s["after_total"], ratio))
    print("-" * 72)
    print("Tong %s: %d mal->benign | %d mal loai | %d benign loai (that ra malware)" % (
        prefix, agg["mal_to_benign"], agg["mal_dropped"], agg["benign_dropped"]))


def process_labels(preview):
    """labels.csv -> labels_clean.csv (file don, khong chia train/val/test)."""
    src = INTERIM / "labels.csv"
    with open(src, encoding="utf-8") as f:
        reader = csv.DictReader(f); fields = reader.fieldnames; rows = list(reader)
    kept, s = process_rows(rows)
    print("\n=== LABELS.CSV ===")
    print("  mal->benign: %d | mal loai: %d | benign loai: %d" % (
        s["mal_to_benign"], s["mal_dropped"], s["benign_dropped"]))
    print("  Sau: benign %d + malware %d = %d (truoc %d)" % (
        s["after_benign"], s["after_malware"], s["after_total"], len(rows)))
    print("  Theo nguon (mal->ben / mal-loai / ben-loai):")
    for k in sorted(s["by_src"], key=lambda x: -sum(s["by_src"][x].values())):
        c = s["by_src"][k]
        if sum(c.values()):
            print("    %-16s %3d / %3d / %3d" % (k, c["mal_to_benign"], c["mal_dropped"], c["benign_dropped"]))
    if not preview:
        write_csv(INTERIM / "labels_clean.csv", kept, fields)


def main():
    global VT
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--vt-files", nargs="+", default=VT_FILES)
    args = ap.parse_args()

    print("Nap verdict VirusTotal:")
    VT = load_vt(args.vt_files)
    print("  TONG: %d hash co verdict" % len(VT))

    process_labels(args.preview)
    for prefix in ["split", "sweep"]:
        process_prefix(prefix, args.preview)

    if args.preview:
        print("\n[PREVIEW] chua ghi gi.")
    else:
        print("\nDa ghi: labels_clean.csv + split_clean_*.csv + sweep_clean_*.csv (ban goc giu nguyen).")


if __name__ == "__main__":
    main()
