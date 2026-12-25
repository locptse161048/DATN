"""
fit_temperature.py — Hieu chinh do tin cay (temperature scaling) cho model HANH VI multi-label.

Multi-label sigmoid => fit RIENG mot nhiet do T cho MOI nhan (6 gia tri T), toi uu BCE tren tap VAL.
    p_hieu_chinh = sigmoid(logit / T)
  T > 1  -> keo xac suat ve giua  (model dang QUA TU TIN)
  T < 1  -> day xac suat ra bien  (model dang THIEU TU TIN)

QUAN TRONG: fit tren VAL, bao cao tren TEST (khong duoc fit tren test).
Chi can numpy — KHONG can torch/GPU.

Usage:
  python scripts/fit_temperature.py
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def sig(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -60, 60)))


def bce(logit, y, T):
    p = np.clip(sig(logit / T), 1e-7, 1 - 1e-7)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def fit_T(logit, y, lo=0.2, hi=10.0, iters=200):
    """Tim T toi thieu hoa BCE bang golden-section search (BCE loi theo T)."""
    gr = (np.sqrt(5) - 1) / 2
    a, b = lo, hi
    c, d = b - gr * (b - a), a + gr * (b - a)
    for _ in range(iters):
        if bce(logit, y, c) < bce(logit, y, d):
            b = d
        else:
            a = c
        c, d = b - gr * (b - a), a + gr * (b - a)
        if abs(b - a) < 1e-6:
            break
    return (a + b) / 2


def ece(p, y, n_bins=10):
    """Expected Calibration Error tren xac suat da gop (dung do tin cay = max(p,1-p))."""
    conf = np.maximum(p, 1 - p).ravel()
    corr = ((p >= 0.5) == y).ravel().astype(float)
    edges = np.linspace(0, 1, n_bins + 1)
    e = 0.0
    for i in range(n_bins):
        m = (conf > edges[i]) & (conf <= edges[i + 1])
        if m.sum():
            e += m.mean() * abs(corr[m].mean() - conf[m].mean())
    return float(e)


def brier(p, y):
    return float(np.mean((p - y) ** 2))


def f1_macro(p, y, thr=0.5):
    out = []
    for j in range(y.shape[1]):
        pred = p[:, j] >= thr
        tp = float((pred & (y[:, j] == 1)).sum())
        fp = float((pred & (y[:, j] == 0)).sum())
        fn = float((~pred & (y[:, j] == 1)).sum())
        out.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(out)), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=ROOT / "results/calibration")
    args = ap.parse_args()

    va = np.load(args.dir / "behavior_logits_val.npz", allow_pickle=True)
    te = np.load(args.dir / "behavior_logits_test.npz", allow_pickle=True)
    roles = [str(r) for r in va["roles"]]
    Lv, Yv = va["logits"].astype(np.float64), va["labels"].astype(np.float64)
    Lt, Yt = te["logits"].astype(np.float64), te["labels"].astype(np.float64)

    # --- fit T tren VAL, rieng tung nhan ---
    Ts = np.array([fit_T(Lv[:, j], Yv[:, j]) for j in range(len(roles))])
    print("Nhiet do T (fit tren VAL, rieng tung nhan):")
    for r, t in zip(roles, Ts):
        note = "qua tu tin -> keo ve giua" if t > 1.02 else ("thieu tu tin" if t < 0.98 else "gan nhu da chuan")
        print(f"  {r:12s} T = {t:5.3f}   ({note})")

    # --- danh gia tren TEST ---
    p_raw, p_cal = sig(Lt), sig(Lt / Ts)
    f1r, _ = f1_macro(p_raw, Yt)
    f1c, _ = f1_macro(p_cal, Yt)
    print(f"\n{'chi so':22s} {'TRUOC':>10s} {'SAU':>10s} {'thay doi':>12s}")
    for name, fn in (("ECE (cang thap tot)", ece), ("Brier (cang thap tot)", brier)):
        a, b = fn(p_raw, Yt), fn(p_cal, Yt)
        print(f"{name:22s} {a:10.4f} {b:10.4f} {(b-a)/a*100:11.1f}%")
    print(f"{'macro-F1 @0.5':22s} {f1r:10.4f} {f1c:10.4f} {(f1c-f1r):+11.4f}")
    print(f"{'do tin cay TB':22s} {np.maximum(p_raw,1-p_raw).mean():10.4f} "
          f"{np.maximum(p_cal,1-p_cal).mean():10.4f}")
    print(f"{'do chinh xac TB':22s} {(((p_raw>=.5)==Yt).mean()):10.4f} "
          f"{(((p_cal>=.5)==Yt).mean()):10.4f}")

    out = {"roles": roles, "temperature": {r: round(float(t), 4) for r, t in zip(roles, Ts)},
           "fitted_on": "behavior_split_val (n=%d)" % len(Yv),
           "evaluated_on": "behavior_split_test (n=%d)" % len(Yt),
           "test_ece_before": round(ece(p_raw, Yt), 4), "test_ece_after": round(ece(p_cal, Yt), 4),
           "test_brier_before": round(brier(p_raw, Yt), 4), "test_brier_after": round(brier(p_cal, Yt), 4),
           "test_macro_f1_before": round(f1r, 4), "test_macro_f1_after": round(f1c, 4),
           "usage": "p = sigmoid(logit / T[label]); thu tu nhan theo 'roles'"}
    (args.dir / "temperature.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDa luu: {args.dir / 'temperature.json'}")


if __name__ == "__main__":
    main()
