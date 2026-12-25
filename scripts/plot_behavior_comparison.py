"""
plot_behavior_comparison.py — So sanh model PHAN LOAI HANH VI multi-label (S5.5),
giong plot_family_comparison.py / plot_detect_comparison.py.

Doc experiments/behavior_*_s*/ (figures/behavior_metrics.json + figures/per_role.csv +
cost.json), gom theo MODEL (mean +/- std qua 3 seed), xuat:
  1. Bang: results/metrics/behavior_per_run.csv, behavior_by_model.csv, behavior_per_role.csv
  2. Bieu do so sanh CHI SO tong hop (macro-F1/micro-F1/subset-acc/mAP/macro-AUC) giua model.
  3. Bieu do so sanh PERFORMANCE (thoi gian/epoch, so epoch, mem, params, GMACs).
  4. Bieu do TUNG LAN RUN (macro-F1 moi seed).
  5. Bieu do F1 TUNG VAI TRO HANH VI giua 3 model (rieng cho bai toan nay).

Ve 3 model: DenseNet121, ResNet50, VGG16.
Usage: python scripts/plot_behavior_comparison.py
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
# params(M) / GMACs @224 (hang so theo kien truc — head 6 nhan chenh khong dang ke)
PARAMS = {"densenet121": 6.96, "resnet50": 23.51, "vgg16": 134.27}
GMACS = {"densenet121": 2.90, "resnet50": 4.13, "vgg16": 15.47}
ROLES = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]
SEED_RE = re.compile(r"_s(\d+)")
METRICS = [("macro_f1", "Macro-F1"), ("micro_f1", "Micro-F1"),
           ("subset_acc", "Subset Acc"), ("mAP", "mAP"), ("macro_auc", "Macro-AUC")]


def _j(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}


def _per_role(p):
    try:
        return {r["role"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}
    except Exception:
        return {}


def collect(exp_dir: Path):
    rows = []
    for run in sorted(exp_dir.iterdir()):
        if not run.is_dir() or not run.name.startswith("behavior_"):
            continue
        met = _j(run / "figures" / "behavior_metrics.json")
        cost = _j(run / "cost.json")
        role = _per_role(run / "figures" / "per_role.csv")
        if not met or not cost:
            continue
        model = cost.get("model", "?")
        m = SEED_RE.search(run.name)
        rows.append({"run": run.name, "model": model, "seed": int(m.group(1)) if m else None,
                     "macro_f1": met.get("macro_f1"), "micro_f1": met.get("micro_f1"),
                     "subset_acc": met.get("subset_acc"), "mAP": met.get("mAP"),
                     "macro_auc": met.get("macro_auc"),
                     "avg_epoch_s": cost.get("avg_epoch_time_s"),
                     "total_time_min": (cost.get("total_time_s") or 0) / 60.0,
                     "n_epochs": cost.get("n_epochs"), "peak_mem_mb": cost.get("peak_gpu_mem_mb"),
                     "params_m": PARAMS.get(model), "gmacs": GMACS.get(model),
                     "role_f1": {r: float(role[r]["f1"]) for r in ROLES if r in role}})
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
    cols = ["run", "model", "seed", "macro_f1", "micro_f1", "subset_acc", "mAP", "macro_auc",
            "avg_epoch_s", "total_time_min", "n_epochs", "peak_mem_mb", "params_m", "gmacs"]
    with open(out / "behavior_per_run.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    with open(out / "behavior_by_model.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["model", "n_runs"] + cols[3:])
        for m in groups:
            rs = groups[m]; row = [m, len(rs)]
            for k in cols[3:]:
                a, s = ms([r[k] for r in rs]); row.append("" if a is None else "%.4f±%.4f" % (a, s))
            w.writerow(row)
    with open(out / "behavior_per_role.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["model", "role", "f1_mean", "f1_std", "n_runs"])
        for m in groups:
            rs = groups[m]
            for role in ROLES:
                a, s = ms([r["role_f1"].get(role) for r in rs])
                w.writerow([m, role, "" if a is None else round(a, 4),
                           "" if s is None else round(s, 4), len(rs)])


def plot_metrics(groups, models, out):
    x = np.arange(len(METRICS)); w = 0.8 / len(models)
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, mdl in enumerate(models):
        rs = groups.get(mdl, []); mn = []
        for k, _ in METRICS:
            a, _ = ms([r[k] for r in rs]); mn.append((a or 0) * 100)
        xp = x + (i - (len(models) - 1) / 2) * w
        ax.bar(xp, mn, w, label=LABEL[mdl], color=COLOR[mdl])
        for xi, v in zip(xp, mn):
            ax.text(xi, v, "%.1f" % v, ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels([l for _, l in METRICS])
    ax.set_ylabel("% (mean of 3 seeds)")
    ax.set_title("Behavior Multi-Label Classification — Model Comparison (6 roles)")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); plt.close(fig)


def plot_perf(groups, models, out):
    panels = [("avg_epoch_s", "Time / epoch (s)"), ("total_time_min", "Total training time per run (min)"),
              ("n_epochs", "Number of epochs"), ("peak_mem_mb", "Peak GPU memory (MB)"),
              ("params_m", "Params (M)"), ("gmacs", "GMACs")]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8)); x = np.arange(len(models))
    for ax, (k, t) in zip(axes.ravel(), panels):
        mn = []
        for mdl in models:
            a, _ = ms([r[k] for r in groups.get(mdl, [])]); mn.append(a or 0)
        ax.bar(x, mn, 0.6, color=[COLOR[m] for m in models])
        ax.set_xticks(x); ax.set_xticklabels([LABEL[m] for m in models], fontsize=9)
        ax.set_title(t); ax.grid(axis="y", alpha=0.3)
        for xi, v in zip(x, mn):
            ax.text(xi, v, ("%.1f" % v) if v >= 10 else ("%.2f" % v), ha="center", va="bottom", fontsize=8)
    fig.suptitle("Behavior Classification — Performance Comparison", fontsize=13)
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
    ax.set_ylabel("Macro-F1 (%)"); ax.set_title("Macro-F1 per Run (one point per seed)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); plt.close(fig)


def plot_per_role(groups, models, out):
    x = np.arange(len(ROLES)); w = 0.8 / len(models)
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, mdl in enumerate(models):
        rs = groups.get(mdl, []); mn = []
        for role in ROLES:
            a, _ = ms([r["role_f1"].get(role) for r in rs]); mn.append((a or 0) * 100)
        xp = x + (i - (len(models) - 1) / 2) * w
        ax.bar(xp, mn, w, label=LABEL[mdl], color=COLOR[mdl])
        for xi, v in zip(xp, mn):
            ax.text(xi, v, "%.1f" % v, ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels([role.capitalize() for role in ROLES], rotation=15)
    ax.set_ylabel("F1 (%, mean of 3 seeds)")
    ax.set_title("F1 per Behavior Role — Model Comparison")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=Path("experiments"))
    ap.add_argument("--out-metrics", type=Path, default=Path("results/metrics"))
    ap.add_argument("--out-fig", type=Path, default=Path("reports/figures"))
    args = ap.parse_args()
    rows = collect(args.exp_dir)
    if not rows:
        raise SystemExit("Khong thay run behavior_*_s* nao co behavior_metrics.json + cost.json")
    groups = group(rows)
    print("Tim thay %d run | model: %s" % (len(rows), ", ".join("%s(%d)" % (m, len(g)) for m, g in groups.items())))
    tables(rows, groups, args.out_metrics)
    models = [m for m in MODELS if m in groups]
    if models:
        plot_metrics(groups, models, args.out_fig / "behavior_metrics.png")
        plot_perf(groups, models, args.out_fig / "behavior_performance.png")
        plot_per_run(groups, models, args.out_fig / "behavior_per_run.png")
        plot_per_role(groups, models, args.out_fig / "behavior_per_role_by_model.png")
        print("Da ve: %s/behavior_{metrics,performance,per_run,per_role_by_model}.png" % args.out_fig)
    print("Da luu bang: %s/behavior_{per_run,by_model,per_role}.csv" % args.out_metrics)


if __name__ == "__main__":
    main()
