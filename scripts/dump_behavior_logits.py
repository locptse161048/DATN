"""
dump_behavior_logits.py — Xuat LOGITS (diem TRUOC sigmoid) + NHAN cua model HANH VI.
Dung cho: temperature scaling / calibration / chinh nguong tren dashboard.

Tai dung BehaviorDataset cua train_behavior.py -> tien xu ly GIONG HET luc train.

Xuat ra (mac dinh results/calibration/):
  behavior_logits_val.npz    : logits (N,6) float32, labels (N,6) 0/1, sha256 (N,), roles (6,)
  behavior_logits_test.npz   : nhu tren, cho tap test
  behavior_logits_val.csv    : ban CSV de doc bang Excel/pandas (sha256 + 6 logit + 6 nhan)
  behavior_logits_test.csv

Usage:
  python scripts/dump_behavior_logits.py \
      --ckpt experiments/behavior_densenet121_224_s42_1785994456/best.pt \
      --model-name densenet121
"""
from __future__ import annotations
import argparse, csv, json, sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from src.models.factory import build_model            # noqa: E402
from train_behavior import BehaviorDataset, ROLES     # noqa: E402  (dung LAI dataset goc)


@torch.no_grad()
def dump(model, loader, device):
    L, Y = [], []
    for x, y in loader:
        L.append(model(x.to(device)).float().cpu().numpy())   # LOGITS: chua qua sigmoid
        Y.append(np.asarray(y, dtype=np.float32))
    return np.concatenate(L), np.concatenate(Y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--model-name", default="densenet121")
    ap.add_argument("--channel-stats", default="data/interim/channel_stats_behavior.json")
    ap.add_argument("--image-root", default="data/processed_behavior")
    ap.add_argument("--split-prefix", default="behavior_split")
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--splits", nargs="+", default=["val", "test"])
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results/calibration")
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = build_model(args.model_name, len(ROLES), False, False, 3)
    ck = torch.load(ROOT / args.ckpt, map_location=device, weights_only=False)
    model.load_state_dict(ck.get("model_state") or ck.get("model") or ck)
    model.eval().to(device)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for sp in args.splits:
        csv_path = ROOT / "data/interim" / f"{args.split_prefix}_{sp}.csv"
        ds = BehaviorDataset(csv_path, ROOT / args.channel_stats, args.img_size,
                             False, False, ROOT / args.image_root)
        dl = DataLoader(ds, batch_size=args.batch_size, num_workers=4, shuffle=False)
        logits, labels = dump(model, dl, device)
        shas = [r["sha256"] for r in ds.rows]
        assert len(shas) == len(logits), "lech so dong"

        npz = args.out_dir / f"behavior_logits_{sp}.npz"
        np.savez_compressed(npz, logits=logits.astype(np.float32),
                            labels=labels.astype(np.int8),
                            sha256=np.array(shas), roles=np.array(ROLES))
        out_csv = args.out_dir / f"behavior_logits_{sp}.csv"
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["sha256"] + [f"logit_{r}" for r in ROLES] + [f"label_{r}" for r in ROLES])
            for s, lg, y in zip(shas, logits, labels):
                w.writerow([s] + [round(float(v), 6) for v in lg] + [int(v) for v in y])

        p = 1 / (1 + np.exp(-logits))
        print(f"[{sp}] n={len(shas)}  logits{logits.shape}  "
              f"range=[{logits.min():.2f},{logits.max():.2f}]  "
              f"pos-rate/label={labels.mean(0).round(3).tolist()}")
        print(f"      -> {npz.name}, {out_csv.name}  (acc@0.5 = {(((p >= .5) == labels).mean()):.4f})")

    print(f"\nLuu tai: {args.out_dir}")
    print("Thu tu 6 nhan (CO DINH):", ROLES)


if __name__ == "__main__":
    main()
