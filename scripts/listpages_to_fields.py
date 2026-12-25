"""
listpages_to_fields.py — Đổi số trang TĨNH trong LIST OF TABLES / LIST OF EQUATIONS
thành TRƯỜNG PAGEREF để Word tự tính.

VÌ SAO CẦN: các bản trước điền số trang lấy từ bản render bằng LibreOffice. Số đó đúng
trong PDF ấy, nhưng **Word phân trang khác LibreOffice** (khác thuật toán ngắt dòng,
khác cách xử lý widow/orphan, khác metric font), nên khi mở bằng Word số trang lệch.
Chỉ có Word mới biết chắc một bảng nằm ở trang nào trong Word.

Cách làm — đúng cơ chế mà mục lục đang dùng:
  1. Đặt BOOKMARK quanh từng chú thích bảng / từng công thức trong thân bài.
  2. Trong dòng danh mục, thay run số trang bằng trường  { PAGEREF <bookmark> \\h }.
  3. Đánh dấu trường là "cũ" để Word tính lại ngay khi mở (giá trị hiện có vẫn được
     giữ làm giá trị tạm, nên mở bằng phần mềm khác vẫn thấy số).

Từ đó về sau, mỗi lần Ctrl+A → F9 thì danh mục tự cập nhật giống mục lục, không cần
chạy lại script này nữa.

Usage:
    python scripts/listpages_to_fields.py \\
        --in  "reports/Thesis Report SU26IA09_rev23.docx" \\
        --out "reports/Thesis Report SU26IA09_rev24.docx"
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

HEADS = ("LIST OF TABLES", "LIST OF EQUATIONS")
TABLE_CAP = re.compile(r"^(Table\s+\d+(?:\.\d+)?)\.\s+\S")
EQ_ENTRY = re.compile(r"^Equation\s*\((\d+\.\d+)\)")


def max_bookmark_id(doc) -> int:
    ids = [int(b.get(qn("w:id"), 0))
           for b in doc.element.body.iter(qn("w:bookmarkStart"))]
    return max(ids) if ids else 0


def bookmark_paragraph(par, name: str, bid: int) -> None:
    """Bọc bookmark quanh toàn bộ đoạn."""
    p = par._p
    start = p.makeelement(qn("w:bookmarkStart"), {})
    start.set(qn("w:id"), str(bid))
    start.set(qn("w:name"), name)
    end = p.makeelement(qn("w:bookmarkEnd"), {})
    end.set(qn("w:id"), str(bid))
    ppr = p.find(qn("w:pPr"))
    if ppr is not None:
        ppr.addnext(start)
    else:
        p.insert(0, start)
    p.append(end)


def rebuild_entry(par, title: str, bookmark: str, seed: str) -> None:
    """Dựng lại HOÀN TOÀN một dòng danh mục: [tiêu đề] [tab] [trường PAGEREF].

    Phải dựng lại chứ không vá, vì lượt sửa trước đã làm hỏng cấu trúc 19 dòng:
    khi xoá text của run chứa <w:tab/>, python-docx xoá luôn phần tử tab, khiến
    số trang dính liền tiêu đề và mất dot leader.
    Giữ nguyên pPr (thụt treo + điểm dừng tab có dot leader).
    """
    p = par._p
    rpr = None
    for r in par.runs:                      # lấy mẫu định dạng ký tự trước khi xoá
        if r.text.strip():
            rpr = r._r.find(qn("w:rPr"))
            break
    for r in list(par.runs):                # xoá sạch run cũ
        p.remove(r._r)

    import copy

    def run(*children):
        r = p.makeelement(qn("w:r"), {})
        if rpr is not None:
            r.append(copy.deepcopy(rpr))
        for c in children:
            r.append(c)
        return r

    def el(tag, **attrs):
        e = p.makeelement(qn(tag), {})
        for k, v in attrs.items():
            e.set(qn(k), v)
        return e

    def text(s):
        t = el("w:t")
        t.text = s
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return t

    instr = el("w:instrText")
    instr.text = f" PAGEREF {bookmark} \\h "
    instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    begin = el("w:fldChar", **{"w:fldCharType": "begin"})
    begin.set(qn("w:dirty"), "true")          # -> Word tính lại khi mở

    seq = [run(text(title)),
           run(el("w:tab")),
           run(begin),
           run(instr),
           run(el("w:fldChar", **{"w:fldCharType": "separate"})),
           run(text(seed)),
           run(el("w:fldChar", **{"w:fldCharType": "end"}))]
    for r in seq:
        p.append(r)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    args = ap.parse_args()

    doc = Document(args.src)
    ps = doc.paragraphs

    # --- 1. xác định vùng danh mục (đầu tài liệu) ---
    lo = hi = None
    for i, p in enumerate(ps):
        t = p.text.strip()
        if t in HEADS and lo is None:
            lo = i
        if t.startswith("CHAPTER 1") and lo is not None:
            hi = i
            break
    if lo is None or hi is None:
        raise SystemExit("Không xác định được vùng LIST.")

    # --- 2. đặt bookmark cho chú thích bảng và công thức trong THÂN BÀI ---
    bid = max_bookmark_id(doc) + 100
    marks_tbl, marks_eq = {}, {}
    for p in ps[hi:]:
        t = p.text.strip()
        m = TABLE_CAP.match(t)
        if m and "\t" not in t:
            key = m.group(1)
            if key not in marks_tbl:
                name = "_Ref" + key.replace(" ", "").replace(".", "_")
                bookmark_paragraph(p, name, bid)
                marks_tbl[key] = name
                bid += 1
        for mm in re.finditer(r"\((\d\.\d)\)\s*$", t):
            k = mm.group(1)
            if k not in marks_eq:
                name = f"_RefEq_{k.replace('.', '_')}"
                bookmark_paragraph(p, name, bid)
                marks_eq[k] = name
                bid += 1
    print(f"  bookmark: {len(marks_tbl)} bảng · {len(marks_eq)} công thức")

    # --- 3. đổi số trang trong danh mục thành trường PAGEREF ---
    body_txt = {}
    for q in ps[hi:]:
        t = q.text.strip()
        m = TABLE_CAP.match(t)
        if m and "\t" not in t:
            body_txt.setdefault(m.group(1), t)

    n_ok, n_skip = 0, 0
    for p in ps[lo:hi]:
        t = p.text.strip()
        m = TABLE_CAP.match(t)
        me = EQ_ENTRY.match(t)
        if not (m or me):
            continue
        seed = ""
        mm = re.search(r"(\d+)\s*$", t)
        if mm:
            seed = mm.group(1)
        if m:
            key = m.group(1)
            name = marks_tbl.get(key)
            title = body_txt.get(key, re.sub(r"[.\s]*\d+$", "", t).strip())
        else:
            name = marks_eq.get(me.group(1))
            title = re.sub(r"[.\s]*\d+$", "", t).strip()
        if not name:
            n_skip += 1
            continue
        rebuild_entry(p, title, name, seed or "1")
        n_ok += 1
    print(f"  dựng lại + gắn PAGEREF: {n_ok} mục · bỏ qua: {n_skip}")

    doc.save(args.dst)
    print(f"\n✓ Đã lưu: {args.dst}")
    print("  Mở Word → Ctrl+A → F9 → 'Update entire table' → Ctrl+S.")
    print("  Từ nay số trang trong hai danh mục tự cập nhật như mục lục.")


if __name__ == "__main__":
    main()
