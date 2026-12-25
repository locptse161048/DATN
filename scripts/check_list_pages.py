"""
check_list_pages.py — Đối chiếu số trang ghi trong LIST OF TABLES / LIST OF EQUATIONS
với vị trí THẬT của chú thích trong bản render.

Cách làm: render docx ra PDF, tách theo trang, rồi với mỗi mục trong danh mục đi tìm
trang đầu tiên (SAU phần danh mục) có chứa đúng chuỗi chú thích đó. So với số đang ghi.

    --fix   ghi lại số trang đúng và lưu ra file mới

Usage:
    python scripts/check_list_pages.py --in "reports/Thesis Report SU26IA09_rev22.docx"
    python scripts/check_list_pages.py --in "..." --fix --out "...rev23.docx"
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from docx import Document

HEADS = ("LIST OF TABLES", "LIST OF EQUATIONS")
ENTRY = re.compile(r"^(Table|Equation)\s")


def render_pages(docx_path: Path) -> list[str]:
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                    str(docx_path), "--outdir", str(tmp)],
                   capture_output=True, timeout=600)
    pdf = next(iter(tmp.glob("*.pdf")), None)
    if pdf is None:
        return []
    out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                         capture_output=True, text=True).stdout
    shutil.rmtree(tmp, ignore_errors=True)
    return out.split("\f")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def list_entries(doc):
    out, on = [], False
    for p in doc.paragraphs:
        t = p.text.strip()
        if t in HEADS:
            on = True
            continue
        if t.startswith("CHAPTER 1") or t == "REFERENCES":
            if on:
                break
        if on and ENTRY.match(t):
            out.append(p)
    return out


def entry_parts(p):
    """Tách (tiêu đề, số trang đang ghi) từ một dòng danh mục."""
    raw = p.text.strip()
    m = re.search(r"(\d+)\s*$", raw)
    shown = m.group(1) if m else ""
    title = raw[: m.start()] if m else raw
    title = re.sub(r"[.\s\t]+$", "", title).strip()
    return title, shown


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--out", dest="dst", type=Path)
    args = ap.parse_args()

    print("Render PDF ...")
    pages = render_pages(args.src)
    print(f"  {len(pages)} trang")

    skip_to = 0
    for i, pg in enumerate(pages, 1):
        if pg.strip().startswith(HEADS):
            skip_to = i
    print(f"  bỏ qua {skip_to} trang đầu (bìa, mục lục, hai danh mục)\n")

    doc = Document(args.src)
    rows, bad = [], 0
    for p in list_entries(doc):
        title, shown = entry_parts(p)
        if title.startswith("Equation"):
            m = re.search(r"\((\d+\.\d+)\)", title)
            needle = f"({m.group(1)})" if m else title
        else:
            needle = title
        key = norm(needle)[:48]
        real = ""
        for i, pg in enumerate(pages, 1):
            if i <= skip_to:
                continue
            if key in norm(pg):
                real = str(i)
                break
        ok = (shown == real and real != "")
        if not ok:
            bad += 1
        rows.append((title[:56], shown, real, ok, p))

    print(f"{'Mục':<58}{'ghi':>5}{'thật':>6}   ")
    print("-" * 74)
    for title, shown, real, ok, _ in rows:
        mark = "" if ok else "   <-- LỆCH" if real else "   <-- không dò được"
        print(f"{title:<58}{shown:>5}{real or '?':>6}{mark}")

    print(f"\nTổng {len(rows)} mục · đúng {len(rows)-bad} · lệch {bad}")

    if args.fix:
        if not args.dst:
            raise SystemExit("Cần --out khi dùng --fix.")

        # Bản đồ "Table 4.13." -> text chú thích THẬT trong thân bài.
        # Dựng lại dòng danh mục từ nguồn này, vì đã phát hiện vài dòng bị tách run
        # và mất dấu gạch nối ("Per-behaviour" -> "Per behaviour").
        body_cap = {}
        seen_lists = False
        for q in doc.paragraphs:
            t = q.text.strip()
            if t in HEADS:
                seen_lists = True
            if t.startswith("CHAPTER 1"):
                seen_lists = False
            if seen_lists:
                continue
            m = re.match(r"^(Table\s+\d+(?:\.\d+)?\.)\s+(.*)$", t)
            if m and "\t" not in t:
                body_cap.setdefault(m.group(1), t)

        n_txt, n_pg = 0, 0
        for title, shown, real, ok, q in rows:
            key = re.match(r"^(Table\s+\d+(?:\.\d+)?\.)", title)
            true_txt = body_cap.get(key.group(1)) if key else None

            # 1) sửa text nếu lệch so với chú thích thân bài
            if true_txt and norm(true_txt) != norm(title):
                q.runs[0].text = true_txt
                for r in q.runs[1:-1]:
                    if r.text:
                        r.text = ""
                n_txt += 1
                # dò lại trang bằng text đúng
                k2 = norm(true_txt)[:48]
                for i, pg in enumerate(pages, 1):
                    if i > skip_to and k2 in norm(pg):
                        real = str(i)
                        break

            # 2) sửa số trang
            if real and q.runs and q.runs[-1].text.strip().isdigit() \
                    and q.runs[-1].text.strip() != real:
                q.runs[-1].text = real
                n_pg += 1

        doc.save(args.dst)
        print(f"\n✓ Sửa {n_txt} dòng sai chữ · {n_pg} số trang → {args.dst}")
    elif bad:
        print("\nChạy lại với --fix --out <file> để ghi lại số đúng.")
    else:
        print("\n✓ Tất cả số trang khớp.")


if __name__ == "__main__":
    main()
