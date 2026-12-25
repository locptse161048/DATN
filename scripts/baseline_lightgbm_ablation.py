"""
baseline_lightgbm_ablation.py — ABLATION: LightGBM phụ thuộc bao nhiêu vào METADATA HEADER?

Bối cảnh: chạy đầy đủ 1.273 chiều, LightGBM đạt F1=0,9928 nhưng **63,8% gain** đến từ
`datadirs` (44,87%) + `header` (18,93%) — các trường phản ánh TRÌNH BIÊN DỊCH / THỜI ĐIỂM
BUILD (TimeDateStamp, LinkerVersion, ImageBase, CheckSum...), KHÔNG phải tính độc hại.

Nghi vấn: baseline có thể đang học "file này do compiler nào tạo" thay vì "file này có độc
không" — tức khai thác **bias nguồn/temporal** của dataset (benign = Windows/MSVC hiện đại,
malware figshare ~2012, Bazaar = .NET/packed).

Thí nghiệm: train lại với các tập con đặc trưng, xem F1/AUC tụt bao nhiêu.
  full            : tất cả 1.273 chiều (mốc)
  no_header       : bỏ 62 chiều header
  no_datadirs     : bỏ 30 chiều data directories
  no_meta         : bỏ CẢ HAI (92 chiều)  <-- phép thử chính
  content_only    : CHỈ giữ nội dung byte (byte_hist + byte_entropy + strings = 532 chiều)
  meta_only       : CHỈ giữ header + datadirs (92 chiều)  <-- nếu cái này vẫn cao => xác nhận

Đọc kết luận:
  * `no_meta` tụt mạnh  -> baseline sống nhờ metadata (lợi cho luận điểm phương pháp ảnh).
  * `meta_only` vẫn cao -> metadata một mình đã đủ phân biệt => dataset có shortcut rõ rệt.
  * `content_only` cao  -> nội dung byte cũng đủ mạnh (phương pháp ảnh dùng đúng nguồn tin này).

Usage:
    python3 scripts/baseline_lightgbm_ablation.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

try:
    import lightgbm as lgb
except ImportError:
    raise SystemExit("Thiếu lightgbm:  pip install lightgbm")

from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]

# (tên nhóm, số chiều) — PHẢI khớp thứ tự ghép trong baseline_ember_features.py
GROUPS = [("byte_histogram", 256), ("byte_entropy_hist", 256), ("strings", 20),
          ("general", 10), ("header", 62), ("sections", 255),
          ("imports", 256), ("exports", 128), ("datadirs", 30)]

SPANS: dict[str, tuple[int, int]] = {}
_off = 0
for _n, _d in GROUPS:
    SPANS[_n] = (_off, _off + _d)
    _off += _d
TOTAL = _off

VARIANTS = {
    "full":         [n for n, _ in GROUPS],
    "no_header":    [n for n, _ in GROUPS if n != "header"],
    "no_datadirs":  [n for n, _ in GROUPS if n != "datadirs"],
    "no_meta":      [n for n, _ in GROUPS if n not in ("header", "datadirs")],
    "content_only": ["byte_histogram", "byte_entropy_hist", "strings"],
    "meta_only":    ["header", "datadirs"],
}


def cols(keep: list[str]) -> np.ndarray:
    idx = []
    for g in keep:
        a, b = SPANS[g]
        idx.extend(range(a, b))
    return np.array(sorted(idx), dtype=int)


def load(split: str, d: Path):
    z = np.load(d / f"ember_{split}.npz", allow_pickle=True)
    return z["X"], z["y"]


def best_threshold(y, p) -> float:
    best_t, best_f1 = 0.5, -1.0
    for t in np.arange(0.05, 0.96, 0.01):
        f1 = f1_score(y, (p >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_t, best_f1 = float(t), f1
    return best_t


def run(name: str, keep: list[str], data, seed: int, rounds: int) -> dict:
    (Xtr, ytr), (Xva, yva), (Xte, yte) = data
    c = cols(keep)
    params = dict(objective="binary", metric="auc", learning_rate=0.05,
                  num_leaves=64, feature_fraction=0.8, bagging_fraction=0.8,
                  bagging_freq=5, min_data_in_leaf=20, verbose=-1,
                  seed=seed, num_threads=-1)
    model = lgb.train(params, lgb.Dataset(Xtr[:, c], ytr), num_boost_round=rounds,
                      valid_sets=[lgb.Dataset(Xva[:, c], yva)],
                      callbacks=[lgb.early_stopping(50, verbose=False)])
    thr = best_threshold(yva, model.predict(Xva[:, c], num_iteration=model.best_iteration))
    p = model.predict(Xte[:, c], num_iteration=model.best_iteration)
    pred = (p >= thr).astype(int)
    return {
        "variant": name, "n_features": int(len(c)), "threshold": round(thr, 2),
        "precision": float(precision_score(yte, pred, zero_division=0)),
        "recall": float(recall_score(yte, pred, zero_division=0)),
        "f1": float(f1_score(yte, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(yte, p)),
        "FN": int(((yte == 1) & (pred == 0)).sum()),
        "FP": int(((yte == 0) & (pred == 1)).sum()),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Ablation nhóm đặc trưng cho LightGBM.")
    ap.add_argument("--feat-dir", type=Path, default=ROOT / "data/interim/ember")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/baseline")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--rounds", type=int, default=1000)
    args = ap.parse_args()

    data = (load("train", args.feat_dir), load("val", args.feat_dir),
            load("test", args.feat_dir))
    assert data[0][0].shape[1] == TOTAL, \
        f"Số chiều {data[0][0].shape[1]} != {TOTAL} — GROUPS không khớp file đặc trưng!"

    res = []
    for name, keep in VARIANTS.items():
        r = run(name, keep, data, args.seed, args.rounds)
        res.append(r)
        print(f"  {name:14s} dim={r['n_features']:5d}  F1={r['f1']:.4f}  "
              f"AUC={r['roc_auc']:.4f}  FN={r['FN']:3d}  FP={r['FP']:3d}")

    base = next(r for r in res if r["variant"] == "full")
    for r in res:
        r["delta_f1_vs_full"] = round(r["f1"] - base["f1"], 4)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "lightgbm_ablation.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== BẢNG ABLATION (so với 'full') ===")
    print(f"{'Biến thể':15s}{'#chiều':>8s}{'F1':>9s}{'ΔF1':>9s}{'ROC-AUC':>10s}{'FN':>6s}")
    for r in res:
        print(f"{r['variant']:15s}{r['n_features']:8d}{r['f1']:9.4f}"
              f"{r['delta_f1_vs_full']:+9.4f}{r['roc_auc']:10.4f}{r['FN']:6d}")

    nm = next(r for r in res if r["variant"] == "no_meta")
    mo = next(r for r in res if r["variant"] == "meta_only")
    print("\n=== DIỄN GIẢI ===")
    print(f"  Bỏ header+datadirs: F1 {base['f1']:.4f} -> {nm['f1']:.4f} "
          f"({nm['delta_f1_vs_full']:+.4f})")
    print(f"  CHỈ header+datadirs (92 chiều): F1 {mo['f1']:.4f}")
    if mo["f1"] > 0.95:
        print("  ⚠️  Metadata MỘT MÌNH đã đạt F1>0,95 -> dataset có shortcut metadata rõ rệt.")
    if nm["delta_f1_vs_full"] > -0.01:
        print("  → Bỏ metadata gần như KHÔNG ảnh hưởng: baseline mạnh nhờ nội dung, "
              "giả thuyết 'sống nhờ header' KHÔNG đứng vững.")
    else:
        print("  → Bỏ metadata làm F1 tụt rõ: baseline phụ thuộc đáng kể vào metadata header.")
    print(f"\n→ {args.out_dir}/lightgbm_ablation.json")


if __name__ == "__main__":
    main()
