"""
openset_hard_samples.py — Liet ke cac mau KHO cua bo phat hien HO LA (open-set).

Doc lai diem da tinh (results/openset/openset_scores.npz) va ghep voi sha256 -> xuat 3 nhom:
  1. FALSE POSITIVE  — ho QUEN bi cham diem CAO (bi bao nham la "la"); sap xep giam dan.
  2. FALSE NEGATIVE  — ho LA bi cham diem THAP (model tuong la ho quen) -> mau kho nhat.
  3. BORDERLINE      — mau nam SAT nguong (ca 2 phia), |score - threshold| nho nhat.

KHONG can GPU, KHONG can torch — chi doc file da luu.

Usage:
  python scripts/openset_hard_samples.py --method maha --top 20
"""
from __future__ import annotations
import argparse, csv
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def rows_of(csv_path):
    return list(csv.DictReader(open(csv_path, encoding="utf-8")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="maha", choices=["maha", "knn_l2", "knn_cos", "msp"])
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--scores", type=Path, default=ROOT / "results/openset/openset_scores.npz")
    ap.add_argument("--metrics", type=Path, default=ROOT / "results/openset/openset_metrics.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "results/openset/hard_samples.csv")
    args = ap.parse_args()

    d = np.load(args.scores)
    s_known = d[f"{args.method}_known"]
    s_unknown = d[f"{args.method}_unknown"]
    thr = float(next(r["threshold"] for r in rows_of(args.metrics) if r["method"] == args.method))

    known = rows_of(ROOT / "data/interim/family_split_test.csv")
    unknown = rows_of(ROOT / "data/interim/openset_unknown.csv")
    assert len(known) == len(s_known) and len(unknown) == len(s_unknown), "lech so dong!"

    recs = []
    for r, s in zip(known, s_known):
        recs.append({"group": "known", "family": r["family"], "sha256": r["sha256"],
                     "score": float(s), "flag": "FALSE_POSITIVE" if s >= thr else "ok",
                     "dist_to_thr": float(abs(s - thr)), "path": r["image_path"]})
    for r, s in zip(unknown, s_unknown):
        recs.append({"group": "unknown", "family": r["family"], "sha256": r["sha256"],
                     "score": float(s), "flag": "ok" if s >= thr else "FALSE_NEGATIVE",
                     "dist_to_thr": float(abs(s - thr)), "path": r["image_path"]})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
        w.writeheader(); w.writerows(sorted(recs, key=lambda r: r["dist_to_thr"]))

    def show(title, sel, n=args.top):
        print(f"\n{'='*78}\n{title}\n{'='*78}")
        print(f"{'family':20s} {'score':>10s} {'Δ nguong':>10s}  sha256")
        for r in sel[:n]:
            print(f"{r['family']:20s} {r['score']:10.2f} {r['dist_to_thr']:10.2f}  {r['sha256'][:32]}…")

    fp = sorted([r for r in recs if r["flag"] == "FALSE_POSITIVE"], key=lambda r: -r["score"])
    fn = sorted([r for r in recs if r["flag"] == "FALSE_NEGATIVE"], key=lambda r: r["score"])
    bl = sorted(recs, key=lambda r: r["dist_to_thr"])

    print(f"\nPhuong phap: {args.method} | nguong = {thr:.4f}")
    print(f"FALSE POSITIVE (ho quen bi bao nham): {len(fp)}/{len(known)} = {len(fp)/len(known):.1%}")
    print(f"FALSE NEGATIVE (ho la bi bo lot):     {len(fn)}/{len(unknown)} = {len(fn)/len(unknown):.1%}")

    show("1) FALSE NEGATIVE — ho LA ma model tuong la ho quen (KHO NHAT)", fn)
    show("2) FALSE POSITIVE — ho QUEN bi bao nham thanh 'la' (diem cao nhat)", fp)
    show("3) BORDERLINE — sat nguong nhat (ca 2 phia)", bl)
    print(f"\nDa luu day du: {args.out}")


if __name__ == "__main__":
    main()
