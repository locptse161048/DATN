"""
train_behavior.py — Huấn luyện PHÂN LOẠI HÀNH VI (MULTI-LABEL, 6 vai trò).
Sigmoid + BCEWithLogitsLoss(pos_weight per-label). Đánh giá: per-label F1, macro-F1,
micro-F1, mAP, per-label ROC-AUC, subset-accuracy (khớp đủ 6). Tái dùng factory.

Usage:
    python scripts/train_behavior.py --config configs/behavior_densenet121_224_s42.yaml
"""
from __future__ import annotations
import argparse, csv, json, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from PIL import Image
from torchvision import transforms

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.models.factory import build_model                    # noqa: E402
from src.utils.config import load_config, get                 # noqa: E402
from src.utils.logger import get_logger                       # noqa: E402
from src.utils.seed import set_seed                           # noqa: E402

import matplotlib; matplotlib.use("Agg")                      # noqa: E402
import matplotlib.pyplot as plt                               # noqa: E402
from sklearn.metrics import (f1_score, average_precision_score, roc_auc_score,  # noqa: E402
                             precision_recall_fscore_support)

ROLES = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]


class BehaviorDataset(Dataset):
    def __init__(self, split_csv, channel_stats, img_size, train, augment, image_root):
        rows = list(csv.DictReader(open(split_csv, encoding="utf-8")))
        self.image_root = Path(image_root); self.img_size = img_size
        # bỏ mẫu chưa có ảnh (tránh crash)
        self.rows = [r for r in rows if Path(self._path(r)).exists()]
        dropped = len(rows) - len(self.rows)
        if dropped:
            print(f"[{Path(split_csv).name}] bỏ {dropped} mẫu chưa có ảnh")
        st = json.loads(Path(channel_stats).read_text(encoding="utf-8"))
        tfm = [transforms.Resize((img_size, img_size))]
        if train and augment:
            tfm += [transforms.RandomApply([transforms.RandomAffine(0, translate=(0.02, 0.02))], p=0.3)]
        tfm += [transforms.ToTensor(), transforms.Normalize(st["mean"], st["std"])]
        self.transform = transforms.Compose(tfm)
        self.labels = [[float(r[l]) for l in ROLES] for r in self.rows]

    def _path(self, r):
        sha = r["sha256"]
        return str(self.image_root / str(self.img_size) / sha[:2] / f"{sha}.png")

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        img = Image.open(self._path(self.rows[i])).convert("RGB")
        return self.transform(img), torch.tensor(self.labels[i], dtype=torch.float32)

    def pos_weight(self):
        Y = np.array(self.labels); pos = Y.sum(0); neg = len(Y) - pos
        return torch.tensor(neg / np.clip(pos, 1, None), dtype=torch.float32)


def make_loaders(cfg, logger):
    sd = Path(get(cfg, "data.split_dir", "data/interim"))
    stats = get(cfg, "data.channel_stats", "data/interim/channel_stats_behavior.json")
    img = get(cfg, "data.img_size", 224); bs = get(cfg, "data.batch_size", 32)
    nw = get(cfg, "data.num_workers", 4); aug = get(cfg, "data.augment", False)
    prefix = get(cfg, "data.split_prefix", "behavior_split")
    image_root = get(cfg, "data.image_root", "data/processed_behavior")
    tr = BehaviorDataset(sd / f"{prefix}_train.csv", stats, img, True, aug, image_root)
    va = BehaviorDataset(sd / f"{prefix}_val.csv", stats, img, False, False, image_root)
    te = BehaviorDataset(sd / f"{prefix}_test.csv", stats, img, False, False, image_root)
    logger.info("train=%d | val=%d | test=%d", len(tr), len(va), len(te))
    return (tr,
            DataLoader(tr, bs, shuffle=True, num_workers=nw, pin_memory=True, drop_last=True),
            DataLoader(va, bs, shuffle=False, num_workers=nw, pin_memory=True),
            DataLoader(te, bs, shuffle=False, num_workers=nw, pin_memory=True))


@torch.no_grad()
def predict(model, loader, device):
    model.eval(); Y = []; P = []
    for x, y in loader:
        p = torch.sigmoid(model(x.to(device, non_blocking=True)))
        P.append(p.cpu().numpy()); Y.append(y.numpy())
    return np.vstack(Y), np.vstack(P)


def score(Y, P, thr=0.5):
    pred = (P >= thr).astype(int)
    macro = float(f1_score(Y, pred, average="macro", zero_division=0))
    micro = float(f1_score(Y, pred, average="micro", zero_division=0))
    subset = float((pred == Y).all(1).mean())
    return macro, micro, subset


def full_report(Y, P, out_dir: Path, thr=0.5):
    pred = (P >= thr).astype(int)
    pr, rc, f1, sup = precision_recall_fscore_support(Y, pred, average=None,
                                                      labels=range(len(ROLES)), zero_division=0)
    aucs, aps = [], []
    for j in range(len(ROLES)):
        try: aucs.append(float(roc_auc_score(Y[:, j], P[:, j])))
        except Exception: aucs.append(float("nan"))
        try: aps.append(float(average_precision_score(Y[:, j], P[:, j])))
        except Exception: aps.append(float("nan"))
    macro, micro, subset = score(Y, P, thr)
    mAP = float(np.nanmean(aps)); macro_auc = float(np.nanmean(aucs))
    with open(out_dir / "per_role.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["role", "precision", "recall", "f1", "roc_auc", "ap", "support"])
        for j, r in enumerate(ROLES):
            w.writerow([r, round(float(pr[j]), 4), round(float(rc[j]), 4), round(float(f1[j]), 4),
                        round(aucs[j], 4), round(aps[j], 4), int(sup[j])])
    # biểu đồ per-role F1 & AUC
    x = np.arange(len(ROLES)); fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(x - 0.2, f1, 0.4, label="F1@0.5"); ax.bar(x + 0.2, aucs, 0.4, label="ROC-AUC")
    ax.set_xticks(x); ax.set_xticklabels(ROLES, rotation=20); ax.set_ylim(0, 1); ax.legend()
    ax.set_title(f"Hành vi multi-label — macroF1={macro:.3f} · microF1={micro:.3f} · mAP={mAP:.3f}")
    fig.tight_layout(); fig.savefig(out_dir / "behavior_per_role.png", dpi=150); plt.close(fig)
    metrics = {"macro_f1": macro, "micro_f1": micro, "subset_acc": subset, "mAP": mAP,
               "macro_auc": macro_auc, "n_labels": len(ROLES),
               "per_role_f1": {ROLES[j]: float(f1[j]) for j in range(len(ROLES))},
               "per_role_auc": {ROLES[j]: aucs[j] for j in range(len(ROLES))}}
    (out_dir / "behavior_metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    return metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, required=True)
    args = ap.parse_args()
    cfg = load_config(args.config)
    run = get(cfg, "run_name", "behavior_run"); seed = get(cfg, "seed", 42); set_seed(seed)
    run_dir = Path(get(cfg, "paths.out_dir", "experiments")) / f"{run}_{int(time.time())}"
    run_dir.mkdir(parents=True, exist_ok=True)
    logger = get_logger(run, log_file=str(run_dir / "train.log"))
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info("Device: %s | run_dir: %s", device, run_dir)

    tr_ds, tr, va, te = make_loaders(cfg, logger)
    model = build_model(get(cfg, "model.name", "densenet121"), len(ROLES),
                        get(cfg, "model.pretrained", True), False,
                        get(cfg, "model.in_chans", 3)).to(device)
    pw = tr_ds.pos_weight().to(device) if get(cfg, "train.pos_weight", True) else None
    criterion = nn.BCEWithLogitsLoss(pos_weight=pw)
    logger.info("pos_weight: %s", None if pw is None else [round(float(v), 2) for v in pw])
    lr = get(cfg, "train.lr", 1e-4); wd = get(cfg, "train.weight_decay", 1e-4)
    epochs = get(cfg, "train.epochs", 40); patience = get(cfg, "train.early_stop_patience", 8)
    use_amp = get(cfg, "train.amp", True) and device == "cuda"
    opt = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr, weight_decay=wd)
    sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    scaler = torch.cuda.amp.GradScaler(enabled=use_amp)
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()

    best, best_ep, bad, hist = -1.0, 0, 0, []
    for ep in range(1, epochs + 1):
        model.train(); t0 = time.time(); rl = 0.0
        for x, y in tr:
            x = x.to(device, non_blocking=True); y = y.to(device, non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.cuda.amp.autocast(enabled=use_amp):
                loss = criterion(model(x), y)
            scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
            rl += loss.item() * x.size(0)
        sch.step(); et = time.time() - t0
        Yv, Pv = predict(model, va, device); macro, micro, subset = score(Yv, Pv)
        logger.info("Epoch %02d/%d loss=%.4f | val macroF1=%.4f microF1=%.4f subset=%.4f | %.0fs",
                    ep, epochs, rl / len(tr.dataset), macro, micro, subset, et)
        hist.append({"epoch": ep, "loss": rl / len(tr.dataset), "val_macro_f1": macro,
                     "epoch_time_s": et})
        if macro > best:
            best, best_ep, bad = macro, ep, 0
            torch.save({"epoch": ep, "model_state": model.state_dict(), "config": cfg,
                        "roles": ROLES, "val_macro_f1": best}, run_dir / "best.pt")
        else:
            bad += 1
            if bad >= patience:
                logger.info("Early stop ep %d (best %d, macroF1=%.4f)", ep, best_ep, best); break

    logger.info("XONG. Best val macro-F1=%.4f (ep %d)", best, best_ep)
    fig_dir = run_dir / "figures"; fig_dir.mkdir(exist_ok=True)
    ck = torch.load(run_dir / "best.pt", map_location=device, weights_only=False)
    model.load_state_dict(ck["model_state"])
    Yt, Pt = predict(model, te, device)
    rep = full_report(Yt, Pt, fig_dir)
    logger.info("TEST macroF1=%.4f microF1=%.4f mAP=%.4f subsetAcc=%.4f",
                rep["macro_f1"], rep["micro_f1"], rep["mAP"], rep["subset_acc"])
    cost = {"run_name": run, "model": get(cfg, "model.name"), "task": "behavior", "n_labels": len(ROLES),
            "n_epochs": len(hist), "best_epoch": best_ep,
            "total_time_s": sum(h["epoch_time_s"] for h in hist),
            "avg_epoch_time_s": sum(h["epoch_time_s"] for h in hist) / max(1, len(hist)),
            "peak_gpu_mem_mb": (torch.cuda.max_memory_allocated() / 1024**2) if device == "cuda" else None,
            "test_macro_f1": rep["macro_f1"], "test_micro_f1": rep["micro_f1"], "test_mAP": rep["mAP"]}
    (run_dir / "cost.json").write_text(json.dumps(cost, indent=2, ensure_ascii=False))
    logger.info("Đã lưu: best.pt, behavior_metrics.json, per_role.csv, behavior_per_role.png")


if __name__ == "__main__":
    main()
