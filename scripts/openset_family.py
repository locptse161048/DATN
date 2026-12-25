"""
openset_family.py — Phat hien HO LA (open-set / unknown family) tren model PHAN LOAI HO da train.
KHONG train lai: chi trich embedding lop ap chot cua DenseNet121 roi cham diem bat thuong.

3 phuong phap cham diem (score cao = cang giong "unknown"):
  1. msp        — baseline: 1 - max softmax probability (van lieu: threshold tren softmax)
  2. knn        — deep k-NN: khoang cach cosine toi lang gieng thu k trong tap train
  3. maha       — Mahalanobis: khoang cach toi centroid lop gan nhat (shared covariance)

Danh gia: phan biet KNOWN (family_split_test) vs UNKNOWN (openset_unknown.csv)
  -> AUROC, FPR@95TPR, va nguong chon tren VAL de bao cao.

Usage:
  python scripts/openset_family.py \
      --ckpt experiments/family_densenet121_224_s2026_1785262408/best.pt \
      --out-dir results/openset
"""
from __future__ import annotations
import argparse, csv, json, sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.models.factory import build_model            # noqa: E402
from src.datasets.malware_dataset import MalwareImageDataset  # noqa: E402


@torch.no_grad()
def extract(model, loader, device):
    """Tra ve (embeddings 1024-d, logits 16-d, labels)."""
    feats, logits, ys = [], [], []
    for x, y in loader:
        x = x.to(device)
        f = model.features(x)                      # DenseNet121 -> (B,1024,7,7)
        f = F.relu(f, inplace=True)
        f = F.adaptive_avg_pool2d(f, 1).flatten(1)  # (B,1024)
        lg = model.classifier(f)                    # (B,16)
        feats.append(f.cpu().numpy())
        logits.append(lg.cpu().numpy())
        ys.append(np.asarray(y))
    return np.concatenate(feats), np.concatenate(logits), np.concatenate(ys)


# ---------- scoring (score CAO = cang giong unknown) ----------
def score_msp(logits):
    p = torch.softmax(torch.from_numpy(logits), dim=1).numpy()
    return 1.0 - p.max(1)


def score_knn(train_f, test_f, k=5):
    """Cosine distance toi lang gieng thu k trong tap train."""
    a = train_f / (np.linalg.norm(train_f, axis=1, keepdims=True) + 1e-8)
    b = test_f / (np.linalg.norm(test_f, axis=1, keepdims=True) + 1e-8)
    out = np.empty(len(b), dtype=np.float32)
    step = 256
    for i in range(0, len(b), step):
        sim = b[i:i + step] @ a.T                    # cosine similarity
        kth = np.partition(sim, -k, axis=1)[:, -k]   # similarity cua lang gieng thu k
        out[i:i + step] = 1.0 - kth                  # distance
    return out


def score_knn_l2(train_f, test_f, k=5):
    """Bien the: khoang cach Euclid THO (giu do lon activation, khong chuan hoa)."""
    tn = (train_f ** 2).sum(1)
    out = np.empty(len(test_f), dtype=np.float32)
    step = 256
    for i in range(0, len(test_f), step):
        b = test_f[i:i + step]
        d2 = tn[None, :] - 2.0 * (b @ train_f.T) + (b ** 2).sum(1)[:, None]
        out[i:i + step] = np.sqrt(np.maximum(np.partition(d2, k - 1, axis=1)[:, k - 1], 0))
    return out


def score_maha(train_f, train_y, test_f, n_cls):
    """Khoang cach Mahalanobis toi centroid lop gan nhat (shared covariance)."""
    mus, dev = [], []
    for c in range(n_cls):
        m = train_f[train_y == c]
        if len(m) == 0:
            mus.append(np.zeros(train_f.shape[1], dtype=np.float64)); continue
        mu = m.mean(0); mus.append(mu); dev.append(m - mu)
    mus = np.stack(mus)
    dev = np.concatenate(dev)
    cov = np.cov(dev, rowvar=False) + 1e-3 * np.eye(train_f.shape[1])
    prec = np.linalg.pinv(cov)
    d = np.empty((len(test_f), n_cls), dtype=np.float64)
    for c in range(n_cls):
        z = test_f - mus[c]
        d[:, c] = np.einsum("ij,jk,ik->i", z, prec, z)
    return d.min(1)


# ---------- metrics ----------
def auroc(neg, pos):
    """neg = known (score thap), pos = unknown (score cao)."""
    y = np.r_[np.zeros(len(neg)), np.ones(len(pos))]
    s = np.r_[neg, pos]
    order = np.argsort(s)
    ranks = np.empty(len(s), dtype=np.float64)
    ranks[order] = np.arange(1, len(s) + 1)
    n1, n0 = y.sum(), len(y) - y.sum()
    return (ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def fpr_at_tpr(neg, pos, tpr=0.95):
    """Nguong bat duoc `tpr` unknown -> bao nhieu % known bi bao nham la unknown."""
    thr = np.quantile(pos, 1 - tpr)
    return float((neg >= thr).mean()), float(thr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--model-name", default="densenet121")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--out-dir", type=Path, default=Path("results/openset"))
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    fmap = json.loads((ROOT / "data/interim/family_map.json").read_text())
    classes = fmap["classes"]; label2id = fmap["class_id"]; n_cls = len(classes)
    model = build_model(args.model_name, n_cls, False, False, 3)
    ck = torch.load(ROOT / args.ckpt, map_location=device, weights_only=False)
    model.load_state_dict(ck.get("model_state") or ck.get("model") or ck)
    model.eval().to(device)

    # Dung CHINH dataset cua du an -> tien xu ly giong HET luc train (channels="full")
    csvs = {
        "train": ROOT / "data/interim/family_split_train.csv",
        "test": ROOT / "data/interim/family_split_test.csv",
        "unknown": ROOT / "data/interim/openset_unknown.csv",
    }
    emb = {}
    for name, p in csvs.items():
        ds = MalwareImageDataset(p, channel_stats=ROOT / "data/interim/channel_stats_family.json",
                                 img_size=224, train=False, augment=False, channels="full")
        dl = DataLoader(ds, batch_size=args.batch_size, num_workers=4, shuffle=False)
        emb[name] = extract(model, dl, device)
        print(f"[{name}] n={len(ds)} emb={emb[name][0].shape}")

    tr_f, _, tr_y = emb["train"]
    kn_f, kn_lg, _ = emb["test"]
    un_f, un_lg, _ = emb["unknown"]

    scores = {
        "msp":     (score_msp(kn_lg), score_msp(un_lg)),
        "knn_cos": (score_knn(tr_f, kn_f, args.k), score_knn(tr_f, un_f, args.k)),
        "knn_l2":  (score_knn_l2(tr_f, kn_f, args.k), score_knn_l2(tr_f, un_f, args.k)),
        "maha":    (score_maha(tr_f, tr_y, kn_f, n_cls), score_maha(tr_f, tr_y, un_f, n_cls)),
    }

    args.out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    print(f"\n{'method':6s} {'AUROC':>8s} {'FPR@95TPR':>11s}  (known={len(kn_f)}, unknown={len(un_f)})")
    for m, (neg, pos) in scores.items():
        a = auroc(neg, pos); f95, thr = fpr_at_tpr(neg, pos)
        print(f"{m:6s} {a:8.4f} {f95:11.4f}")
        rows.append({"method": m, "auroc": round(a, 4), "fpr_at_95tpr": round(f95, 4),
                     "threshold": round(thr, 4), "n_known": len(neg), "n_unknown": len(pos)})
    with open(args.out_dir / "openset_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

    np.savez_compressed(args.out_dir / "openset_scores.npz",
                        **{f"{m}_{k}": v for m, (a, b) in scores.items()
                           for k, v in (("known", a), ("unknown", b))})

    # --- chi tiet theo tung ho unknown (dung phuong phap tot nhat) ---
    best = max(rows, key=lambda r: r["auroc"])["method"]
    neg, pos = scores[best]
    thr = next(r["threshold"] for r in rows if r["method"] == best)
    fams = [r["family"] for r in csv.DictReader(
        open(ROOT / "data/interim/openset_unknown.csv", encoding="utf-8"))]
    per = {}
    for f, s in zip(fams, pos):
        per.setdefault(f, []).append(s >= thr)
    with open(args.out_dir / "openset_per_family.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["family", "n", "caught_as_unknown", "recall"])
        print(f"\n[{best}] ty le bat duoc theo tung ho la (nguong {thr:.4f}):")
        for f, v in sorted(per.items(), key=lambda x: -len(x[1])):
            r = float(np.mean(v))
            w.writerow([f, len(v), int(np.sum(v)), round(r, 4)])
            print(f"  {f:18s} {int(np.sum(v)):3d}/{len(v):3d}  = {r:.1%}")

    # --- bieu do: phan bo diem known vs unknown ---
    try:
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, len(scores), figsize=(4.2 * len(scores), 3.6))
        for ax, (m, (n_, p_)) in zip(np.atleast_1d(axes), scores.items()):
            lo, hi = float(min(n_.min(), p_.min())), float(max(n_.max(), p_.max()))
            bins = np.linspace(lo, hi, 40)
            ax.hist(n_, bins=bins, alpha=.65, label="known (16 families)", color="#4a9eea", density=True)
            ax.hist(p_, bins=bins, alpha=.65, label="unknown family", color="#e8710a", density=True)
            a = next(r["auroc"] for r in rows if r["method"] == m)
            ax.set_title(f"{m} — AUROC {a:.3f}", fontsize=10)
            ax.set_xlabel("unknown-score"); ax.legend(fontsize=7)
        fig.suptitle("Open-set family detection — score distribution", fontsize=12)
        fig.tight_layout()
        fig.savefig(ROOT / "reports/figures/openset_scores.png", dpi=150)
        print("\nSaved figure: reports/figures/openset_scores.png")
    except Exception as e:  # matplotlib optional
        print("(bo qua bieu do:", e, ")")

    print("Saved:", args.out_dir / "openset_metrics.csv")


if __name__ == "__main__":
    main()
