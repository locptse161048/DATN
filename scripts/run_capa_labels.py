"""
run_capa_labels.py — Chạy Capa (TĨNH, không thực thi) trên từng PE trong behavior_dataset,
trích 'capa namespaces' + 'ATT&CK technique IDs' mỗi mẫu → CSV gọn.
CHẠY TRONG KALI (cần file PE). Chỉ CSV nhãn rời VM, không phải file thô.

Cài Capa:  pip install flare-capa --break-system-packages
  (gói đã kèm rules + signatures; nếu báo thiếu rules, thêm  -r /đường/dẫn/capa-rules)

Resumable + incremental: bỏ qua sha đã có trong output → chạy lại để tiếp.

Usage:
    python3 scripts/run_capa_labels.py --root data/raw/behavior_dataset \
        --out data/interim/capa_results.csv --timeout 120
"""
from __future__ import annotations
import argparse, csv, json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

COLS = ["sha256", "family", "status", "n_caps", "namespaces", "attack_ids"]


CAPA_CMD = ["capa", "-j", "-q"]     # được bổ sung -r/-s trong main()


def run_capa(path: Path, timeout: int):
    try:
        r = subprocess.run(CAPA_CMD + [str(path)],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except FileNotFoundError:
        sys.exit("Chưa cài capa → pip install flare-capa --break-system-packages")
    if not r.stdout.strip():
        return None, "capa_fail"
    try:
        return json.loads(r.stdout), "ok"
    except Exception:
        return None, "parse_fail"


def extract(doc: dict):
    ns, att = set(), set()
    for _name, rule in (doc.get("rules") or {}).items():
        meta = rule.get("meta", {})
        if meta.get("namespace"):
            ns.add(meta["namespace"])
        for a in (meta.get("attack") or []):
            if isinstance(a, dict) and a.get("id"):
                att.add(a["id"])
            elif isinstance(a, str):
                att.add(a)
    return ns, att


def process_one(path: Path, fam: str, timeout: int) -> dict:
    doc, status = run_capa(path, timeout)
    ns, att = (extract(doc) if doc else (set(), set()))
    return {"sha256": path.stem.lower(), "family": fam, "status": status,
            "n_caps": len(ns), "namespaces": "|".join(sorted(ns)),
            "attack_ids": "|".join(sorted(att))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("data/raw/behavior_dataset"))
    ap.add_argument("--out", type=Path, default=Path("data/interim/capa_results.csv"))
    ap.add_argument("--timeout", type=int, default=120, help="Giây tối đa/1 file.")
    ap.add_argument("--workers", type=int, default=4, help="Số file chạy Capa song song.")
    ap.add_argument("--max-mb", type=float, default=0,
                    help="Bỏ qua file lớn hơn (MB) — 0=không giới hạn. File to thường chậm & 0-cap.")
    ap.add_argument("--rules", default=str(Path.home() / "capa-rules"),
                    help="Thư mục capa-rules (pip flare-capa KHÔNG kèm rules).")
    ap.add_argument("--sigs", default=str(Path.home() / "capa-src" / "sigs"),
                    help="Thư mục signatures FLIRT (capa-src/sigs).")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    if not args.root.exists():
        sys.exit(f"Không thấy {args.root} — chạy trong Kali.")
    if not Path(args.rules).exists():
        sys.exit(f"Không thấy rules: {args.rules} — git clone https://github.com/mandiant/capa-rules.git")
    CAPA_CMD.extend(["-r", args.rules])
    if Path(args.sigs).exists():
        CAPA_CMD.extend(["-s", args.sigs])
    else:
        print(f"[cảnh báo] không thấy sigs {args.sigs} → chạy không FLIRT (kém chính xác hơn chút).")

    done = set()
    new_file = not args.out.exists()
    if not new_file:
        with open(args.out, encoding="utf-8") as f:
            done = {r["sha256"] for r in csv.DictReader(f)}

    files, skipped_big = [], []
    lim = args.max_mb * 1024 * 1024
    for fam_dir in sorted(p for p in args.root.iterdir() if p.is_dir()):
        for p in fam_dir.glob("*"):
            if p.suffix.lower() in (".exe", ".dll") and len(p.stem) == 64 and p.stem.lower() not in done:
                if lim and p.stat().st_size > lim:
                    skipped_big.append((p, fam_dir.name))
                else:
                    files.append((p, fam_dir.name))
    if args.limit:
        files = files[:args.limit]
    print(f"Đã có: {len(done)} | cần chạy Capa: {len(files)} | bỏ file >{args.max_mb}MB: {len(skipped_big)}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    print(f"Chạy Capa với {args.workers} worker song song...")
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new_file:
            w.writeheader()
        for p, fam in skipped_big:            # ghi luôn để không thử lại
            w.writerow({"sha256": p.stem.lower(), "family": fam, "status": "skipped_large",
                        "n_caps": 0, "namespaces": "", "attack_ids": ""})
        done_n = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(process_one, p, fam, args.timeout): p for p, fam in files}
            for fut in as_completed(futs):
                row = fut.result()
                w.writerow(row)           # ghi từ main thread → an toàn
                done_n += 1
                if done_n % 25 == 0:
                    f.flush()
                    print(f"  [{done_n}/{len(files)}] {row['sha256'][:12]} "
                          f"status={row['status']} caps={row['n_caps']}")
    print("Xong. →", args.out)


if __name__ == "__main__":
    main()
