"""
plot_epoch_comparison.py — So sánh đường cong theo EPOCH giữa các model (S6.2x)
================================================================================
Với mỗi model, chọn run có test F1 cao nhất trong các seed (= "best train" của
model đó), đọc `history.json` (train.py lưu mỗi epoch: loss, val_acc, val_f1,
val_auc, epoch_time_s), rồi overlay lên CÙNG 1 hình để so sánh tốc độ hội tụ /
dấu hiệu overfit giữa các model.

Yêu cầu: train bằng bản train.py đã lưu history.json (mỗi epoch). Run cũ chưa
có history.json sẽ bị bỏ qua kèm cảnh báo — cần train lại để có dữ liệu.

Usage:
    python scripts/plot_epoch_comparison.py --variant clean
    python scripts/plot_epoch_comparison.py --variant clean --models vgg16 resnet50 densenet121 convnext_tiny
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8")

MAIN_MODELS = ["vgg16", "resnet50", "densenet121"]   # mặc định 3 model chính (giống plot_detect_comparison.py)
MODEL_LABEL = {"vgg16": "VGG16", "resnet50": "ResNet50",
               "densenet121": "DenseNet121", "convnext_tiny": "ConvNeXt-Tiny"}
COLORS = {"vgg16": "#e8710a", "resnet50": "#4a9eea", "densenet121": "#3ec6a0",
          "convnext_tiny": "#9aa0a6"}
SEED_RE = re.compile(r"_s(\d+)")


def _read_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def find_runs(exp_dir: Path, variant: str) -> list[dict]:
    """Liệt kê run detect_* (đúng variant) có đủ test_metrics.json + history.json."""
    runs = []
    for run in sorted(exp_dir.iterdir()):
        if not run.is_dir() or not run.name.startswith("detect_"):
            continue
        is_clean = "_clean" in run.name
        if variant == "clean" and not is_clean:
            continue
        if variant == "original" and is_clean:
            continue
        cost = _read_json(run / "cost.json")
        cfg = _read_json(run / "config.json")
        met = _read_json(run / "figures" / "test_metrics.json")
        hist_path = run / "history.json"
        if not cost or not met:
            continue
        if not hist_path.exists():
            print(f"[BỎ QUA] {run.name}: chưa có history.json (train trước khi cập nhật train.py).")
            continue
        m = SEED_RE.search(cost.get("run_name", run.name))
        seed = cfg.get("seed") if cfg.get("seed") is not None else (int(m.group(1)) if m else None)
        runs.append({
            "run": run.name, "model": cost.get("model", "?"),
            "seed": seed, "f1": met.get("f1"), "history_path": hist_path,
        })
    return runs


def pick_best_per_model(runs: list[dict]) -> dict:
    """Với mỗi model, chọn run có test F1 cao nhất (= 'best train' của model đó)."""
    best = {}
    for r in runs:
        cur = best.get(r["model"])
        if cur is None or (r["f1"] or -1) > (cur["f1"] or -1):
            best[r["model"]] = r
    return best


def plot_epoch_comparison(best: dict, models: list[str], out_path: Path) -> None:
    panels = [("loss", "Train Loss"), ("val_f1", "Validation F1"), ("val_auc", "Validation ROC-AUC")]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, (key, title) in zip(axes, panels):
        for model in models:
            r = best.get(model)
            if r is None:
                continue
            hist = json.loads(r["history_path"].read_text(encoding="utf-8"))
            epochs = [h["epoch"] for h in hist]
            ys = [h[key] for h in hist]
            ax.plot(epochs, ys, color=COLORS.get(model, "#888"),
                    label=f"{MODEL_LABEL.get(model, model)} (s{r['seed']}, F1={r['f1']:.4f})",
                    linewidth=2, marker="o", markersize=3)
        ax.set_xlabel("Epoch")
        ax.set_title(title)
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8, loc="best")
    fig.suptitle("Epoch-by-Epoch Comparison — Best Run (highest test F1) per Model", fontsize=13)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def save_best_table(best: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "run", "seed", "test_f1", "n_epochs"])
        for model, r in best.items():
            hist = json.loads(r["history_path"].read_text(encoding="utf-8"))
            w.writerow([model, r["run"], r["seed"], f"{r['f1']:.4f}", len(hist)])


def main():
    ap = argparse.ArgumentParser(description="So sánh đường cong theo epoch giữa các model (best run/model).")
    ap.add_argument("--exp-dir", type=Path, default=Path("experiments"))
    ap.add_argument("--variant", choices=["clean", "original"], default="clean")
    ap.add_argument("--models", nargs="+", default=MAIN_MODELS)
    ap.add_argument("--out-fig", type=Path, default=Path("reports/figures"))
    ap.add_argument("--out-metrics", type=Path, default=Path("results/metrics"))
    args = ap.parse_args()

    runs = find_runs(args.exp_dir, args.variant)
    if not runs:
        raise SystemExit("Không thấy run nào có đủ history.json + test_metrics.json. "
                         "Cần train lại (bản train.py mới lưu history.json mỗi epoch).")

    best = pick_best_per_model(runs)
    plot_models = [m for m in args.models if m in best]
    if not plot_models:
        raise SystemExit(f"Không có run nào cho các model yêu cầu: {args.models}")

    tag = "" if args.variant == "original" else "_clean"
    out_fig = args.out_fig / f"detect_epoch_comparison{tag}.png"
    plot_epoch_comparison(best, plot_models, out_fig)
    save_best_table(best, args.out_metrics / f"detect_epoch_comparison_best_per_model{tag}.csv")

    print("Model -> run tốt nhất (test F1 cao nhất trong các seed):")
    for model in plot_models:
        r = best[model]
        print(f"  {model:<14} {r['run']:<45} seed={r['seed']} F1={r['f1']:.4f}")
    print(f"\n-> Đã lưu: {out_fig}")
    print(f"-> Đã lưu: {args.out_metrics}/detect_epoch_comparison_best_per_model{tag}.csv")


if __name__ == "__main__":
    main()
