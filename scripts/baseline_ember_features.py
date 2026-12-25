"""
baseline_ember_features.py — BASELINE 2 (bước 1/2): trích ĐẶC TRƯNG TĨNH kiểu EMBER.

Tái hiện tinh thần EMBER (Anderson & Roth 2018) bằng `pefile` + numpy, KHÔNG cần `lief`
(thư viện này rất kén phiên bản). Đây là bản **EMBER-style** — phải ghi rõ trong báo cáo
là bản tái hiện rút gọn, không phải EMBER gốc bit-by-bit.

Nhóm đặc trưng (tổng 1.273 chiều):
  1. Byte histogram                     256   phân bố byte, chuẩn hoá
  2. Byte-entropy histogram             256   histogram 2D (entropy cửa sổ x byte), 16x16
  3. String features                     20   số chuỗi in được, độ dài TB, entropy ký tự,
                                              đếm path/URL/registry/MZ...
  4. General info                        10   size, vsize, imports, exports, debug, tls...
  5. Header info                         62   machine/subsystem/characteristics (hashing)
  6. Section info                       255   số section, entropy/size/props (hashing)
  7. Imports                            256   tên DLL + hàm (hashing trick)
  8. Exports                            128   tên hàm export (hashing trick)
  9. Data directories                    30   size + vaddr của 15 thư mục dữ liệu

Mẫu KHÔNG parse được PE (packed/hỏng header) -> vector 0 cho các nhóm cần parse,
GIỮ LẠI mẫu (không loại) + đếm vào `n_parse_failed`. Con số này chính là bằng chứng
cho luận điểm "phương pháp ảnh không cần parse PE nên không vỡ với file hỏng".

CHẠY TRONG KALI (cần PE thô):
    python3 scripts/baseline_ember_features.py --split train
    python3 scripts/baseline_ember_features.py --split val
    python3 scripts/baseline_ember_features.py --split test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

try:
    import pefile
except ImportError:
    sys.exit("Thiếu pefile:  pip install pefile")

ROOT = Path(__file__).resolve().parents[1]
MAX_READ = 30 * 1024 * 1024          # đọc tối đa 30MB (khớp cấu hình ảnh)
PRINTABLE = re.compile(rb"[\x20-\x7e]{5,}")


# ---------------------------------------------------------------- hashing trick
def _hash_bucket(text: str, dim: int) -> int:
    h = hashlib.md5(text.encode("utf-8", "ignore")).digest()
    return int.from_bytes(h[:4], "little") % dim


def hashed(items: list[str], dim: int) -> np.ndarray:
    """FeatureHasher đơn giản: đếm số lần rơi vào mỗi bucket."""
    v = np.zeros(dim, dtype=np.float32)
    for it in items:
        v[_hash_bucket(it, dim)] += 1.0
    return v


# ---------------------------------------------------------------- nhóm 1-3 (byte)
def byte_histogram(data: np.ndarray) -> np.ndarray:
    h = np.bincount(data, minlength=256).astype(np.float32)
    s = h.sum()
    return h / s if s else h


def byte_entropy_histogram(data: np.ndarray, window: int = 2048,
                           step: int = 1024, bins: int = 16) -> np.ndarray:
    """Histogram 2D: (entropy cửa sổ) x (giá trị byte) -> 16x16 = 256 chiều."""
    out = np.zeros((bins, bins), dtype=np.float32)
    if data.size < window:
        window, step = data.size, max(1, data.size)
    for i in range(0, max(1, data.size - window + 1), step):
        blk = data[i:i + window]
        if blk.size == 0:
            break
        c = np.bincount(blk, minlength=256).astype(np.float64)
        p = c / c.sum()
        nz = p[p > 0]
        ent = float(-(nz * np.log2(nz)).sum())              # 0..8
        row = min(bins - 1, int(ent / 8.0 * bins))
        col_hist = np.bincount(blk // (256 // bins), minlength=bins)[:bins]
        out[row] += col_hist
    s = out.sum()
    return (out / s if s else out).ravel()


def string_features(raw: bytes) -> np.ndarray:
    strs = PRINTABLE.findall(raw)
    n = len(strs)
    lens = np.array([len(s) for s in strs], dtype=np.float32) if n else np.zeros(1, np.float32)
    allc = b"".join(strs)
    if allc:
        c = np.bincount(np.frombuffer(allc, np.uint8) - 0x20, minlength=96)[:96]
        p = c / c.sum()
        nz = p[p > 0]
        char_ent = float(-(nz * np.log2(nz)).sum())
    else:
        char_ent = 0.0
    low = allc.lower()
    return np.array([
        n, float(lens.mean()), float(lens.max()) if n else 0.0, char_ent,
        low.count(b"c:\\"), low.count(b"http://"), low.count(b"https://"),
        low.count(b"hkey_"), low.count(b".dll"), low.count(b".exe"),
        raw.count(b"MZ"), low.count(b"cmd.exe"), low.count(b"powershell"),
        low.count(b"temp"), low.count(b"appdata"), low.count(b"software\\"),
        low.count(b"createprocess"), low.count(b"virtualalloc"),
        low.count(b"getprocaddress"), low.count(b"loadlibrary"),
    ], dtype=np.float32)


# ---------------------------------------------------------------- nhóm 4-9 (PE)
def pe_features(pe, size: int) -> tuple[np.ndarray, ...]:
    """Trả (general, header, section, imports, exports, datadirs)."""
    oh = getattr(pe, "OPTIONAL_HEADER", None)
    fh = getattr(pe, "FILE_HEADER", None)

    n_imp_dll = n_imp_fn = n_exp = 0
    imp_items: list[str] = []
    exp_items: list[str] = []
    if hasattr(pe, "DIRECTORY_ENTRY_IMPORT"):
        for e in pe.DIRECTORY_ENTRY_IMPORT:
            dll = (e.dll or b"").decode("utf-8", "ignore").lower()
            n_imp_dll += 1
            for imp in e.imports:
                nm = (imp.name or b"").decode("utf-8", "ignore")
                n_imp_fn += 1
                imp_items.append(f"{dll}:{nm}")
            imp_items.append(dll)
    if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
        for s in getattr(pe.DIRECTORY_ENTRY_EXPORT, "symbols", []):
            nm = (s.name or b"").decode("utf-8", "ignore")
            n_exp += 1
            exp_items.append(nm)

    secs = list(getattr(pe, "sections", []))
    general = np.array([
        size, getattr(oh, "SizeOfImage", 0), n_imp_dll, n_imp_fn, n_exp,
        len(secs),
        1.0 if hasattr(pe, "DIRECTORY_ENTRY_DEBUG") else 0.0,
        1.0 if hasattr(pe, "DIRECTORY_ENTRY_TLS") else 0.0,
        1.0 if hasattr(pe, "DIRECTORY_ENTRY_RESOURCE") else 0.0,
        1.0 if hasattr(pe, "DIRECTORY_ENTRY_BASERELOC") else 0.0,
    ], dtype=np.float32)

    header = np.concatenate([
        np.array([
            getattr(fh, "Machine", 0), getattr(fh, "Characteristics", 0),
            getattr(fh, "NumberOfSections", 0), getattr(fh, "TimeDateStamp", 0),
            getattr(oh, "Subsystem", 0), getattr(oh, "DllCharacteristics", 0),
            getattr(oh, "Magic", 0), getattr(oh, "MajorLinkerVersion", 0),
            getattr(oh, "MinorLinkerVersion", 0), getattr(oh, "SizeOfCode", 0),
            getattr(oh, "SizeOfHeaders", 0), getattr(oh, "AddressOfEntryPoint", 0),
            getattr(oh, "ImageBase", 0), getattr(oh, "SectionAlignment", 0),
            getattr(oh, "FileAlignment", 0), getattr(oh, "CheckSum", 0),
            getattr(oh, "MajorOperatingSystemVersion", 0),
            getattr(oh, "MajorSubsystemVersion", 0),
        ], dtype=np.float32),
        hashed([f"machine:{getattr(fh,'Machine',0)}",
                f"subsys:{getattr(oh,'Subsystem',0)}",
                f"dllchar:{getattr(oh,'DllCharacteristics',0)}"], 44),
    ])

    sec_names, sec_num = [], []
    for s in secs:
        nm = s.Name.decode("utf-8", "ignore").rstrip("\x00")
        try:
            ent = float(s.get_entropy())
        except Exception:
            ent = 0.0
        sec_names += [f"name:{nm}", f"prop:{nm}:{s.Characteristics}"]
        sec_num += [s.SizeOfRawData, s.Misc_VirtualSize, ent]
    sec_stat = np.array([
        len(secs),
        float(np.mean([sec_num[i] for i in range(2, len(sec_num), 3)])) if secs else 0.0,
        float(np.max([sec_num[i] for i in range(2, len(sec_num), 3)])) if secs else 0.0,
        sum(1 for s in secs if s.SizeOfRawData == 0),
        sum(1 for s in secs if s.Characteristics & 0x20000000),   # EXECUTE
        sum(1 for s in secs if s.Characteristics & 0x80000000),   # WRITE
        float(np.mean([sec_num[i] for i in range(0, len(sec_num), 3)])) if secs else 0.0,
    ], dtype=np.float32)
    section = np.concatenate([sec_stat, hashed(sec_names, 248)])

    dd = []
    for d in getattr(oh, "DATA_DIRECTORY", [])[:15]:
        dd += [d.Size, d.VirtualAddress]
    dd += [0] * (30 - len(dd))
    datadirs = np.array(dd[:30], dtype=np.float32)

    return general, header, section, hashed(imp_items, 256), hashed(exp_items, 128), datadirs


ZERO = {"general": 10, "header": 62, "section": 255,
        "imports": 256, "exports": 128, "datadirs": 30}


def extract(path: Path) -> tuple[np.ndarray, bool]:
    """Trả (vector đặc trưng, parse_ok)."""
    raw = path.open("rb").read(MAX_READ)
    data = np.frombuffer(raw, dtype=np.uint8)

    parts = [byte_histogram(data), byte_entropy_histogram(data), string_features(raw)]
    ok = True
    try:
        pe = pefile.PE(data=raw, fast_load=False)
        parts += list(pe_features(pe, len(raw)))
        pe.close()
    except Exception:
        ok = False
        parts += [np.zeros(ZERO[k], dtype=np.float32)
                  for k in ["general", "header", "section", "imports", "exports", "datadirs"]]
    return np.concatenate(parts).astype(np.float32), ok


def main() -> None:
    ap = argparse.ArgumentParser(description="Trích đặc trưng EMBER-style (pefile).")
    ap.add_argument("--split", default="test", choices=["train", "val", "test"])
    ap.add_argument("--split-prefix", default="split_clean")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/interim/labels_clean.csv")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "data/interim/ember")
    args = ap.parse_args()

    meta = {r["sha256"].lower(): r["path"]
            for r in csv.DictReader(open(args.labels, encoding="utf-8"))}
    rows = list(csv.DictReader(
        open(ROOT / f"data/interim/{args.split_prefix}_{args.split}.csv", encoding="utf-8")))
    print(f"[{args.split}] {len(rows)} mẫu")

    X, y, shas, n_fail, n_miss = [], [], [], 0, 0
    t0 = time.time()
    for i, r in enumerate(rows, 1):
        sha = r["sha256"].lower()
        p = ROOT / meta.get(sha, "")
        if not p.is_file():
            found = next(ROOT.joinpath("data/raw").rglob(f"{sha}*"), None)
            if found is None:
                n_miss += 1
                continue
            p = found
        try:
            v, ok = extract(p)
        except Exception as e:
            print(f"  [lỗi] {sha[:12]}: {type(e).__name__}")
            n_miss += 1
            continue
        X.append(v); y.append(int(r["label"])); shas.append(sha)
        n_fail += (not ok)
        if i % 500 == 0:
            print(f"  {i}/{len(rows)} | parse lỗi {n_fail} | {time.time()-t0:.0f}s")

    X = np.vstack(X); y = np.array(y, dtype=np.int64)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out_dir / f"ember_{args.split}.npz",
                        X=X, y=y, sha256=np.array(shas))
    stat = {"split": args.split, "n": int(X.shape[0]), "dim": int(X.shape[1]),
            "n_parse_failed": n_fail, "n_missing_file": n_miss,
            "seconds": round(time.time() - t0, 1)}
    (args.out_dir / f"ember_{args.split}_stat.json").write_text(
        json.dumps(stat, indent=2), encoding="utf-8")
    print(f"\n✓ {X.shape} | PE parse lỗi: {n_fail} ({n_fail/max(1,len(y))*100:.1f}%) "
          f"| thiếu file: {n_miss}")
    print(f"→ {args.out_dir}/ember_{args.split}.npz")


if __name__ == "__main__":
    main()
