"""
make_behavior_labels.py — Gộp nhãn hành vi multi-label CUỐI CÙNG (per-sample, phủ 100%).
Chạy HOST. Ưu tiên nguồn per-sample sạch nhất có cho mỗi mẫu:
   1. ClarAVy BEH (đồng thuận AV, có phiếu)        -> label_source=claravy
   2. Triage vi_tags (MB get_info, phủ rộng nhất)   -> label_source=triage_vitag
   3. signature tải về (behavior_family_map)        -> label_source=family_fallback

Giữ cột claravy_roles / vitag_roles riêng để đối chiếu chéo.

Nguồn:
  behavior_hashlist.csv     sha256 -> signature            [phủ 100%]
  behavior_claravy.csv      sha256 -> roles (BEH), family   [phần đã quét VT]
  bazaar_intel.csv          sha256 -> vi_tags (Triage)      [phủ rộng ~88%]
  behavior_family_map.csv   signature -> roles              [fallback]

Usage:  python scripts/make_behavior_labels.py
"""
from __future__ import annotations
import argparse, csv
from collections import Counter
from pathlib import Path

ROLES = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]

# Triage vi_tag (từ bazaar_intel) -> vai trò. Chỉ map tag HÀNH VI; bỏ tactic
# (collection/discovery/exfiltration/persistence/execution/evasion) vì không thuộc 6 vai trò.
VITAG2ROLE = {
    "rat": "backdoor", "backdoor": "backdoor",
    "stealer": "stealer", "spyware": "stealer", "keylogger": "stealer",
    "infostealer": "stealer", "grabber": "stealer",
    "downloader": "loader", "dropper": "loader", "loader": "loader",
    "ransomware": "ransomware",
    "banker": "banking", "banking": "banking",
    "worm": "worm",
}


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if Path(p).exists() else []


def vitags_to_roles(vi: str) -> list:
    out = set()
    for t in (vi or "").split("|"):
        t = t.strip().lower()
        # tag dạng 'family:agenttesla' -> bỏ tiền tố
        if ":" in t:
            t = t.split(":", 1)[1]
        if t in VITAG2ROLE:
            out.add(VITAG2ROLE[t])
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashlist", type=Path, default=Path("data/interim/behavior_hashlist.csv"))
    ap.add_argument("--claravy", type=Path, default=Path("data/interim/behavior_claravy.csv"))
    ap.add_argument("--bazaar", type=Path, default=Path("data/interim/bazaar_intel.csv"))
    ap.add_argument("--fammap", type=Path, default=Path("data/external/behavior_family_map.csv"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/behavior_labels.csv"))
    args = ap.parse_args()

    sig2roles = {}
    for r in load(args.fammap):
        sig2roles[r["bazaar_signature"].lower()] = [b.strip() for b in r["behaviors"].split("|") if b.strip()]
    cla = {r["sha256"].lower(): r for r in load(args.claravy)}
    baz = {r["sha256"].lower(): r for r in load(args.bazaar)}

    rows_in = load(args.hashlist)
    if not rows_in:
        raise SystemExit("Thiếu behavior_hashlist.csv")

    out_rows, src_cnt, role_cnt = [], Counter(), Counter()
    for r in rows_in:
        sha = r["sha256"].lower(); sig = r["family"]
        c = cla.get(sha); b = baz.get(sha)
        claravy_family = (c.get("family") if c else "") or ""
        claravy_roles = sorted({x for x in (c.get("roles", "").split("|") if c else []) if x})
        vitag_roles = vitags_to_roles(b.get("vi_tags") if b else "")

        if claravy_roles:
            roles, src = claravy_roles, "claravy"
        elif vitag_roles:
            roles, src = vitag_roles, "triage_vitag"
        else:
            roles, src = sorted(set(sig2roles.get(sig.lower(), []))), "family_fallback"

        src_cnt[src] += 1
        for x in roles:
            role_cnt[x] += 1
        row = {"sha256": sha, "signature": sig, "claravy_family": claravy_family,
               "claravy_roles": "|".join(claravy_roles), "vitag_roles": "|".join(vitag_roles),
               "roles": "|".join(roles), "label_source": src}
        for role in ROLES:
            row[role] = 1 if role in roles else 0
        out_rows.append(row)

    cols = ["sha256", "signature", "claravy_family", "claravy_roles", "vitag_roles",
            "roles", "label_source"] + ROLES
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out_rows)

    print(f"{len(out_rows)} mẫu → {args.out}")
    print("Nguồn nhãn:", dict(src_cnt))
    print("Phân bố vai trò (multi-label):")
    for role in ROLES:
        print(f"  {role:11s} {role_cnt.get(role,0)}")
    print(f"  (không có vai trò nào: {sum(1 for r in out_rows if not r['roles'])})")


if __name__ == "__main__":
    main()
