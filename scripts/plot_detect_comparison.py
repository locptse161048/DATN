"""
plot_detect_comparison.py — So sanh 3 model chinh tren nhan da lam sach (split_clean)
====================================================================================
Doc cac run experiments/detect_*_clean_s*/ (cost.json + figures/test_metrics.json),
gom theo MODEL (mean +/- std qua 3 seed), xuat:

  1. Bang performance day du (results/metrics/detect_clean_per_run.csv,
     detect_clean_by_model.csv): acc/P/R/F1/AUC + thoi gian/epoch, thoi gian/run,
     so epoch, peak mem, params, GMACs.
  2. Bieu do so sanh CHI SO DANH GIA giua cac model (co thanh sai so + diem tung seed).
  3. Bieu do so sanh PERFORMANCE (thoi gian, bo nho, params, FLOPs).
  4. Bieu do so sanh TUNG LAN RUN (moi seed 1 diem) cho F1 va ROC-AUC.

Chi ve 3 MODEL CHINH: VGG16, ResNet50, DenseNet121 (bo ConvNeXt-Tiny khoi bieu do,
nhung van dua vao bang CSV neu co).

Usage:
    python scripts/plot_detect_comparison.py
    python scripts/plot_detect_comparison.py --variant clean   # (mac dinh)
    python scripts/plot_detect_comparison.py --variant original
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from statistics import mean, pstdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MAIN_MODELS = ["vgg16", "resnet50", "densenet121"]   # chi ve 3 model nay
MODEL_LABEL = {"vgg16": "VGG16", "resnet50": "ResNet50",
               "densenet121": "DenseNet121", "convnext_tiny": "ConvNeXt-Tiny"}
COLORS = {"vgg16": "#e8710a", "resnet50": "#4a9eea", "densenet121": "#3ec6a0",
          "convnext_tiny": "#9aa0a6"}
SEED_RE = re.compile(r"_s(\d+)")
METRICS = [("acc", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"),
           ("f1", "F1"), ("roc_auc", "ROC-AUC")]


def _read_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def collect(exp_dir: Path, variant: str) -> list[dict]:
    rows = []
    for run in sorted(exp_dir.iterdir()):
        if not run.is_dir() or not run.name.startswith("detect_"):
            continue
        is_clean = "_clean" in run.name
        if variant == "clean" and not is_clean:
            continue
        if variant == "original" and is_clean:
            continue
        cost = _read_json(run / "cost.json")
        met = _read_json(run / "figures" / "test_metrics.json")
        if not met:                       # fallback: val metrics
            met = _read_json(run / "best_metrics.json")
        if not cost or not met:
            continue
        m = SEED_RE.search(cost.get("run_name", run.name))
        rows.append({
            "run": run.name, "model": cost.get("model", "?"),
            "seed": int(m.group(1)) if m else None,
            "acc": met.get("acc"), "precision": met.get("precision"),
            "recall": met.get("recall"), "f1": met.get("f1"),
            "roc_auc": met.get("roc_auc"),
            "avg_epoch_s": cost.get("avg_epoch_time_s"),
            "total_time_min": (cost.get("total_time_s") or 0) / 60.0,
            "n_epochs": cost.get("n_epochs"),
            "peak_mem_mb": cost.get("peak_gpu_mem_mb"),
            "params_m": cost.get("params_m"), "gmacs": cost.get("gmacs"),
        })
    return rows


def by_model(rows: list[dict]) -> dict:
    g = {}
    for r in rows:
        g.setdefault(r["model"], []).append(r)
    return g


def ms(vals):
    v = [x for x in vals if x is not None]
    if not v:
        return (None, None)
    return (mean(v), pstdev(v) if len(v) > 1 else 0.0)


# ---------------------------------------------------------------- bang CSV
def save_tables(rows, groups, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    per_cols = ["run", "model", "seed", "acc", "precision", "recall", "f1", "roc_auc",
                "avg_epoch_s", "total_time_min", "n_epochs", "peak_mem_mb", "params_m", "gmacs"]
    with open(out_dir / "detect_clean_per_run.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=per_cols, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)

    agg_cols = ["model", "n_runs", "acc", "precision", "recall", "f1", "roc_auc",
                "avg_epoch_s", "total_time_min", "n_epochs", "peak_mem_mb", "params_m", "gmacs"]
    with open(out_dir / "detect_clean_by_model.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(agg_cols)
        for model, rs in groups.items():
            row = [model, len(rs)]
            for k in ["acc", "precision", "recall", "f1", "roc_auc", "avg_epoch_s",
                      "total_time_min", "n_epochs", "peak_mem_mb", "params_m", "gmacs"]:
                m, s = ms([r[k] for r in rs])
                row.append("" if m is None else ("%.4f±%.4f" % (m, s)))
            w.writerow(row)


# ---------------------------------------------------------------- bieu do 1: chi so danh gia
def plot_metrics(groups, models, out_path: Path):
    import numpy as np
    x = np.arange(len(METRICS))
    w = 0.8 / len(models)
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, model in enumerate(models):
        rs = groups.get(model, [])
        means, stds = [], []
        for key, _ in METRICS:
            m, s = ms([r[key] for r in rs]); means.append((m or 0) * 100); stds.append((s or 0) * 100)
        xpos = x + (i - (len(models) - 1) / 2) * w
        ax.bar(xpos, means, w, yerr=stds, capsize=4, label=MODEL_LABEL.get(model, model),
               color=COLORS.get(model, "#888"))
        # diem tung seed
        for j, (key, _) in enumerate(METRICS):
            pts = [(r[key] or 0) * 100 for r in rs]
            ax.scatter([xpos[j]] * len(pts), pts, color="black", s=10, zorder=3)
    ax.set_xticks(x); ax.set_xticklabels([lab for _, lab in METRICS])
    ax.set_ylabel("% (mean ± std, 3 seed)")
    ax.set_ylim(90, 100)
    ax.set_title("So sánh chỉ số đánh giá — 3 model chính (nhãn đã làm sạch)")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150); plt.close(fig)


# ---------------------------------------------------------------- bieu do 2: performance
def plot_performance(groups, models, out_path: Path):
    import numpy as np
    panels = [("avg_epoch_s", "Thời gian/epoch (s)"), ("total_time_min", "Thời gian/run (phút)"),
              ("n_epochs", "Số epoch tới early-stop"), ("peak_mem_mb", "Peak GPU mem (MB)"),
              ("params_m", "Params (M)"), ("gmacs", "GMACs")]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    x = np.arange(len(models))
    for ax, (key, title) in zip(axes.ravel(), panels):
        means, stds = [], []
        for model in models:
            m, s = ms([r[key] for r in groups.get(model, [])]); means.append(m or 0); stds.append(s or 0)
        bars = ax.bar(x, means, 0.6, yerr=stds, capsize=4,
                      color=[COLORS.get(m, "#888") for m in models])
        ax.set_xticks(x); ax.set_xticklabels([MODEL_LABEL.get(m, m) for m in models], fontsize=9)
        ax.set_title(title); ax.grid(axis="y", alpha=0.3)
        for xi, mn in zip(x, means):
            ax.text(xi, mn, ("%.1f" % mn) if mn >= 10 else ("%.2f" % mn),
                    ha="center", va="bottom", fontsize=8)
    fig.suptitle("So sánh performance — 3 model chính (nhãn đã làm sạch)", fontsize=13)
    fig.tight_layout(); out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150); plt.close(fig)


# ---------------------------------------------------------------- bieu do 3: tung lan run
def plot_per_run(groups, models, out_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, (key, title) in zip(axes, [("f1", "F1"), ("roc_auc", "ROC-AUC")]):
        for i, model in enumerate(models):
            rs = sorted(groups.get(model, []), key=lambda r: (r["seed"] or 0))
            xs = [i] * len(rs); ys = [(r[key] or 0) * 100 for r in rs]
            ax.scatter(xs, ys, color=COLORS.get(model, "#888"), s=60, zorder=3)
            for r, y in zip(rs, ys):
                ax.annotate("s%s" % r["seed"], (i, y), textcoords="offset points",
                            xytext=(6, 0), fontsize=8, va="center")
            m, _ = ms(ys)
            if m is not None:
                ax.hlines(m, i - 0.2, i + 0.2, color=COLORS.get(model, "#888"), linewidth=2)
        ax.set_xticks(range(len(models)))
        ax.set_xticklabels([MODEL_LABEL.get(m, m) for m in models], fontsize=9)
        ax.set_ylabel("%"); ax.set_title("%s theo từng lần run (mỗi seed 1 điểm)" % title)
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150); plt.close(fig)


# ---------------------------------------------------------------- bieu do 4: accuracy vs cost (pareto)
def plot_pareto(groups, models, out_path: Path) -> None:
    """F1 (test, mean qua seed) vs thời gian/epoch (chi phí train) — điểm gần góc trên-trái là tốt nhất."""
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    for model in models:
        rs = groups.get(model, [])
        t_m, t_s = ms([r["avg_epoch_s"] for r in rs])
        f1_m, f1_s = ms([r["f1"] for r in rs])
        if t_m is None or f1_m is None:
            continue
        ax.errorbar(t_m, f1_m * 100, xerr=t_s, yerr=(f1_s or 0) * 100,
                    fmt="o", markersize=10, capsize=4, color=COLORS.get(model, "#888"),
                    label=MODEL_LABEL.get(model, model))
        ax.annotate(MODEL_LABEL.get(model, model), (t_m, f1_m * 100),
                    textcoords="offset points", xytext=(8, 6), fontsize=9)
    ax.set_xlabel("Thời gian trung bình/epoch (s) — chi phí train")
    ax.set_ylabel("F1 test (%) — mean ± std qua 3 seed")
    ax.set_title("Accuracy vs Cost — 3 model chính (nhãn đã làm sạch)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description="So sanh 3 model chinh tren nhan sach.")
    ap.add_argument("--exp-dir", type=Path, default=Path("experiments"))
    ap.add_argument("--variant", choices=["clean", "original"], default="clean")
    ap.add_argument("--out-metrics", type=Path, default=Path("results/metrics"))
    ap.add_argument("--out-fig", type=Path, default=Path("reports/figures"))
    ap.add_argument("--models", nargs="+", default=MAIN_MODELS,
                    help="Model ve bieu do (mac dinh 3 model chinh).")
    args = ap.parse_args()

    rows = collect(args.exp_dir, args.variant)
    if not rows:
        raise SystemExit("Khong thay run detect_*%s nao co cost.json + metrics." %
                         ("_clean" if args.variant == "clean" else ""))
    groups = by_model(rows)
    print("Tim thay %d run | model: %s" % (len(rows), ", ".join("%s(%d)" % (m, len(g))
                                                                 for m, g in groups.items())))

    save_tables(rows, groups, args.out_metrics)

    plot_models = [m for m in args.models if m in groups]
    if not plot_models:
        print("Chua co run cho 3 model chinh -> bo qua bieu do (bang CSV van co).")
    else:
        tag = "" if args.variant == "original" else "_clean"
        plot_metrics(groups, plot_models, args.out_fig / ("detect_metrics%s.png" % tag))
        plot_performance(groups, plot_models, args.out_fig / ("detect_performance%s.png" % tag))
        plot_per_run(groups, plot_models, args.out_fig / ("detect_per_run%s.png" % tag))
        plot_pareto(groups, plot_models, args.out_fig / ("detect_pareto%s.png" % tag))
        print("Da ve 4 bieu do (3 model chinh) -> %s/detect_{metrics,performance,per_run,pareto}%s.png"
              % (args.out_fig, tag))

    print("Da luu bang -> %s/detect_clean_{per_run,by_model}.csv" % args.out_metrics)


if __name__ == "__main__":
    main()
