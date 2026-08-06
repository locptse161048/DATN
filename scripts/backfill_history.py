"""
backfill_history.py — Dựng lại history.json cho các run train TRƯỚC khi train.py
lưu history.json mỗi epoch (S6.2x). Parse ngược từ train.log (dòng
"Epoch NN/MM | loss=... | val acc=... f1=... auc=... | Ns"), KHÔNG cần train lại.

Usage:
    python scripts/backfill_history.py                    # tất cả run experiments/*/ thiếu history.json
    python scripts/backfill_history.py --filter detect_clean
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

EPOCH_RE = re.compile(
    r"Epoch (\d+)/\d+ \| loss=([\d.]+) \| val acc=([\d.]+) f1=([\d.]+) auc=([\d.]+) \| (\d+)s"
)


def parse_log(log_path: Path) -> list[dict]:
    history = []
    for line in log_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = EPOCH_RE.search(line)
        if not m:
            continue
        ep, loss, acc, f1, auc, t = m.groups()
        history.append({
            "epoch": int(ep), "loss": float(loss), "val_acc": float(acc),
            "val_f1": float(f1), "val_auc": float(auc), "epoch_time_s": float(t),
        })
    return history


def main():
    ap = argparse.ArgumentParser(description="Backfill history.json từ train.log cho run cũ.")
    ap.add_argument("--exp-dir", type=Path, default=Path("experiments"))
    ap.add_argument("--filter", default="", help="Chỉ xử lý run có chuỗi này trong tên.")
    ap.add_argument("--force", action="store_true", help="Ghi đè history.json đã có.")
    args = ap.parse_args()

    n_done, n_skip, n_fail = 0, 0, 0
    for run in sorted(args.exp_dir.iterdir()):
        if not run.is_dir() or (args.filter and args.filter not in run.name):
            continue
        out = run / "history.json"
        log = run / "train.log"
        if out.exists() and not args.force:
            n_skip += 1
            continue
        if not log.exists():
            continue
        history = parse_log(log)
        if not history:
            print(f"[LỖI] {run.name}: không parse được epoch nào từ train.log")
            n_fail += 1
            continue
        out.write_text(json.dumps(history, indent=2, ensure_ascii=False))
        print(f"[OK] {run.name}: {len(history)} epoch -> history.json")
        n_done += 1

    print(f"\nXONG. Backfill: {n_done} | bỏ qua (đã có): {n_skip} | lỗi: {n_fail}")


if __name__ == "__main__":
    main()
