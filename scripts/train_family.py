"""
train_family.py — Huấn luyện PHÂN LOẠI HỌ (S5.4c, đa lớp 16 lớp).
Khác train.py (nhị phân) ở khâu ĐÁNH GIÁ: macro-F1, per-class P/R/F1,
confusion 16x16, top-3 accuracy. Tái dùng dataset + factory.

Usage:
    python scripts/train_family.py --config configs/family_densenet121_224_s42.yaml
"""
from __future__ import annotations
import argparse, csv, json, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.datasets.malware_dataset import MalwareImageDataset  # noqa: E402
from src.models.factory import build_model                    # noqa: E402
from src.utils.config import load_config, get                 # noqa: E402
from src.utils.logger import get_logger                       # noqa: E402
from src.utils.seed import set_seed                           # noqa: E402

import matplotlib; matplotlib.use("Agg")                      # noqa: E402
import matplotlib.pyplot as plt                               # noqa: E402
from sklearn.metrics import (f1_score, accuracy_score, confusion_matrix,  # noqa: E402
                             precision_recall_fscore_support, top_k_accuracy_score)


def make_loaders(cfg, logger):
    sd = Path(get(cfg, "data.split_dir", "data/interim"))
    stats = get(cfg, "data.channel_stats", "data/interim/channel_stats_family.json")
    img = get(cfg, "data.img_size", 224)
    chan = get(cfg, "data.channels", "full")
    bs = get(cfg, "data.batch_size", 32)
    nw = get(cfg, "data.num_workers", 4)
    aug = get(cfg, "data.augment", False)
    prefix = get(cfg, "data.split_prefix", "family_split")
    image_root = get(cfg, "data.image_root", None)
    tr = MalwareImageDataset(sd / f"{prefix}_train.csv", stats, img, True, aug, chan, image_root)
    va = MalwareImageDataset(sd / f"{prefix}_val.csv", stats, img, False, False, chan, image_root)
    te = MalwareImageDataset(sd / f"{prefix}_test.csv", stats, img, False, False, chan, image_root)
    logger.info("train=%d | val=%d | test=%d", len(tr), len(va), len(te))
    return (tr,
            DataLoader(tr, bs, shuffle=True, num_workers=nw, pin_memory=True, drop_last=True),
            DataLoader(va, bs, shuffle=False, num_workers=nw, pin_memory=True),
            DataLoader(te, bs, shuffle=False, num_workers=nw, pin_memory=True))


def class_weights(ds, ncls, device):
    c = ds.class_counts(); total = sum(c.values())
    return torch.tensor([total / (ncls * c.get(i, 1)) for i in range(ncls)],
                        dtype=torch.float32, device=device)


@torch.no_grad()
def predict(model, loader, device, ncls):
    model.eval(); ys = []; ps = []; probs = []
    for x, y in loader:
        out = model(x.to(device, non_blocking=True))
        pr = torch.softmax(out, 1)
        ps += out.argmax(1).cpu().tolist(); probs += pr.cpu().tolist(); ys += y.tolist()
    return np.array(ys), np.array(ps), np.array(probs)


def evaluate(model, loader, device, ncls):
    y, p, _ = predict(model, loader, device, ncls)
    return {"acc": float(accuracy_score(y, p)),
            "macro_f1": float(f1_score(y, p, average="macro", labels=range(ncls), zero_division=0))}


def full_report(y, p, prob, class_names, out_dir: Path):
    ncls = len(class_names)
    labels = list(range(ncls))
    pr, rc, f1, sup = precision_recall_fscore_support(y, p, labels=labels, zero_division=0)
    macro_f1 = float(f1_score(y, p, average="macro", labels=labels, zero_division=0))
    weighted_f1 = float(f1_score(y, p, average="weighted", labels=labels, zero_division=0))
    acc = float(accuracy_score(y, p))
    try:
        top3 = float(top_k_accuracy_score(y, prob, k=3, labels=labels))
    except Exception:
        top3 = float("nan")
    # per-class CSV
    with open(out_dir / "per_class.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["class", "precision", "recall", "f1", "support"])
        for i, name in enumerate(class_names):
            w.writerow([name, round(float(pr[i]), 4), round(float(rc[i]), 4),
                        round(float(f1[i]), 4), int(sup[i])])
        w.writerow(["MACRO", "", "", round(macro_f1, 4), int(sup.sum())])
    # confusion matrix (normalized theo hàng)
    cm = confusion_matrix(y, p, labels=labels)
    cmn = cm.astype(float) / np.clip(cm.sum(1, keepdims=True), 1, None)
    fig, ax = plt.subplots(figsize=(11, 10))
    im = ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(ncls)); ax.set_xticklabels(class_names, rotation=90, fontsize=7)
    ax.set_yticks(range(ncls)); ax.set_yticklabels(class_names, fontsize=7)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    ax.set_title(f"Confusion Matrix (row-normalized) — macro-F1={macro_f1:.3f}, acc={acc:.3f}, top3={top3:.3f}")
    fig.colorbar(im, fraction=0.046, pad=0.04); fig.tight_layout()
    fig.savefig(out_dir / "confusion_family.png", dpi=150); plt.close(fig)
    metrics = {"acc": acc, "macro_f1": macro_f1, "weighted_f1": weighted_f1, "top3_acc": top3,
               "n_classes": ncls, "confusion": cm.tolist()}
    (out_dir / "family_metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    return metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, required=True)
    args = ap.parse_args()
    cfg = load_config(args.config)
    run = get(cfg, "run_name", "family_run"); seed = get(cfg, "seed", 42); set_seed(seed)
    run_dir = Path(get(cfg, "paths.out_dir", "experiments")) / f"{run}_{int(time.time())}"
    run_dir.mkdir(parents=True, exist_ok=True)
    logger = get_logger(run, log_file=str(run_dir / "train.log"))
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info("Device: %s | run_dir: %s", device, run_dir)

    # tên lớp từ family_map.json
    fmap = json.loads((Path(get(cfg, "data.split_dir", "data/interim")) / "family_map.json").read_text(encoding="utf-8"))
    class_names = fmap["classes"]
    ncls = len(class_names)

    tr_ds, tr, va, te = make_loaders(cfg, logger)
    model = build_model(get(cfg, "model.name", "densenet121"), ncls,
                        get(cfg, "model.pretrained", True), False,
                        get(cfg, "model.in_chans", 3)).to(device)
    weight = class_weights(tr_ds, ncls, device) if get(cfg, "train.class_weights", "auto") == "auto" else None
    criterion = nn.CrossEntropyLoss(weight=weight)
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
        m = evaluate(model, va, device, ncls)
        logger.info("Epoch %02d/%d loss=%.4f | val acc=%.4f macroF1=%.4f | %.0fs",
                    ep, epochs, rl / len(tr.dataset), m["acc"], m["macro_f1"], et)
        hist.append({"epoch": ep, "loss": rl / len(tr.dataset), "val_acc": m["acc"],
                     "val_macro_f1": m["macro_f1"], "epoch_time_s": et})
        if m["macro_f1"] > best:
            best, best_ep, bad = m["macro_f1"], ep, 0
            torch.save({"epoch": ep, "model_state": model.state_dict(), "config": cfg,
                        "class_names": class_names, "val_macro_f1": best}, run_dir / "best.pt")
        else:
            bad += 1
            if bad >= patience:
                logger.info("Early stop ep %d (best %d, macroF1=%.4f)", ep, best_ep, best); break

    logger.info("XONG. Best val macro-F1=%.4f (ep %d)", best, best_ep)
    fig_dir = run_dir / "figures"; fig_dir.mkdir(exist_ok=True)
    ck = torch.load(run_dir / "best.pt", map_location=device, weights_only=False)
    model.load_state_dict(ck["model_state"])
    y, p, prob = predict(model, te, device, ncls)
    rep = full_report(y, p, prob, class_names, fig_dir)
    logger.info("TEST macro-F1=%.4f | weighted-F1=%.4f | acc=%.4f | top3=%.4f",
                rep["macro_f1"], rep["weighted_f1"], rep["acc"], rep["top3_acc"])
    cost = {"run_name": run, "model": get(cfg, "model.name"), "task": "family", "n_classes": ncls,
            "n_epochs": len(hist), "best_epoch": best_ep,
            "total_time_s": sum(h["epoch_time_s"] for h in hist),
            "avg_epoch_time_s": sum(h["epoch_time_s"] for h in hist) / max(1, len(hist)),
            "peak_gpu_mem_mb": (torch.cuda.max_memory_allocated() / 1024**2) if device == "cuda" else None,
            "test_macro_f1": rep["macro_f1"], "test_acc": rep["acc"], "test_top3": rep["top3_acc"]}
    (run_dir / "cost.json").write_text(json.dumps(cost, indent=2, ensure_ascii=False))
    logger.info("Đã lưu: best.pt, family_metrics.json, per_class.csv, confusion_family.png")


if __name__ == "__main__":
    main()
