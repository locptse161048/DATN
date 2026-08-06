"""
make_behavior_confidence.py — Bảng ĐỘ TIN theo đồng thuận 3 nguồn per-sample.
Mỗi mẫu × mỗi vai trò → số nguồn đồng ý (0..3): ClarAVy (AV) · Triage vi_tags (động) · Capa (tĩnh).

Đầu vào:
  behavior_claravy.csv  (roles từ ClarAVy BEH)
  bazaar_intel.csv      (vi_tags Triage)
  capa_results.csv      (namespaces/attack → role)
  behavior_hashlist.csv (sha + signature, phủ 100%)

Đầu ra: data/interim/behavior_confidence.csv
  sha256, signature, <role>_votes (0-3) cho 6 vai trò, roles_ge1 (union), roles_ge2 (đồng thuận≥2),
  n_src_present, tier (high nếu có ≥1 vai trò ≥2 nguồn).

Usage:  python scripts/make_behavior_confidence.py
"""
from __future__ import annotations
import argparse, csv
from collections import Counter
from pathlib import Path

ROLES = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]

VITAG2ROLE = {
    "rat": "backdoor", "backdoor": "backdoor",
    "stealer": "stealer", "spyware": "stealer", "keylogger": "stealer",
    "infostealer": "stealer", "grabber": "stealer",
    "downloader": "loader", "dropper": "loader", "loader": "loader",
    "ransomware": "ransomware", "banker": "banking", "banking": "banking", "worm": "worm",
}
# Capa: namespace chứa / attack bắt đầu bằng / từ khoá -> role (giống make_verification_table)
ROLE_SIGNALS = {
    "backdoor":   {"ns": ["communication/c2", "communication/named-pipe", "communication/tcp",
                          "communication/dns", "host-interaction/network/connectivity"],
                   "att": ["T1071", "T1095", "T1571", "T1219", "T1090", "T1102"], "kw": ["c2", "backdoor"]},
    "stealer":    {"ns": ["collection/keylog", "collection/screenshot", "collection/browser",
                          "collection/database", "credential", "host-interaction/clipboard"],
                   "att": ["T1555", "T1552", "T1056", "T1113", "T1115", "T1005", "T1114", "T1539"],
                   "kw": ["keylog", "credential", "clipboard", "screenshot", "browser", "wallet"]},
    "loader":     {"ns": ["load-code/shellcode", "host-interaction/process/inject"],
                   "att": ["T1055", "T1620"], "kw": ["inject", "reflective"]},
    "ransomware": {"ns": ["impact/inhibit-system-recovery", "impact"],
                   "att": ["T1486", "T1490", "T1489", "T1491"], "kw": ["ransom", "shadow-copy"]},
    "banking":    {"ns": ["host-interaction/hook", "host-interaction/gui/hook"],
                   "att": ["T1185", "T1056.004"], "kw": ["webinject", "man-in-the-browser"]},
    "worm":       {"ns": ["lateral-movement", "communication/smb", "host-interaction/file-system/copy"],
                   "att": ["T1091", "T1021", "T1570", "T1080"], "kw": ["removable", "usb", "self-replicate", "worm"]},
}


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8", errors="ignore"))) if Path(p).exists() else []


def vitag_roles(vi):
    out = set()
    for t in (vi or "").split("|"):
        t = t.strip().lower()
        if ":" in t:
            t = t.split(":", 1)[1]
        if t in VITAG2ROLE:
            out.add(VITAG2ROLE[t])
    return out


def capa_roles(ns, att):
    ns = (ns or "").lower()
    att = [a.strip() for a in (att or "").split("|") if a.strip()]
    out = set()
    for role, sig in ROLE_SIGNALS.items():
        if (any(s in ns for s in sig["ns"]) or any(k in ns for k in sig["kw"])
                or any(a.startswith(tuple(sig["att"])) for a in att)):
            out.add(role)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashlist", type=Path, default=Path("data/interim/behavior_hashlist.csv"))
    ap.add_argument("--claravy", type=Path, default=Path("data/interim/behavior_claravy.csv"))
    ap.add_argument("--bazaar", type=Path, default=Path("data/interim/bazaar_intel.csv"))
    ap.add_argument("--capa", type=Path, default=Path("data/interim/capa_results.csv"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/behavior_confidence.csv"))
    args = ap.parse_args()

    cla = {r["sha256"].lower(): set(x for x in r["roles"].split("|") if x) for r in load(args.claravy)}
    baz = {r["sha256"].lower(): r for r in load(args.bazaar)}
    cap = {r["sha256"].lower(): r for r in load(args.capa)}

    rows_in = load(args.hashlist)
    out_rows = []
    tier_cnt = Counter()
    role_votes = {l: Counter() for l in ROLES}   # role -> {votes: count} (chỉ mẫu có ≥1 vote)
    for r in rows_in:
        sha = r["sha256"].lower(); sig = r["family"]
        c_roles = cla.get(sha, set())
        b = baz.get(sha); t_roles = vitag_roles(b.get("vi_tags")) if b else set()
        k = cap.get(sha); k_roles = capa_roles(k.get("namespaces"), k.get("attack_ids")) if k else set()
        n_present = (sha in cla) + (b is not None) + (k is not None)

        votes = {l: (l in c_roles) + (l in t_roles) + (l in k_roles) for l in ROLES}
        ge1 = [l for l in ROLES if votes[l] >= 1]
        ge2 = [l for l in ROLES if votes[l] >= 2]
        tier = "high" if ge2 else ("low" if ge1 else "none")
        tier_cnt[tier] += 1
        for l in ROLES:
            if votes[l] >= 1:
                role_votes[l][votes[l]] += 1

        row = {"sha256": sha, "signature": sig,
               "roles_ge1": "|".join(ge1), "roles_ge2": "|".join(ge2),
               "n_src_present": n_present, "tier": tier}
        for l in ROLES:
            row[l + "_votes"] = votes[l]
        out_rows.append(row)

    cols = (["sha256", "signature"] + [l + "_votes" for l in ROLES]
            + ["roles_ge1", "roles_ge2", "n_src_present", "tier"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out_rows)

    print(f"{len(out_rows)} mẫu → {args.out}")
    print("Tier (theo ≥2 nguồn đồng ý ít nhất 1 vai trò):", dict(tier_cnt))
    print(f"\n{'vai trò':11s}{'≥1 nguồn':>10s}{'3 nguồn':>9s}{'2 nguồn':>9s}{'1 nguồn':>9s}   %≥2")
    for l in ROLES:
        c = role_votes[l]; g1 = c[1] + c[2] + c[3]
        pct = (c[2] + c[3]) / g1 * 100 if g1 else 0
        print(f"{l:11s}{g1:>10d}{c[3]:>9d}{c[2]:>9d}{c[1]:>9d}   {pct:.0f}%")


if __name__ == "__main__":
    main()
