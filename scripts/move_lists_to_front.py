"""
move_lists_to_front.py — Chuyển LIST OF TABLES và LIST OF EQUATIONS lên đầu tài liệu,
đặt ngay sau TABLE OF CONTENTS (trước CHAPTER 1).

Giữ NGUYÊN mọi định dạng hiện có: script chỉ DI CHUYỂN phần tử XML, không tạo lại nội dung.

Sau khi chuyển, hai danh mục chiếm thêm vài trang ở đầu nên **toàn bộ số trang phía sau
dịch xuống**. Script vì thế chạy hai lượt: di chuyển -> render PDF -> đọc số trang thật ->
ghi lại số trang trong hai danh mục. Không đoán, không cộng trừ tay.

Mục lục (TOC) là field của Word nên số trang trong đó phải cập nhật bằng F9 trong Word.

Usage:
    python scripts/move_lists_to_front.py \\
        --in  "reports/Thesis Report SU26IA09_rev18.docx" \\
        --out "reports/Thesis Report SU26IA09_rev19.docx"
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

HEAD_TABLES = "LIST OF TABLES"
HEAD_EQ = "LIST OF EQUATIONS"
HEAD_REF = "REFERENCES"
ENTRY = re.compile(r"^(Table|Equation)\s")


def body_index(body, p_element) -> int:
    for i, el in enumerate(body):
        if el is p_element:
            return i
    return -1


def find_par(doc, text):
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    return None


def move_lists(doc) -> int:
    body = doc.element.body
    p_lt = find_par(doc, HEAD_TABLES)
    p_ref = find_par(doc, HEAD_REF)
    p_ch1 = next((p for p in doc.paragraphs
                  if p.text.strip().startswith("CHAPTER 1")), None)
    if not (p_lt and p_ref and p_ch1):
        raise SystemExit("Không tìm đủ mốc LIST OF TABLES / REFERENCES / CHAPTER 1.")

    i_lt = body_index(body, p_lt._p)
    i_ref = body_index(body, p_ref._p)
    i_ch1 = body_index(body, p_ch1._p)
    if not (i_lt < i_ref) or i_ch1 > i_lt:
        raise SystemExit("Thứ tự phần tử không như mong đợi.")

    block = list(body)[i_lt:i_ref]          # từ LIST OF TABLES đến ngay trước REFERENCES
    anchor = p_ch1._p
    for el in block:                        # giữ nguyên thứ tự khi chèn
        anchor.addprevious(el)
    return len(block)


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


def find_page(pages, needle, skip_first_n=0) -> str:
    """Tìm trang chứa `needle`; bỏ qua các trang đầu (chính là hai danh mục)."""
    key = norm(needle)[:48]
    for i, pg in enumerate(pages, 1):
        if i <= skip_first_n:
            continue
        if key in norm(pg):
            return str(i)
    return ""


def list_entries(doc):
    """Các dòng mục lục bảng/công thức nằm giữa hai tiêu đề danh mục và CHAPTER 1."""
    out, on = [], False
    for p in doc.paragraphs:
        t = p.text.strip()
        if t in (HEAD_TABLES, HEAD_EQ):
            on = True
            continue
        if t.startswith("CHAPTER 1"):
            break
        if on and ENTRY.match(t):
            out.append(p)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    args = ap.parse_args()

    doc = Document(args.src)
    n = move_lists(doc)
    print(f"  đã chuyển {n} phần tử lên trước CHAPTER 1")

    tmp = Path(tempfile.gettempdir()) / ("_mv_" + args.dst.name)
    doc.save(tmp)

    print("  render PDF để lấy số trang mới ...")
    pages = render_pages(tmp)
    print(f"  {len(pages)} trang")

    # Hai danh mục nằm ngay đầu tài liệu và CHỨA đúng những chuỗi ta đang dò,
    # nên phải bỏ qua toàn bộ phần đầu tới hết trang danh mục cuối cùng.
    # (Không dùng mốc "INTRODUCTION" vì mục lục cũng chứa chữ đó.)
    skip_to = 0
    for i, pg in enumerate(pages, 1):
        if pg.strip().startswith(("LIST OF TABLES", "LIST OF EQUATIONS")):
            skip_to = i
    print(f"  bỏ qua {skip_to} trang đầu (bìa + mục lục + hai danh mục)")

    doc = Document(tmp)
    ok, miss = 0, 0
    for p in list_entries(doc):
        title = p.text.strip()
        title = re.sub(r"\s*\.{2,}\s*\d*$", "", title)          # bỏ dot leader + số cũ
        title = re.sub(r"\t\d+$", "", title).strip()
        if title.startswith("Equation"):
            m = re.search(r"\((\d+\.\d+)\)", title)
            needle = f"({m.group(1)})" if m else title
        else:
            needle = title
        pg = find_page(pages, needle, skip_first_n=skip_to)
        if not pg:
            miss += 1
            continue
        if p.runs and p.runs[-1].text.strip().isdigit():
            p.runs[-1].text = pg
            ok += 1
        else:
            miss += 1
    print(f"  cập nhật số trang: {ok} mục · không dò được: {miss}")

    doc.save(args.dst)
    try:
        tmp.unlink(missing_ok=True)
    except OSError:
        pass

    d2 = Document(args.dst)
    order = [p.text.strip() for p in d2.paragraphs
             if p.text.strip() in (HEAD_TABLES, HEAD_EQ, HEAD_REF, "TABLE OF CONTENTS")
             or p.text.strip().startswith("CHAPTER 1")]
    print("\nThứ tự mới:", " → ".join(order))
    print(f"\n✓ Đã lưu: {args.dst}")
    print("  Mở Word → Ctrl+A → F9 → 'Update entire table' → Ctrl+S (cập nhật mục lục).")


if __name__ == "__main__":
    main()
