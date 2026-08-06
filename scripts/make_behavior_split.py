"""
make_behavior_split.py — Chia train/val/test cho bài HÀNH VI (multi-label).
Dùng ITERATIVE STRATIFICATION (greedy) để giữ phân bố 6 vai trò đều qua các split —
cách đúng cho multi-label (stratify thường theo 1 lớp không áp dụng được).

Đầu vào : data/interim/behavior_labels.csv (sha256, signature, roles, 6 cột nhị phân)
Đầu ra  : data/interim/behavior_split_{train,val,test}.csv
           (sha256, signature, roles, split, + 6 cột nhị phân)

Usage:  python scripts/make_behavior_split.py --ratios 0.7 0.15 0.15 --seed 42
"""
from __future__ import annotations
import argparse, csv, random
from collections import Counter
from pathlib import Path

ROLES = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]
SPLITS = ["train", "val", "test"]


def iterative_stratify(rows, ratios, seed):
    """Sechidis 2011 — chia nhãn HIẾM trước, mỗi mẫu vào fold còn 'thèm' nhãn đó nhất."""
    rng = random.Random(seed)
    n = len(rows)
    Y = [set(l for l in ROLES if rows[i][l] == "1") for i in range(n)]
    total = {l: sum(1 for y in Y if l in y) for l in ROLES}
    desired = {s: {l: ratios[s] * total[l] for l in ROLES} for s in SPLITS}   # remaining need/label
    desired_n = {s: ratios[s] * n for s in SPLITS}                            # remaining need/total
    assign = [None] * n
    label_samples = {l: set(i for i in range(n) if l in Y[i]) for l in ROLES}

    while True:
        active = [l for l in ROLES if label_samples[l]]
        if not active:
            break
        L = min(active, key=lambda l: len(label_samples[l]))   # nhãn hiếm nhất còn mẫu
        for i in sorted(label_samples[L], key=lambda _: rng.random()):
            if assign[i] is not None:
                continue
            # fold có desired[L] lớn nhất (thèm nhãn L nhất); tie: còn chỗ tổng nhiều nhất
            s = max(SPLITS, key=lambda s: (desired[s][L], desired_n[s], rng.random()))
            assign[i] = s
            desired_n[s] -= 1
            for l in Y[i]:
                desired[s][l] -= 1
                label_samples[l].discard(i)

    for i in range(n):                                          # mẫu không nhãn (nếu có)
        if assign[i] is None:
            s = max(SPLITS, key=lambda s: (desired_n[s], rng.random()))
            assign[i] = s
            desired_n[s] -= 1
    return assign


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", type=Path, default=Path("data/interim/behavior_labels.csv"))
    ap.add_argument("--out-dir", type=Path, default=Path("data/interim"))
    ap.add_argument("--ratios", type=float, nargs=3, default=[0.7, 0.15, 0.15])
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.labels, encoding="utf-8")))
    if not rows:
        raise SystemExit("Thiếu behavior_labels.csv")
    ratios = dict(zip(SPLITS, args.ratios))
    assign = iterative_stratify(rows, ratios, args.seed)

    cols = ["sha256", "signature", "roles", "split"] + ROLES
    per_split = {s: [] for s in SPLITS}
    for r, s in zip(rows, assign):
        out = {"sha256": r["sha256"], "signature": r["signature"],
               "roles": r["roles"], "split": s}
        for l in ROLES:
            out[l] = r[l]
        per_split[s].append(out)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for s in SPLITS:
        p = args.out_dir / f"behavior_split_{s}.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(per_split[s])

    # In kiểm tra phân bố per-split
    print(f"Tổng {len(rows)} | " + " ".join(f"{s}={len(per_split[s])}" for s in SPLITS))
    print(f"{'vai trò':11s}" + "".join(f"{s:>10s}" for s in SPLITS) + "   (tỉ lệ %)")
    for l in ROLES:
        cnts = {s: sum(1 for r in per_split[s] if r[l] == "1") for s in SPLITS}
        tot = sum(cnts.values())
        pct = "/".join(f"{cnts[s]/tot*100:.0f}" if tot else "0" for s in SPLITS)
        print(f"{l:11s}" + "".join(f"{cnts[s]:>10d}" for s in SPLITS) + f"   {pct}")
    print("→ data/interim/behavior_split_{train,val,test}.csv")


if __name__ == "__main__":
    main()
