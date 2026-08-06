"""
vt_cache_to_jsonl.py — Chuyển vt_cache.json (raw VT v3 response) → JSONL cho ClarAVy.
Chạy trên HOST. Chỉ dùng dữ liệu VT sẵn có (không gọi thêm mạng).

Nhận NHIỀU cache (--cache a.json b.json ...) → xử lý LẦN LƯỢT từng file (giải phóng
trước khi nạp file sau) để không ngốn RAM cùng lúc. Gộp union theo sha (không ghi trùng).

vt_cache.json: { sha256: {"data": {"attributes": {"last_analysis_results": {...}}}}, ... }
ClarAVy nhận .jsonl định dạng VT API v3 (mỗi dòng 1 object, ASCII thuần).

Usage:
    python scripts/vt_cache_to_jsonl.py \
        --cache data/interim/vt_cache.json data/interim/vt_cache_teammate.json \
        --hashlist data/interim/behavior_hashlist.csv \
        --out data/interim/behavior_vt.jsonl
    # rồi:  claravy -f data/interim/behavior_vt.jsonl -o data/interim/claravy_out.txt -hash sha256 -bt 2
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, nargs="+",
                    default=[Path("data/interim/vt_cache.json")],
                    help="Một hoặc nhiều file vt_cache.json (xử lý lần lượt, union theo sha).")
    ap.add_argument("--hashlist", type=Path, default=Path("data/interim/behavior_hashlist.csv"),
                    help="Nếu có: chỉ xuất các sha trong danh sách này.")
    ap.add_argument("--out", type=Path, default=Path("data/interim/behavior_vt.jsonl"))
    args = ap.parse_args()

    want = None
    if args.hashlist.exists():
        want = {r["sha256"].lower() for r in csv.DictReader(open(args.hashlist, encoding="utf-8"))}

    written = set()
    n_nolar = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for cache_path in args.cache:
            if not cache_path.exists():
                print(f"[bỏ qua] không thấy {cache_path}")
                continue
            print(f"Đang đọc {cache_path} ...")
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
            n_file = 0
            for sha, raw in cache.items():
                shal = sha.lower()
                if want is not None and shal not in want:
                    continue
                if shal in written:                 # đã ghi từ cache trước
                    continue
                if not isinstance(raw, dict):
                    continue
                attrs = (raw.get("data") or {}).get("attributes") or {}
                if not attrs.get("last_analysis_results"):
                    n_nolar += 1
                    continue
                raw.setdefault("data", {})
                if isinstance(raw["data"], dict):
                    raw["data"].setdefault("id", shal)
                f.write(json.dumps(raw, ensure_ascii=True) + "\n")
                written.add(shal)
                n_file += 1
            print(f"  + {cache_path.name}: thêm {n_file} mẫu (tổng tích lũy {len(written)})")
            del cache                                # giải phóng RAM trước file sau

    print(f"\nXuất {len(written)} dòng → {args.out}")
    print(f"Chạy tiếp:  claravy -f {args.out} -o data/interim/claravy_out.txt -hash sha256 -bt 2")


if __name__ == "__main__":
    main()
