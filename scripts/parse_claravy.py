"""
parse_claravy.py — Parse output ClarAVy → CSV, map BEH tag → 6 vai trò của đồ án.
Chạy trên HOST sau khi có claravy_out.txt.

Dòng ClarAVy: <sha256>\t<detect_ratio>\tFAM:fam|conf%,BEH:tag|votes,BEH:...,VULN:...,PACKER:...
Ví dụ: cb327e...  60/72   FAM:wannacry|88.20%,BEH:ransom|15,BEH:exploit|7,VULN:cve_2017_0147|5

Usage:
    python scripts/parse_claravy.py --in data/interim/claravy_out.txt \
        --out data/interim/behavior_claravy.csv --min-votes 5
"""
from __future__ import annotations
import argparse, csv
from pathlib import Path

# BEH (category) của ClarAVy -> 6 vai trò
BEH2ROLE = {
    "backdoor": "backdoor", "rat": "backdoor",
    "spyware": "stealer", "infostealer": "stealer", "keylogger": "stealer",
    "stealer": "stealer", "grabber": "stealer",
    "downloader": "loader", "dropper": "loader", "loader": "loader",
    "ransom": "ransomware", "ransomware": "ransomware", "filecoder": "ransomware",
    "banker": "banking", "banking": "banking",
    "worm": "worm",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", type=Path, default=Path("data/interim/claravy_out.txt"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/behavior_claravy.csv"))
    ap.add_argument("--min-votes", type=int, default=5,
                    help="Chỉ nhận BEH tag có >= số phiếu AV này (ClarAVy mặc định 5).")
    args = ap.parse_args()
    if not args.inp.exists():
        raise SystemExit(f"Không thấy {args.inp} — chạy claravy trước.")

    rows = []
    for line in open(args.inp, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        parts = line.split("\t") if "\t" in line else line.split(None, 2)
        if len(parts) < 2:
            continue
        sha = parts[0].strip().lower()
        ratio = parts[1].strip() if len(parts) > 1 else ""
        tagfield = parts[2].strip() if len(parts) > 2 else ""
        family, fam_conf, beh_tags = "", "", []
        for tok in tagfield.split(","):
            tok = tok.strip()
            if not tok or ":" not in tok:
                continue
            typ, val = tok.split(":", 1)
            name = val.split("|")[0].strip().lower()
            score = val.split("|")[1].strip() if "|" in val else ""
            if typ == "FAM":
                family, fam_conf = name, score
            elif typ == "BEH":
                votes = 0
                try:
                    votes = int("".join(ch for ch in score if ch.isdigit()) or 0)
                except Exception:
                    votes = 0
                if votes >= args.min_votes:
                    beh_tags.append(name)
        roles = sorted({BEH2ROLE[b] for b in beh_tags if b in BEH2ROLE})
        rows.append({"sha256": sha, "vt_ratio": ratio, "family": family,
                     "fam_conf": fam_conf, "beh_tags": "|".join(beh_tags),
                     "roles": "|".join(roles)})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sha256", "vt_ratio", "family", "fam_conf",
                                          "beh_tags", "roles"])
        w.writeheader(); w.writerows(rows)

    from collections import Counter
    rc = Counter(r for row in rows for r in row["roles"].split("|") if r)
    print(f"{len(rows)} mẫu → {args.out}")
    print("Vai trò từ ClarAVy (BEH>=%d phiếu):" % args.min_votes)
    for role in ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]:
        print(f"  {role:11s} {rc.get(role, 0)}")
    print(f"  (không có BEH đủ phiếu: {sum(1 for r in rows if not r['roles'])})")


if __name__ == "__main__":
    main()
