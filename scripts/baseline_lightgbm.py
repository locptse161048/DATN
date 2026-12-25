"""
baseline_lightgbm.py — BASELINE 2 (bước 2/2): LightGBM trên đặc trưng EMBER-style.

Đây là đối thủ "chuẩn công nghiệp" của phương pháp ảnh: đặc trưng tĩnh do chuyên gia
thiết kế + gradient boosting (đúng công thức baseline của EMBER).

Quy trình ĐÚNG (chống rò rỉ):
  - Train  trên `ember_train.npz`
  - CHỌN NGƯỠNG trên `ember_val.npz`   (tối ưu F1) — KHÔNG dò ngưỡng trên test
  - Báo cáo trên `ember_test.npz` với ngưỡng đã cố định

Xuất: Accuracy/Precision/Recall/F1 + ROC-AUC + thời gian train/suy luận + top feature.

CHẠY (host hoặc Kali, chỉ cần .npz — KHÔNG cần PE thô):
    pip install lightgbm
    python3 scripts/baseline_lightgbm.py
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

try:
    import lightgbm as lgb
except ImportError:
    raise SystemExit("Thiếu lightgbm:  pip install lightgbm")

from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)

ROOT = Path(__file__).resolve().parents[1]

FEATURE_GROUPS = [                       # để diễn giải feature importance
    ("byte_histogram", 256), ("byte_entropy_hist", 256), ("strings", 20),
    ("general", 10), ("header", 62), ("sections", 255),
    ("imports", 256), ("exports", 128), ("datadirs", 30),
]


def load(split: str, d: Path):
    z = np.load(d / f"ember_{split}.npz", allow_pickle=True)
    return z["X"], z["y"]


def group_of(idx: int) -> str:
    off = 0
    for name, n in FEATURE_GROUPS:
        if idx < off + n:
            return name
        off += n
    return "?"


def best_threshold(y: np.ndarray, p: np.ndarray) -> tuple[float, float]:
    """Quét ngưỡng trên VAL, chọn theo F1 cao nhất."""
    best_t, best_f1 = 0.5, -1.0
    for t in np.arange(0.05, 0.96, 0.01):
        f1 = f1_score(y, (p >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_t, best_f1 = float(t), float(f1)
    return best_t, best_f1


def main() -> None:
    ap = argparse.ArgumentParser(description="LightGBM trên đặc trưng EMBER-style.")
    ap.add_argument("--feat-dir", type=Path, default=ROOT / "data/interim/ember")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/baseline")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--rounds", type=int, default=1000)
    args = ap.parse_args()

    Xtr, ytr = load("train", args.feat_dir)
    Xva, yva = load("val", args.feat_dir)
    Xte, yte = load("test", args.feat_dir)
    print(f"train {Xtr.shape} | val {Xva.shape} | test {Xte.shape}")

    params = dict(objective="binary", metric="auc", learning_rate=0.05,
                  num_leaves=64, feature_fraction=0.8, bagging_fraction=0.8,
                  bagging_freq=5, min_data_in_leaf=20, verbose=-1,
                  seed=args.seed, num_threads=-1)

    t0 = time.time()
    model = lgb.train(
        params, lgb.Dataset(Xtr, ytr), num_boost_round=args.rounds,
        valid_sets=[lgb.Dataset(Xva, yva)],
        callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(100)],
    )
    train_s = time.time() - t0
    print(f"Train xong: {train_s:.1f}s | best_iter={model.best_iteration}")

    p_val = model.predict(Xva, num_iteration=model.best_iteration)
    thr, f1_val = best_threshold(yva, p_val)
    print(f"Ngưỡng chọn trên VAL: {thr:.2f} (F1_val={f1_val:.4f})")

    t0 = time.time()
    p_te = model.predict(Xte, num_iteration=model.best_iteration)
    infer_s = time.time() - t0
    pred = (p_te >= thr).astype(int)

    tp = int(((yte == 1) & (pred == 1)).sum()); fp = int(((yte == 0) & (pred == 1)).sum())
    fn = int(((yte == 1) & (pred == 0)).sum()); tn = int(((yte == 0) & (pred == 0)).sum())
    m = {
        "model": "LightGBM + EMBER-style features",
        "n_test": int(len(yte)), "n_features": int(Xte.shape[1]),
        "threshold": thr,
        "accuracy": float(accuracy_score(yte, pred)),
        "precision": float(precision_score(yte, pred, zero_division=0)),
        "recall": float(recall_score(yte, pred, zero_division=0)),
        "f1": float(f1_score(yte, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(yte, p_te)),
        "specificity": tn / (tn + fp) if tn + fp else 0.0,
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "train_seconds": round(train_s, 1),
        "infer_ms_per_file": round(infer_s * 1000 / len(yte), 3),
        "best_iteration": int(model.best_iteration),
        "seed": args.seed,
    }

    imp = model.feature_importance(importance_type="gain")
    by_group: dict[str, float] = {}
    for i, v in enumerate(imp):
        by_group[group_of(i)] = by_group.get(group_of(i), 0.0) + float(v)
    tot = sum(by_group.values()) or 1.0
    m["importance_by_group_pct"] = {k: round(v / tot * 100, 2)
                                    for k, v in sorted(by_group.items(),
                                                       key=lambda t: -t[1])}

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "lightgbm_test_metrics.json").write_text(
        json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(args.out_dir / "lightgbm_test_scores.npz",
                        y=yte, prob=p_te, pred=pred)
    model.save_model(str(args.out_dir / "lightgbm_model.txt"))

    print("\n=== KẾT QUẢ LightGBM (EMBER-style) ===")
    for k in ["accuracy", "precision", "recall", "f1", "roc_auc", "specificity"]:
        print(f"  {k:12s}: {m[k]:.4f}")
    print(f"  TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"  Train {m['train_seconds']}s | suy luận {m['infer_ms_per_file']} ms/file")
    print("\n  Đóng góp theo nhóm đặc trưng (% gain):")
    for k, v in m["importance_by_group_pct"].items():
        print(f"    {k:20s} {v:5.2f}%")
    print(f"\n→ {args.out_dir}/lightgbm_test_metrics.json")


if __name__ == "__main__":
    main()
