"""
preprocess_width_experiment.py — Sinh anh voi WIDTH KHAC (mac dinh 512) cho thi nghiem
so sanh width 448 vs 512.
=====================================================================================
Doc danh sach mau tu sweep_clean_{train,val,test}.csv, join labels.csv de lay DUONG
DAN FILE PE GOC, roi sinh anh 3 kenh composite voi width moi (mac dinh 512), resize
ve img_size (mac dinh 224), luu sang thu muc rieng.

!!! QUAN TRONG — CHONG RO RI NHAN !!!
Script XU LY CA HAI LOP (benign + malware). TUYET DOI khong sinh anh khac width chi
cho mot lop — neu malware=512 con benign=448 thi model doan nhan qua WIDTH, ket qua
ao ~100%, vo hieu thi nghiem. Co --classes de kiem soat, mac dinh 'all'; chon khac
'all' se in canh bao lon.

CHAY TRONG VM CO LAP (can byte goc). Chi doc bytes, KHONG thuc thi.

Vi sao dung lai channel_stats_sweep.json: entropy & ascii tinh tu CHUOI BYTE (cua so
256B, doc lap width); gray = byte goc. Doi width chi doi cach cuon 2D -> gia tri pixel
gan nhu khong doi -> stat cu dung duoc.

Dau ra:
  data/processed_w512/<size>/<sha[:2]>/<sha>.png
  data/interim/preprocess_w512_manifest.csv

Usage (trong VM):
    python3 scripts/preprocess_width_experiment.py --width 512 --sizes 224 --workers 4
    # neu path trong labels.csv doi cho, them:  --search-root /duong/dan/goc
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
# tai dung dung logic sinh anh cua preprocess.py (khong lap code)
from preprocess import _process_one, CHANNEL_MODES  # noqa: E402

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

INTERIM = ROOT / "data" / "interim"


def load_raw_paths(labels_csv: Path) -> dict[str, str]:
    """sha256 -> duong dan file PE goc (tu labels.csv)."""
    m = {}
    with open(labels_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m[r["sha256"].lower()] = r.get("path", "")
    return m


def collect_samples(prefix: str, classes: str) -> dict[str, dict]:
    """Gom mau duy nhat (theo sha256) tu {prefix}_{train,val,test}.csv."""
    samples: dict[str, dict] = {}
    for part in ["train", "val", "test"]:
        p = INTERIM / ("%s_%s.csv" % (prefix, part))
        if not p.exists():
            logger.warning("Khong thay %s", p)
            continue
        with open(p, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                lab = str(r.get("label"))
                if classes == "malware" and lab != "1":
                    continue
                if classes == "benign" and lab != "0":
                    continue
                sha = r["sha256"].lower()
                samples.setdefault(sha, {"sha256": r["sha256"], "label": lab,
                                         "family": r.get("family", ""),
                                         "source": r.get("source", "")})
    return samples


def resolve_path(raw: str, sha: str, search_root: Path | None) -> str:
    if raw and Path(raw).exists():
        return raw
    if search_root:
        for c in (search_root / sha, search_root / (sha + ".bin"), search_root / (sha + ".exe")):
            if c.exists():
                return str(c)
        if raw:
            hit = next(search_root.rglob(Path(raw).name), None)
            if hit:
                return str(hit)
    return raw  # tra ve nguyen (se bao error neu khong ton tai)


def main() -> None:
    ap = argparse.ArgumentParser(description="Sinh anh width khac cho thi nghiem width (VM).")
    ap.add_argument("--prefix", default="sweep_clean",
                    help="Doc {prefix}_{train,val,test}.csv trong data/interim.")
    ap.add_argument("--labels", type=Path, default=INTERIM / "labels.csv")
    ap.add_argument("--width", type=int, default=512)
    # Muc tieu: so sanh pipeline 448 vs 512 -> train o ĐUNG do phan giai native.
    # Anh native width=512 -> resize ve 512x512 (KHONG ve 224). Diem so sanh 448 la
    # o sweep_clean img_size=448 (cell 448 cua luoi da lam sach).
    ap.add_argument("--sizes", type=int, nargs="+", default=[512])
    ap.add_argument("--out-dir", type=Path, default=ROOT / "data" / "processed_w512")
    ap.add_argument("--manifest", type=Path, default=INTERIM / "preprocess_w512_manifest.csv")
    ap.add_argument("--channel-mode", choices=list(CHANNEL_MODES), default="full")
    ap.add_argument("--classes", choices=["all", "malware", "benign"], default="all",
                    help="Mac dinh 'all' (BAT BUOC de so cong bang). Chon khac -> canh bao.")
    ap.add_argument("--min-bytes", type=int, default=4096)
    ap.add_argument("--max-bytes", type=int, default=31457280)
    ap.add_argument("--max-native-height", type=int, default=8192)
    ap.add_argument("--search-root", type=Path, default=None)
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    if args.classes != "all":
        logger.warning("=" * 70)
        logger.warning("CANH BAO: --classes=%s -> CHI sinh mot lop o width nay!", args.classes)
        logger.warning("Neu train chung voi lop kia o width khac => RO RI NHAN (ket qua ao).")
        logger.warning("Chi dung khi ban BIET ro minh dang lam gi. Mac dinh nen la 'all'.")
        logger.warning("=" * 70)

    raw_paths = load_raw_paths(args.labels)
    samples = collect_samples(args.prefix, args.classes)
    if args.limit:
        samples = dict(list(samples.items())[:args.limit])

    n_ben = sum(1 for s in samples.values() if s["label"] == "0")
    n_mal = sum(1 for s in samples.values() if s["label"] == "1")
    logger.info("Mau duy nhat: %d (benign %d, malware %d) | width=%d | sizes=%s | mode=%s",
                len(samples), n_ben, n_mal, args.width, args.sizes, args.channel_mode)

    # dung rows co cot 'path' (raw PE) de _process_one doc byte goc
    task_args, missing = [], 0
    for sha, s in samples.items():
        p = resolve_path(raw_paths.get(sha, ""), sha, args.search_root)
        if not p:
            missing += 1
        row = {"sha256": s["sha256"], "label": s["label"], "family": s["family"],
               "source": s["source"], "path": p}
        task_args.append({
            "row": row, "out_dir": str(args.out_dir), "width": args.width,
            "min_bytes": args.min_bytes, "max_bytes": args.max_bytes, "sizes": args.sizes,
            "save_native": False, "save_gray": False, "skip_existing": args.skip_existing,
            "max_native_height": args.max_native_height,
            "channel_mode": CHANNEL_MODES[args.channel_mode]})
    if missing:
        logger.warning("%d mau khong tim thay path goc (se bao error).", missing)

    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    cols = ["sha256", "label", "family", "source", "native_w", "native_h", "status", "image_224"]
    counts = {"ok": 0, "skipped_small": 0, "error": 0}

    with open(args.manifest, "w", newline="", encoding="utf-8") as mf:
        w = csv.DictWriter(mf, fieldnames=cols)
        w.writeheader()

        def handle(res, done):
            w.writerow(res)
            key = "error" if res["status"].startswith("error") else res["status"]
            counts[key] = counts.get(key, 0) + 1
            if done % 200 == 0:
                logger.info("Tien do %d/%d | ok=%d skip=%d err=%d",
                            done, len(task_args), counts["ok"],
                            counts["skipped_small"], counts["error"])

        if args.workers <= 1:
            for i, ta in enumerate(task_args, 1):
                handle(_process_one(ta), i)
        else:
            with ProcessPoolExecutor(max_workers=args.workers) as ex:
                futs = [ex.submit(_process_one, ta) for ta in task_args]
                for i, fut in enumerate(as_completed(futs), 1):
                    handle(fut.result(), i)

    logger.info("HOAN THANH: ok=%d skip=%d err=%d -> %s (anh: %s)",
                counts["ok"], counts["skipped_small"], counts["error"],
                args.manifest, args.out_dir)
    logger.info("Buoc tiep: train sweep tren image_root=%s @ img_size 512 roi so voi "
                "sweep_clean img_size=448 (cell 448 cua luoi).", args.out_dir)


if __name__ == "__main__":
    main()
