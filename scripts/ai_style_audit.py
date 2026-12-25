"""
ai_style_audit.py — Đo mật độ DẤU HIỆU VĂN PHONG AI trong Thesis Report, xếp hạng theo mục.

⚠️  KHÔNG phải máy dò AI. Không có công cụ nào đo được "% AI" một cách đáng tin cậy —
    các trình dò thương mại báo nhầm rất nhiều với văn học thuật trang trọng và với
    người viết tiếng Anh không phải bản ngữ. Script này chỉ đếm những ĐẶC ĐIỂM VĂN PHONG
    mà mô hình ngôn ngữ hay dùng quá tay, để biết nên đọc lại chỗ nào trước.

Sáu nhóm dấu hiệu:
  1. em_dash      — dấu gạch dài (—) dùng thay dấu phẩy/ngoặc, LLM lạm dụng rõ rệt
  2. not_but      — cấu trúc "not X but Y" / "It is not X, it is Y"
  3. signpost     — trạng ngữ dẫn dắt: Importantly, Notably, Crucially, In essence...
  4. buzzword     — từ ưa dùng: leverage, underscore, delve, pivotal, seamless, robust...
  5. participle   — mệnh đề phân từ đuôi câu: "..., highlighting the need for..."
  6. triad        — liệt kê ba vế "A, B, and C" trong cùng một câu

Cộng thêm hai chỉ số về nhịp văn:
  - sent_std      — độ lệch chuẩn độ dài câu. THẤP = câu đều đều, đặc trưng văn máy.
  - uniformity    — tỉ lệ câu nằm trong khoảng 15-30 từ. CAO = thiếu nhịp.

Usage:
    python scripts/ai_style_audit.py --in "reports/Thesis Report SU26IA09_rev14.docx"
    python scripts/ai_style_audit.py --in "..." --section "4.10"   # xem chi tiết 1 mục
"""
from __future__ import annotations

import argparse
import re
import statistics as st
from pathlib import Path

from docx import Document

SIGNPOST = [
    r"\bImportantly\b", r"\bNotably\b", r"\bCrucially\b", r"\bIn essence\b",
    r"\bIt is worth noting\b", r"\bIt should be noted\b", r"\bThat said\b",
    r"\bMoreover\b", r"\bFurthermore\b", r"\bAdditionally\b", r"\bIn particular\b",
    r"\bUltimately\b", r"\bIndeed\b", r"\bCritically\b", r"\bSignificantly\b",
]
BUZZWORD = [
    r"\bleverag\w*", r"\bunderscor\w*", r"\bdelv\w*", r"\bpivotal\b", r"\bseamless\w*",
    r"\brobust\w*", r"\bcomprehensive\w*", r"\bnuanced?\b", r"\blandscape\b",
    r"\brealm\b", r"\btestament\b", r"\bshowcas\w*", r"\bfoster\w*", r"\bharness\w*",
    r"\bintricate\w*", r"\bmyriad\b", r"\bparadigm\b", r"\bcornerstone\b",
    r"\bholistic\w*", r"\bsynerg\w*", r"\bfacilitat\w*", r"\bencompass\w*",
]
NOT_BUT = [
    r"\bnot (?:merely|simply|just|only)\b[^.]{0,60}\bbut\b",
    r"\bis not\b[^.]{0,50}\bit is\b",
    r"\brather than\b",
]
PARTICIPLE = [
    r",\s+(?:highlighting|underscoring|emphasi[sz]ing|demonstrating|reflecting|"
    r"ensuring|enabling|allowing|providing|offering|making|leaving|suggesting|"
    r"indicating|revealing)\b",
]
TRIAD = [r"\b\w+,\s+\w+,\s+and\s+\w+\b"]

GROUPS = [
    ("em_dash", [r"—"]),
    ("not_but", NOT_BUT),
    ("signpost", SIGNPOST),
    ("buzzword", BUZZWORD),
    ("participle", PARTICIPLE),
    ("triad", TRIAD),
]


def split_sections(doc):
    """Cắt tài liệu theo tiêu đề cấp 2 (mục X.Y)."""
    secs, cur, title = [], [], "(đầu tài liệu)"
    for p in doc.paragraphs:
        stl = p.style.name or ""
        t = p.text.strip()
        if not t:
            continue
        if stl in ("Heading 1", "Heading 2"):
            if cur:
                secs.append((title, " ".join(cur)))
            title, cur = t.replace("\n", " ")[:58], []
        elif not stl.startswith("Heading") and not stl.startswith("TOC"):
            if re.match(r"^(Table|Figure)\s+\d", t):     # bỏ caption
                continue
            cur.append(t)
    if cur:
        secs.append((title, " ".join(cur)))
    return secs


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) >= 3]


def score(text):
    words = len(text.split())
    if words < 120:
        return None
    per_k = lambda n: n / words * 1000
    out, total = {}, 0.0
    for name, pats in GROUPS:
        n = sum(len(re.findall(p, text, re.I)) for p in pats)
        out[name] = per_k(n)
        total += out[name]
    sl = [len(s.split()) for s in sentences(text)]
    out["words"] = words
    out["sent_std"] = st.pstdev(sl) if len(sl) > 1 else 0.0
    out["uniformity"] = sum(1 for x in sl if 15 <= x <= 30) / len(sl) * 100 if sl else 0
    # điểm gộp: mật độ dấu hiệu + phạt nếu câu quá đều
    out["score"] = total + max(0.0, (12 - out["sent_std"])) * 1.5
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--section", default=None, help="Xem chi tiết một mục.")
    ap.add_argument("--top", type=int, default=14)
    args = ap.parse_args()

    doc = Document(args.src)
    secs = split_sections(doc)
    rows = []
    for title, text in secs:
        s = score(text)
        if s:
            rows.append((title, text, s))

    if args.section:
        for title, text, s in rows:
            if title.startswith(args.section):
                print(f"=== {title} ===  ({s['words']} từ)\n")
                for name, pats in GROUPS:
                    hits = []
                    for p in pats:
                        for m in re.finditer(p, text, re.I):
                            a = max(0, m.start() - 55)
                            hits.append("…" + text[a:m.end() + 55].replace("\n", " ") + "…")
                    if hits:
                        print(f"  [{name}] {len(hits)} lần")
                        for h in hits[:5]:
                            print(f"      {h}")
                        print()
                return
        print("Không thấy mục.")
        return

    rows.sort(key=lambda r: -r[2]["score"])
    print(f"XẾP HẠNG MẬT ĐỘ DẤU HIỆU VĂN PHONG AI — {args.src.name}")
    print("(số liệu = lần/1000 từ; sent_std thấp = câu đều đều)\n")
    hdr = (f"{'Mục':<40}{'từ':>6}{'em—':>6}{'not/but':>8}{'dẫn':>6}"
           f"{'buzz':>6}{'ph.từ':>7}{'bộ3':>6}{'std':>6}{'ĐIỂM':>7}")
    print(hdr); print("-" * len(hdr))
    for title, _, s in rows[:args.top]:
        print(f"{title:<40}{s['words']:>6}{s['em_dash']:>6.1f}{s['not_but']:>8.1f}"
              f"{s['signpost']:>6.1f}{s['buzzword']:>6.1f}{s['participle']:>7.1f}"
              f"{s['triad']:>6.1f}{s['sent_std']:>6.1f}{s['score']:>7.1f}")
    print()
    med = st.median([r[2]["score"] for r in rows])
    print(f"Trung vị toàn bài: {med:.1f}  ·  số mục đo được: {len(rows)}")


if __name__ == "__main__":
    main()
