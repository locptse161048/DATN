"""
baseline_cross_source.py — KIỂM CHỨNG BIAS NGUỒN bằng đánh giá CHÉO NGUỒN.

Câu hỏi: model học "tính độc hại" hay học "file này đến từ kho nào"?

Cách kiểm: **giữ nguyên một nguồn ra khỏi tập train**, chỉ dùng nó để test.
Nếu F1 tụt mạnh so với split ngẫu nhiên (0,9928) -> model phụ thuộc đặc điểm riêng của
từng kho, khả năng tổng quát kém. Nếu giữ nguyên -> model học đặc trưng thật.

Dữ liệu: dùng LẠI đặc trưng EMBER-style đã trích (ember_{train,val,test}.npz), gộp cả 3
rồi CHIA LẠI theo nguồn -> KHÔNG cần trích đặc trưng lần nữa.

Phân bố nguồn trong bộ detect (14.419 mẫu):
    figshare            968 ben / 5.962 mal   (trộn)
    RAT                 236 ben / 1.384 mal   (trộn)
    MalwareBazaar         0 ben / 1.031 mal   (thuần malware)
    win10_*/program_*   ~4.800 ben / 0 mal    (thuần benign)

Vì test cần CẢ HAI lớp, mỗi kịch bản ghép một nguồn malware giữ ra với một nguồn benign
giữ ra.

Usage:
    python3 scripts/baseline_cross_source.py
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

try:
    import lightgbm as lgb
except ImportError:
    raise SystemExit("Thiếu lightgbm:  pip install lightgbm")

from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]

WIN_BENIGN = ["win10_system32", "win10_syswow64", "win10_winsxs"]
APP_BENIGN = ["program_files_host", "program_files"]
TOOL_BENIGN = ["sysinternals", "opensource_apps", "portable_apps", "winrar.exe"]

# tên kịch bản -> (nguồn benign giữ ra để test, nguồn malware giữ ra để test)
SCENARIOS: dict[str, tuple[list[str], list[str]]] = {
    "holdout_bazaar":   (TOOL_BENIGN,           ["MalwareBazaar"]),
    "holdout_figshare": (APP_BENIGN,            ["figshare"]),
    "holdout_RAT":      (APP_BENIGN,            ["RAT"]),
    "holdout_windows":  (WIN_BENIGN,            ["MalwareBazaar"]),
}


def load_all(feat_dir: Path):
    Xs, ys, shas = [], [], []
    for s in ("train", "val", "test"):
        z = np.load(feat_dir / f"ember_{s}.npz", allow_pickle=True)
        Xs.append(z["X"]); ys.append(z["y"]); shas.append(z["sha256"])
    return np.vstack(Xs), np.concatenate(ys), np.concatenate(shas)


def train_eval(Xtr, ytr, Xte, yte, seed: int, rounds: int) -> dict:
    n = len(ytr)
    idx = np.random.RandomState(seed).permutation(n)
    cut = int(n * 0.85)
    tr, va = idx[:cut], idx[cut:]
    params = dict(objective="binary", metric="auc", learning_rate=0.05,
                  num_leaves=64, feature_fraction=0.8, bagging_fraction=0.8,
                  bagging_freq=5, min_data_in_leaf=20, verbose=-1,
                  seed=seed, num_threads=-1)
    model = lgb.train(params, lgb.Dataset(Xtr[tr], ytr[tr]), num_boost_round=rounds,
                      valid_sets=[lgb.Dataset(Xtr[va], ytr[va])],
                      callbacks=[lgb.early_stopping(50, verbose=False)])
    # ngưỡng chọn trên phần val TÁCH TỪ TRAIN (không đụng test)
    pv = model.predict(Xtr[va], num_iteration=model.best_iteration)
    best_t, best_f1 = 0.5, -1.0
    for t in np.arange(0.05, 0.96, 0.01):
        f = f1_score(ytr[va], (pv >= t).astype(int), zero_division=0)
        if f > best_f1:
            best_t, best_f1 = float(t), f
    p = model.predict(Xte, num_iteration=model.best_iteration)
    pred = (p >= best_t).astype(int)
    out = {
        "n_train": int(len(ytr)), "n_test": int(len(yte)),
        "test_benign": int((yte == 0).sum()), "test_malware": int((yte == 1).sum()),
        "threshold": round(best_t, 2),
        "precision": float(precision_score(yte, pred, zero_division=0)),
        "recall": float(recall_score(yte, pred, zero_division=0)),
        "f1": float(f1_score(yte, pred, zero_division=0)),
        "FN": int(((yte == 1) & (pred == 0)).sum()),
        "FP": int(((yte == 0) & (pred == 1)).sum()),
    }
    out["roc_auc"] = float(roc_auc_score(yte, p)) if len(set(yte.tolist())) > 1 else float("nan")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Đánh giá chéo nguồn (bias nguồn).")
    ap.add_argument("--feat-dir", type=Path, default=ROOT / "data/interim/ember")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/baseline")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--rounds", type=int, default=1000)
    args = ap.parse_args()

    X, y, shas = load_all(args.feat_dir)
    src_map = {r["sha256"].lower(): r["source"]
               for r in csv.DictReader(open(args.labels, encoding="utf-8"))}
    src = np.array([src_map.get(s.lower(), "?") for s in shas])
    print(f"Gộp toàn bộ: {X.shape[0]} mẫu, {X.shape[1]} chiều\n")

    # Mốc tham chiếu: split NGẪU NHIÊN (trộn mọi nguồn)
    rs = np.random.RandomState(args.seed).permutation(len(y))
    cut = int(len(y) * 0.85)
    base = train_eval(X[rs[:cut]], y[rs[:cut]], X[rs[cut:]], y[rs[cut:]],
                      args.seed, args.rounds)
    base["scenario"] = "random_split (mốc)"
    print(f"  {'random_split (mốc)':22s} F1={base['f1']:.4f} AUC={base['roc_auc']:.4f} "
          f"| test {base['test_benign']}ben/{base['test_malware']}mal")

    res = [base]
    for name, (ben_src, mal_src) in SCENARIOS.items():
        te = np.isin(src, ben_src + mal_src)
        # chỉ giữ mẫu ĐÚNG lớp mong đợi cho từng nguồn (nguồn trộn -> lấy cả 2)
        keep_te = te & (((y == 0) & np.isin(src, ben_src)) | ((y == 1) & np.isin(src, mal_src)))
        tr = ~keep_te
        if keep_te.sum() < 50 or len(set(y[keep_te].tolist())) < 2:
            print(f"  {name:22s} BỎ QUA (test thiếu lớp)"); continue
        r = train_eval(X[tr], y[tr], X[keep_te], y[keep_te], args.seed, args.rounds)
        r["scenario"] = name
        r["heldout_benign"] = ben_src
        r["heldout_malware"] = mal_src
        r["delta_f1"] = round(r["f1"] - base["f1"], 4)
        res.append(r)
        print(f"  {name:22s} F1={r['f1']:.4f} AUC={r['roc_auc']:.4f} "
              f"({r['delta_f1']:+.4f}) | test {r['test_benign']}ben/{r['test_malware']}mal")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "cross_source.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== BẢNG CHÉO NGUỒN ===")
    print(f"{'Kịch bản':24s}{'F1':>9s}{'ΔF1':>9s}{'Recall':>9s}{'AUC':>9s}{'FN':>6s}{'FP':>6s}")
    for r in res:
        d = f"{r.get('delta_f1', 0):+.4f}" if "delta_f1" in r else "  (mốc)"
        print(f"{r['scenario']:24s}{r['f1']:9.4f}{d:>9s}{r['recall']:9.4f}"
              f"{r['roc_auc']:9.4f}{r['FN']:6d}{r['FP']:6d}")

    worst = min((r for r in res if "delta_f1" in r), key=lambda r: r["f1"], default=None)
    print("\n=== DIỄN GIẢI ===")
    if worst:
        print(f"  Kịch bản tệ nhất: {worst['scenario']} — F1 {worst['f1']:.4f} "
              f"({worst['delta_f1']:+.4f} so với mốc {base['f1']:.4f})")
        if worst["delta_f1"] < -0.05:
            print("  → TỤT MẠNH: model phụ thuộc đáng kể vào đặc điểm riêng của nguồn.")
            print("    Con số ngẫu-nhiên-split ~0,99 là LẠC QUAN so với thực tế triển khai.")
        elif worst["delta_f1"] < -0.02:
            print("  → Tụt vừa: có bias nguồn nhưng model vẫn giữ được phần lớn năng lực.")
        else:
            print("  → Gần như không tụt: model tổng quát tốt qua các nguồn, "
                  "KHÔNG có bằng chứng bias nguồn nghiêm trọng.")
    print(f"\n→ {args.out_dir}/cross_source.json")


if __name__ == "__main__":
    main()
