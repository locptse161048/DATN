"""
plot_family_comparison.py — So sanh model PHAN LOAI HO (S5.4), giong plot_detect_comparison.

Doc experiments/family_*_s*/ (figures/family_metrics.json + cost.json), gom theo MODEL
(mean +/- std qua 3 seed), xuat:
  1. Bang: results/metrics/family_per_run.csv, family_by_model.csv
     (macro-F1, weighted-F1, acc, top-3 + thoi gian/epoch, /run, so epoch, mem, params, GMACs).
  2. Bieu do so sanh CHI SO (macro-F1/weighted-F1/acc/top3) giua cac model (co thanh sai so + diem tung seed).
  3. Bieu do so sanh PERFORMANCE.
  4. Bieu do TUNG LAN RUN (macro-F1 moi seed).

Ve 3 model: DenseNet121, ResNet50, VGG16.
Usage: python scripts/plot_family_comparison.py
"""
from __future__ import annotations
import argparse, csv, json, re
from pathlib import Path
from statistics import mean, pstdev
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

MODELS = ["densenet121", "resnet50", "vgg16"]
LABEL = {"densenet121": "DenseNet121", "resnet50": "ResNet50", "vgg16": "VGG16"}
COLOR = {"densenet121": "#3ec6a0", "resnet50": "#4a9eea", "vgg16": "#e8710a"}
# params(M) / GMACs @224 (hang so theo kien truc — head 16 lop chenh khong dang ke)
PARAMS = {"densenet121": 6.96, "resnet50": 23.51, "vgg16": 134.27}
GMACS = {"densenet121": 2.90, "resnet50": 4.13, "vgg16": 15.47}
SEED_RE = re.compile(r"_s(\d+)")
METRICS = [("macro_f1", "Macro-F1"), ("weighted_f1", "Weighted-F1"),
           ("acc", "Accuracy"), ("top3_acc", "Top-3 Acc")]


def _j(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}


def collect(exp_dir: Path):
    rows = []
    for run in sorted(exp_dir.iterdir()):
        if not run.is_dir() or not run.name.startswith("family_"):
            continue
        met = _j(run / "figures" / "family_metrics.json")
        cost = _j(run / "cost.json")
        if not met or not cost:
            continue
        model = cost.get("model", "?")
        m = SEED_RE.search(run.name)
        rows.append({"run": run.name, "model": model, "seed": int(m.group(1)) if m else None,
                     "macro_f1": met.get("macro_f1"), "weighted_f1": met.get("weighted_f1"),
                     "acc": met.get("acc"), "top3_acc": met.get("top3_acc"),
                     "avg_epoch_s": cost.get("avg_epoch_time_s"),
                     "total_time_min": (cost.get("total_time_s") or 0) / 60.0,
                     "n_epochs": cost.get("n_epochs"), "peak_mem_mb": cost.get("peak_gpu_mem_mb"),
                     "params_m": PARAMS.get(model), "gmacs": GMACS.get(model)})
    return rows


def group(rows):
    g = {}
    for r in rows:
        g.setdefault(r["model"], []).append(r)
    return g


def ms(v):
    v = [x for x in v if x is not None]
    return (mean(v), pstdev(v) if len(v) > 1 else 0.0) if v else (None, None)


def tables(rows, groups, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    cols = ["run", "model", "seed", "macro_f1", "weighted_f1", "acc", "top3_acc",
            "avg_epoch_s", "total_time_min", "n_epochs", "peak_mem_mb", "params_m", "gmacs"]
    with open(out / "family_per_run.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    with open(out / "family_by_model.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["model", "n_runs"] + cols[3:])
        for m in groups:
            rs = groups[m]; row = [m, len(rs)]
            for k in cols[3:]:
                a, s = ms([r[k] for r in rs]); row.append("" if a is None else "%.4f±%.4f" % (a, s))
            w.writerow(row)


def plot_metrics(groups, models, out):
    x = np.arange(len(METRICS)); w = 0.8 / len(models)
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, mdl in enumerate(models):
        rs = groups.get(mdl, []); mn = []; sd = []
        for k, _ in METRICS:
            a, s = ms([r[k] for r in rs]); mn.append((a or 0) * 100); sd.append((s or 0) * 100)
        xp = x + (i - (len(models) - 1) / 2) * w
        ax.bar(xp, mn, w, yerr=sd, capsize=4, label=LABEL[mdl], color=COLOR[mdl])
        for j, (k, _) in enumerate(METRICS):
            ax.scatter([xp[j]] * len(rs), [(r[k] or 0) * 100 for r in rs], color="black", s=10, zorder=3)
    ax.set_xticks(x); ax.set_xticklabels([l for _, l in METRICS])
    ax.set_ylabel("% (mean ± std, 3 seed)")
    ax.set_title("Phân loại họ — so sánh chỉ số giữa model (16 lớp)")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); plt.close(fig)


def plot_perf(groups, models, out):
    panels = [("avg_epoch_s", "Thời gian/epoch (s)"), ("total_time_min", "Tổng thời gian train 1 run (phút)"),
              ("n_epochs", "Số epoch"), ("peak_mem_mb", "Peak GPU mem (MB)"),
              ("params_m", "Params (M)"), ("gmacs", "GMACs")]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8)); x = np.arange(len(models))
    for ax, (k, t) in zip(axes.ravel(), panels):
        mn = []; sd = []
        for mdl in models:
            a, s = ms([r[k] for r in groups.get(mdl, [])]); mn.append(a or 0); sd.append(s or 0)
        ax.bar(x, mn, 0.6, yerr=sd, capsize=4, color=[COLOR[m] for m in models])
        ax.set_xticks(x); ax.set_xticklabels([LABEL[m] for m in models], fontsize=9)
        ax.set_title(t); ax.grid(axis="y", alpha=0.3)
        for xi, v in zip(x, mn):
            ax.text(xi, v, ("%.1f" % v) if v >= 10 else ("%.2f" % v), ha="center", va="bottom", fontsize=8)
    fig.suptitle("Phân loại họ — so sánh performance giữa model", fontsize=13)
    fig.tight_layout(); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); plt.close(fig)


def plot_per_run(groups, models, out):
    fig, ax = plt.subplots(figsize=(8, 5))
    for i, mdl in enumerate(models):
        rs = sorted(groups.get(mdl, []), key=lambda r: (r["seed"] or 0))
        ys = [(r["macro_f1"] or 0) * 100 for r in rs]
        ax.scatter([i] * len(rs), ys, color=COLOR[mdl], s=60, zorder=3)
        for r, y in zip(rs, ys):
            ax.annotate("s%s" % r["seed"], (i, y), textcoords="offset points", xytext=(6, 0), fontsize=8)
        a, _ = ms(ys)
        if a is not None:
            ax.hlines(a, i - 0.2, i + 0.2, color=COLOR[mdl], linewidth=2)
    ax.set_xticks(range(len(models))); ax.set_xticklabels([LABEL[m] for m in models])
    ax.set_ylabel("Macro-F1 (%)"); ax.set_title("Macro-F1 theo từng lần run (mỗi seed 1 điểm)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=Path("experiments"))
    ap.add_argument("--out-metrics", type=Path, default=Path("results/metrics"))
    ap.add_argument("--out-fig", type=Path, default=Path("reports/figures"))
    args = ap.parse_args()
    rows = collect(args.exp_dir)
    if not rows:
        raise SystemExit("Khong thay run family_*_s* nao co family_metrics.json + cost.json")
    groups = group(rows)
    print("Tim thay %d run | model: %s" % (len(rows), ", ".join("%s(%d)" % (m, len(g)) for m, g in groups.items())))
    tables(rows, groups, args.out_metrics)
    models = [m for m in MODELS if m in groups]
    if models:
        plot_metrics(groups, models, args.out_fig / "family_metrics.png")
        plot_perf(groups, models, args.out_fig / "family_performance.png")
        plot_per_run(groups, models, args.out_fig / "family_per_run.png")
        print("Da ve: %s/family_{metrics,performance,per_run}.png" % args.out_fig)
    print("Da luu bang: %s/family_{per_run,by_model}.csv" % args.out_metrics)


if __name__ == "__main__":
    main()
