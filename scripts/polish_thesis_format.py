"""
polish_thesis_format.py — Chuẩn hoá định dạng Thesis Report.

Sáu việc:
  1. Mục lục về một font Times New Roman (sửa CẢ style TOC 1/2/3 để giữ được sau khi F9).
  2. Mỗi CHAPTER (và REFERENCES, các danh mục) bắt đầu ở trang mới.
  3. Thụt dòng đầu mỗi đoạn thân bài.
  4. Đánh số công thức — công thức trong tài liệu là ẢNH chèn, nên số được đặt
     căn phải cùng dòng với ảnh theo đúng quy ước IEEE.
  5. Mục REFERENCES: thụt treo (hanging indent) + giãn dòng sát.
  6. Thêm LIST OF TABLES và LIST OF EQUATIONS ngay trước REFERENCES.

Số trang trong hai danh mục được lấy THẬT bằng cách render PDF rồi dò vị trí caption,
không phải điền tay. Chạy hai lượt: lượt 1 áp dụng 1-5, render, lượt 2 chèn danh mục.

Usage:
    python scripts/polish_thesis_format.py \
        --in "reports/Thesis Report SU26IA09_rev6.docx" \
        --out "reports/Thesis Report SU26IA09_rev7.docx"
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

FONT = "Times New Roman"
SZ = Pt(13)
INDENT = Inches(0.5)

# đoạn chứa ẢNH công thức (xác định qua tỉ lệ khung + ngữ cảnh §3.3.2)
EQ_MARKERS = [
    ("3.1", "3-channel composite spatial tensor"),
    ("3.2", "Channel 1: Grayscale"),
    ("3.3", "Channel 2: Local Shannon Entropy"),
    ("3.4", "Channel 3: Printable ASCII Density"),
]


# ------------------------------------------------------------------ tiện ích
def set_font(run, bold=None, italic=None, size=SZ):
    run.font.size = size
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = rpr.makeelement(qn("w:rFonts"), {})
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), FONT)
    return run


def _pPr(par):
    return par._p.get_or_add_pPr()


# Thu tu BAT BUOC cua cac the con trong <w:pPr> theo lucid OOXML (CT_PPr).
# Chen sai thu tu -> Word bao file hong va doi sua chua. Phai chen dung cho.
_PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE",
    "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
    "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
    "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle",
    "rPr", "sectPr", "pPrChange",
]


def pPr_child(ppr, tag: str):
    """Lay (hoac tao) the con cua pPr, CHEN DUNG VI TRI theo lucid OOXML."""
    q = qn("w:" + tag)
    el = ppr.find(q)
    if el is not None:
        return el
    el = ppr.makeelement(q, {})
    try:
        rank = _PPR_ORDER.index(tag)
    except ValueError:
        ppr.append(el)
        return el
    for child in ppr:
        name = child.tag.split("}")[-1]
        if name in _PPR_ORDER and _PPR_ORDER.index(name) > rank:
            child.addprevious(el)
            return el
    ppr.append(el)
    return el



def set_spacing(par, before=None, after=None, line=None):
    ppr = _pPr(par)
    sp = pPr_child(ppr, "spacing")
    if before is not None:
        sp.set(qn("w:before"), str(before))
    if after is not None:
        sp.set(qn("w:after"), str(after))
    if line is not None:
        sp.set(qn("w:line"), str(line))
        sp.set(qn("w:lineRule"), "auto")


def page_break_before(par, on=True):
    ppr = _pPr(par)
    el = ppr.find(qn("w:pageBreakBefore"))
    if on and el is None:
        pPr_child(ppr, "pageBreakBefore")
    elif not on and el is not None:
        ppr.remove(el)


def is_image_par(par) -> bool:
    return bool(par._p.findall(".//" + qn("a:blip")))


# ------------------------------------------------------------------ 1. font mục lục
def fix_toc_font(doc) -> int:
    """Đặt font cho style TOC 1..5 (giữ được sau khi Word tính lại mục lục)."""
    n = 0
    from docx.enum.style import WD_STYLE_TYPE
    for lvl in range(1, 6):
        name = f"TOC {lvl}"
        try:
            st = doc.styles[name]
        except KeyError:
            st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = doc.styles["Normal"]
        st.font.name = FONT
        st.font.size = SZ
        st.font.bold = False
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = rpr.makeelement(qn("w:rFonts"), {})
            rpr.insert(0, rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), FONT)
        n += 1

    # và sửa luôn phần mục lục đang lưu sẵn trong file
    body = doc.element.body
    inside, changed = False, 0
    for el in body.iter():
        if el.tag == qn("w:instrText") and "TOC" in (el.text or ""):
            inside = True
        elif inside and el.tag == qn("w:fldChar") and \
                el.get(qn("w:fldCharType")) == "end":
            inside = False
        elif inside and el.tag == qn("w:rPr"):
            rf = el.find(qn("w:rFonts"))
            if rf is None:
                rf = el.makeelement(qn("w:rFonts"), {})
                el.insert(0, rf)
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rf.set(qn(a), FONT)
            b = el.find(qn("w:b"))
            if b is not None:
                b.set(qn("w:val"), "0")
            changed += 1
    return changed


# ------------------------------------------------------------------ 2. ngắt trang
def break_chapters(doc) -> int:
    n = 0
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("CHAPTER") or t in ("REFERENCES", "ABSTRACT",
                                            "ACKNOWLEDGEMENT", "TABLE OF CONTENTS"):
            page_break_before(p, True)
            n += 1
    return n


# ------------------------------------------------------------------ 3. thụt dòng đầu
def indent_body(doc, ref_start: int) -> int:
    """Thụt dòng đầu cho đoạn THÂN BÀI. Bỏ qua tiêu đề, caption, ảnh, mục references."""
    n = 0
    for i, p in enumerate(doc.paragraphs):
        if i >= ref_start:                       # references xử lý riêng
            continue
        st = p.style.name or ""
        t = p.text.strip()
        if st.startswith("Heading") or st.startswith("Title") or st.startswith("TOC"):
            continue
        if not t or is_image_par(p):
            continue
        if re.match(r"^(Table|Figure)\s+\d", t):  # caption
            continue
        if t.startswith("CHAPTER") or t in ("REFERENCES",):
            continue
        if len(t) < 60 and not t.endswith("."):   # tiêu đề con dạng chữ thường
            continue
        ppr = _pPr(p)
        ind = pPr_child(ppr, "ind")
        if ind.get(qn("w:left")):                 # đoạn đã thụt lề trái -> để yên
            continue
        ind.set(qn("w:firstLine"), str(int(INDENT.twips)))
        n += 1
    return n


# ------------------------------------------------------------------ 4. số công thức
def number_equations(doc, usable_twips: int):
    """Đặt số công thức căn phải, cùng dòng với ảnh công thức."""
    paras = doc.paragraphs
    done = []
    for num, marker in EQ_MARKERS:
        idx = next((i for i, p in enumerate(paras) if marker in p.text), None)
        if idx is None:
            continue
        # ảnh công thức là đoạn CHỈ có ảnh, nằm ngay sau đoạn mô tả
        eq = next((paras[j] for j in range(idx + 1, min(idx + 4, len(paras)))
                   if is_image_par(paras[j]) and not paras[j].text.strip()), None)
        if eq is None:
            continue
        # Bo cuc IEEE: cong thuc CAN GIUA, so cong thuc CAN PHAI, cung mot dong.
        # Dung 2 diem dung tab (giua + phai) thay vi can le ca doan, vi can le doan
        # se keo ca so cong thuc vao giua.
        eq.alignment = WD_ALIGN_PARAGRAPH.LEFT
        ppr = _pPr(eq)
        for old in ppr.findall(qn("w:tabs")):
            ppr.remove(old)
        tabs = pPr_child(ppr, "tabs")
        for val, pos in (("center", usable_twips // 2), ("right", usable_twips)):
            tb = tabs.makeelement(qn("w:tab"), {})
            tb.set(qn("w:val"), val)
            tb.set(qn("w:pos"), str(pos))
            tabs.append(tb)

        lead = eq._p.makeelement(qn("w:r"), {})          # tab -> day anh vao giua
        lead.append(lead.makeelement(qn("w:tab"), {}))
        ppr.addnext(lead)

        r = eq.add_run()                                  # tab -> day so ra phai
        r._r.append(r._r.makeelement(qn("w:tab"), {}))
        set_font(eq.add_run(f"({num})"))
        done.append((num, eq))
    return done


# ------------------------------------------------------------------ 5. references
def format_references(doc, ref_start: int) -> int:
    """Thụt treo + giãn dòng sát; đổi '1.' thành '[1]' theo chuẩn IEEE."""
    n = 0
    for p in list(doc.paragraphs[ref_start + 1:]):
        t = p.text.strip()
        if not t and not is_image_par(p):        # dong trong -> xoa cho sat
            p._p.getparent().remove(p._p)
            continue
        ppr = _pPr(p)
        ind = pPr_child(ppr, "ind")

        m = re.match(r"^(\d+)\.\s+", t)
        if m:                                     # mục tài liệu
            num = m.group(1)
            for r in p.runs:
                if r.text.strip():
                    r.text = re.sub(r"^\s*\d+\.\s+", f"[{num}]\t", r.text, count=1)
                    break
            ind.set(qn("w:left"), "624")          # ~0.43"
            ind.set(qn("w:hanging"), "624")
            set_spacing(p, before=20, after=20, line=240)
            n += 1
        elif t.startswith("http"):                # URL nối tiếp mục trên
            ind.set(qn("w:left"), "624")
            ind.set(qn("w:firstLine"), "0")
            set_spacing(p, before=0, after=20, line=240)
        else:                                     # tiêu đề nhóm
            ind.set(qn("w:left"), "0")
            set_spacing(p, before=140, after=60, line=240)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return n


# ------------------------------------------------------------------ 6. danh mục
def collect_entries(doc):
    # caption THAT co dang "Table N[.M]. Tieu de" — dau cham ngay sau so.
    # Loai cau van dan nhu "Table 4.2 reports the results ..." (khong co dau cham).
    pat = re.compile(r"^Table\s+\d+(\.\d+)*\.\s+\S")
    return [p.text.strip() for p in doc.paragraphs if pat.match(p.text.strip())]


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


def find_page(pages: list[str], needle: str) -> str:
    key = re.sub(r"\s+", " ", needle)[:45]
    for i, pg in enumerate(pages, 1):
        if key in re.sub(r"\s+", " ", pg):
            return str(i)
    return ""


def add_lists(doc, ref_par, tables, equations, pages, usable_twips: int):
    def head(text):
        """Sao chep dinh dang cua tieu de REFERENCES de hai danh muc dong bo."""
        import copy as _c
        p = ref_par.insert_paragraph_before("", style=ref_par.style)
        if ref_par._p.pPr is not None:
            if p._p.pPr is not None:
                p._p.remove(p._p.pPr)
            p._p.insert(0, _c.deepcopy(ref_par._p.pPr))
        page_break_before(p, True)
        src = ref_par.runs[0] if ref_par.runs else None
        r = p.add_run(text)
        if src is not None and src._r.rPr is not None:
            r._r.insert(0, _c.deepcopy(src._r.rPr))
        else:
            set_font(r, bold=True)
        return p

    def entry(text, page):
        p = ref_par.insert_paragraph_before("", style="Normal")
        set_spacing(p, 20, 20, 240)
        ppr = _pPr(p)
        ind = pPr_child(ppr, "ind")
        ind.set(qn("w:left"), "624")
        ind.set(qn("w:hanging"), "624")
        tabs = pPr_child(ppr, "tabs")
        tb = tabs.makeelement(qn("w:tab"), {})
        tb.set(qn("w:val"), "right")
        tb.set(qn("w:leader"), "dot")
        tb.set(qn("w:pos"), str(usable_twips))
        tabs.append(tb)
        set_font(p.add_run(text))
        if page:
            r = p.add_run()
            r._r.append(r._r.makeelement(qn("w:tab"), {}))
            set_font(p.add_run(page))
        return p

    head("LIST OF TABLES")
    for t in tables:
        entry(t, find_page(pages, t))

    head("LIST OF EQUATIONS")
    for num, txt in equations:
        entry(f"Equation ({num}) — {txt}", find_page(pages, f"({num})"))


# ------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    args = ap.parse_args()

    doc = Document(args.src)
    sec = doc.sections[0]
    usable = int((sec.page_width - sec.left_margin - sec.right_margin) / 635)  # EMU->twips

    # lỗi style có sẵn: '3.3.3 ...' đang là Normal
    for p in doc.paragraphs:
        if p.text.strip().startswith("3.3.3 Tensor Normalization") and \
                not (p.style.name or "").startswith("Heading"):
            p.style = doc.styles["Heading 3"]
            print("  sửa: '3.3.3 Tensor Normalization...' Normal -> Heading 3")
            break

    print(f"  [1] font mục lục: {fix_toc_font(doc)} chỗ")
    print(f"  [2] ngắt trang: {break_chapters(doc)} mục")

    ref_start = next(i for i, p in enumerate(doc.paragraphs)
                     if p.text.strip() == "REFERENCES")
    print(f"  [3] thụt dòng đầu: {indent_body(doc, ref_start)} đoạn")

    eqs = number_equations(doc, usable)
    print(f"  [4] đánh số công thức: {len(eqs)} — {[e[0] for e in eqs]}")

    print(f"  [5] references: {format_references(doc, ref_start)} mục")

    # lượt 1 -> render lấy số trang thật
    tmp_doc = Path(tempfile.gettempdir()) / ("_tmp_" + args.dst.name)
    doc.save(tmp_doc)
    print("  [6] render PDF để lấy số trang thật ...")
    pages = render_pages(tmp_doc)
    print(f"      {len(pages)} trang")

    doc = Document(tmp_doc)
    tables = collect_entries(doc)
    eq_titles = [("3.1", "3-channel composite construction"),
                 ("3.2", "Channel 1 — grayscale mapping"),
                 ("3.3", "Channel 2 — local Shannon entropy"),
                 ("3.4", "Channel 3 — printable ASCII density")]
    ref_par = next(p for p in doc.paragraphs if p.text.strip() == "REFERENCES")
    add_lists(doc, ref_par, tables, eq_titles, pages, usable)
    print(f"      LIST OF TABLES: {len(tables)} mục · LIST OF EQUATIONS: {len(eq_titles)}")

    doc.save(args.dst)
    try:
        tmp_doc.unlink(missing_ok=True)
    except OSError:
        pass
    print(f"\n✓ Đã lưu: {args.dst}")
    print("  Mở Word -> Ctrl+A -> F9 -> 'Update entire table' -> Ctrl+S")


if __name__ == "__main__":
    main()
