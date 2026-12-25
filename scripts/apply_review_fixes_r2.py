"""
apply_review_fixes_r2.py — Áp dụng bản kiểm tra lần 2 (`kiem_tra_van_phong_AI_rev16.md`).

Mục 3 của bản kiểm tra ("bắt buộc cập nhật mục lục") KHÔNG cần xử lý bằng script:
kiểm tra file rev16 trên đĩa cho thấy mục lục đã được cập nhật rồi — có đủ 4.10.1–4.10.9,
"4.11. Summary of Results", "5.1 The Research Problem in Brief" và "Finding 1 –" en-dash.
Người kiểm tra đọc bản trước khi mục lục được làm mới trong Word.

Bốn nhóm việc còn lại (mục 4 của bản kiểm tra):
  1. Chính tả Anh-Mỹ còn sót — CẢ TRONG BẢNG (bảng không nằm trong doc.paragraphs
     nên các lượt sửa trước bỏ sót)
  2. Dấu gạch " - " còn sót trong văn xuôi và trong bảng
  3. Giảm điệp khúc "must be stated" / "stated openly|plainly|clearly"
  4. Gỡ lặp nguyên văn MalImg/BIG2015 giữa Ch1–Ch2–Ch3; bỏ nhãn in đậm ở §1.2

Usage:
    python scripts/apply_review_fixes_r2.py \\
        --in  "reports/Thesis Report SU26IA09_rev16.docx" \\
        --out "reports/Thesis Report SU26IA09_rev17.docx"
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document

EN = "–"

# ---------------------------------------------------------------- 1. chính tả sót
SPELL = [
    (r"\butilization\b", "usage"), (r"\bUtilization\b", "Usage"),
    (r"\bUtilizes\b", "Uses"), (r"\butilizes\b", "uses"),
    (r"\bUtilizing\b", "Using"), (r"\butilizing\b", "using"),
    (r"\banalyzing\b", "analysing"), (r"\bAnalyzes\b", "Analyses"),
    (r"\banalyzes\b", "analyses"), (r"\banalyzed\b", "analysed"),
    (r"\bnormalize\b", "normalise"), (r"\bnormalized\b", "normalised"),
    (r"\bNormalize\b", "Normalise"), (r"\bnormalizes\b", "normalises"),
    (r"\bbehavior\b", "behaviour"), (r"\bBehavior\b", "Behaviour"),
    (r"\bbehavioral\b", "behavioural"),
]

# ---------------------------------------------------------------- 3. "must be stated"
STATED = [
    ("One qualification should be stated plainly: VGG16 achieves",
     "One qualification applies: VGG16 achieves"),
    ("It should be stated clearly that Finding 1 is a trend supported by the data",
     "Finding 1 is a trend supported by the data"),
    ("The limitation must be stated: an AUROC of about 0.89",
     "The limitation is real: an AUROC of about 0.89"),
    ("One qualification must be stated: URLhaus and MalwareBazaar",
     "One caveat applies: URLhaus and MalwareBazaar"),
    ("a limitation that must be stated openly.",
     "a limitation worth acknowledging directly."),
    ("that limitation should be stated openly rather than papered over with a "
     "favourable-looking table",
     "that limitation is acknowledged here instead of being papered over with a "
     "favourable-looking table"),
]

# ---------------------------------------------------------------- 4. gỡ lặp nội dung
DEDUP = [
    # §3.2.1 — rút còn câu dẫn chiếu, vì §2.1.6 mới là nơi phân tích đầy đủ
    ("The two benchmark datasets most frequently cited in the literature were deemed "
     "unsuitable for this study, as detailed in Section 2.1.6. MalImg contains "
     "exclusively malicious samples, making it incapable of supporting binary detection. "
     "Microsoft BIG2015 lacks benign samples and had all Portable Executable (PE) headers "
     "deliberately stripped prior to publication; because PE headers contain the richest "
     "structural signals in an executable, models trained on BIG2015 cannot generalise to "
     "intact binaries. Feature-vector datasets such as EMBER were likewise excluded "
     "because they provide pre-extracted numerical features instead of the raw binary "
     "byte streams required to construct multi-channel visual representations. "
     "Consequently, a custom dataset of complete, unmodified PE files was constructed, "
     "preserving all structural regions including PE headers.",
     "Section 2.1.6 set out why neither MalImg nor Microsoft BIG2015 can support a binary "
     "detection study, and why feature-vector collections such as EMBER cannot feed an "
     "image pipeline at all. A custom dataset of complete, unmodified PE files was "
     "therefore built for this project, preserving every structural region including the "
     "headers."),
    # §1.1 vs §2.1.1 — đổi cách diễn đạt ở chỗ thứ hai
    ("modern variants employing obfuscation techniques such as packing, encryption, "
     "polymorphism, and metamorphism.",
     "modern variants that repack, encrypt or rewrite themselves between builds."),
]

# ---------------------------------------------------------------- 4. §1.2 nhãn -> văn xuôi
# (nhãn cần xoá, chuỗi mở đầu đoạn thân, câu dẫn mới thêm vào trước)
LABELS_12 = [
    ("The Limitations of Single-Channel Grayscale Representations:",
     "The standard practice since Nataraj et al. (2011)",
     "The first issue concerns the representation itself. "),
    ("The Absence of a Suitable Public Image Dataset:",
     "The two datasets most frequently used in the literature",
     "The second is the absence of a usable public image dataset. "),
    ("Shortcut Learning and Data Source Bias:",
     "When malicious and benign files are sourced from distinct repositories",
     "A third problem is shortcut learning. "),
    ("The Closed-Set Assumption in Family Classification:",
     "A classifier trained on a fixed taxonomy of malware families",
     "The fourth is the closed-set assumption in family classification. "),
    ("Computational Efficiency and Practical Deployment:",
     "Higher detection accuracy typically incurs greater computational overhead",
     "The fifth concerns cost at deployment time. "),
]

# §1.2 đoạn MalImg rút ngắn (Chương 2 mới là nơi phân tích đầy đủ)
SHORTEN_12 = (
    "The two datasets most frequently used in the literature are fundamentally "
    "unsuitable for a binary detection study. MalImg consists exclusively of malware, "
    "making it applicable for family classification but incapable of separating "
    "malicious files from benign ones. Microsoft BIG2015 had its Portable Executable "
    "(PE) headers deliberately stripped prior to publication " + EN + " destroying the "
    "specific region richest in structural signals " + EN + " and similarly lacks benign "
    "files. Consequently, a robust detection study necessitates the construction of a "
    "custom dataset comprising complete, unmodified PE files. This introduces a secondary "
    "challenge: labels derived from folder names or single sources are inherently "
    "untrustworthy, and erroneous labels silently cap achievable accuracy while "
    "artificially inflating apparent errors.",
    "Neither of the two datasets most often used in this literature can support a binary "
    "detection study: MalImg holds no benign files, and BIG2015 had its PE headers "
    "stripped before release (§2.1.6 examines both in detail). Building a custom dataset "
    "of complete, unmodified PE files is therefore unavoidable, and that in turn raises a "
    "labelling problem, because labels taken from folder names or from a single source "
    "are not trustworthy enough to train against.",
)


def replace_in_par(par, old, new) -> bool:
    if old not in par.text:
        return False
    for r in par.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    if not par.runs:
        return False
    par.runs[0].text = par.text.replace(old, new)
    for r in par.runs[1:]:
        r.text = ""
    return True


def all_paragraphs(doc):
    """Đoạn trong thân bài VÀ trong mọi ô bảng (bảng không có trong doc.paragraphs)."""
    yield from doc.paragraphs
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    args = ap.parse_args()

    doc = Document(args.src)

    # --- 4a. §1.2: bỏ nhãn in đậm, gộp vào câu mở đoạn ---
    n_lbl = 0
    for label, body_start, lead in LABELS_12:
        lab_p = next((p for p in doc.paragraphs if p.text.strip() == label), None)
        body_p = next((p for p in doc.paragraphs
                       if p.text.strip().startswith(body_start)), None)
        if lab_p is None or body_p is None:
            continue
        lab_p._p.getparent().remove(lab_p._p)
        body_p.runs[0].text = lead + body_p.runs[0].text
        n_lbl += 1
    print(f"  [4a §1.2 nhãn] {n_lbl}/{len(LABELS_12)}")

    # --- 4b. rút gọn đoạn lặp ---
    n_d = 0
    for old, new in [SHORTEN_12] + DEDUP:
        for p in doc.paragraphs:
            if replace_in_par(p, old, new):
                n_d += 1
                break
    print(f"  [4b gỡ lặp] {n_d}/{1 + len(DEDUP)}")

    # --- 3. must be stated ---
    n_s = 0
    for old, new in STATED:
        for p in doc.paragraphs:
            if replace_in_par(p, old, new):
                n_s += 1
                break
    print(f"  [3 stated] {n_s}/{len(STATED)}")

    # --- 1 + 2. chính tả và dấu gạch, quét CẢ BẢNG ---
    ref_i = next((i for i, p in enumerate(doc.paragraphs)
                  if p.text.strip() == "REFERENCES"), 10**9)
    body_ids = {id(p._p) for p in doc.paragraphs[ref_i:]}      # bỏ qua references
    n_sp, n_dash = 0, 0
    for p in all_paragraphs(doc):
        if id(p._p) in body_ids:
            continue
        for r in p.runs:
            if not r.text:
                continue
            t0 = r.text
            for pat, rep in SPELL:
                r.text = re.sub(pat, rep, r.text)
            if r.text != t0:
                n_sp += 1
            t1 = r.text
            r.text = re.sub(r"(?<=\S) - (?=\S)", f" {EN} ", r.text)
            if r.text != t1:
                n_dash += 1
    print(f"  [1 chính tả] {n_sp} run · [2 gạch ngang] {n_dash} run")

    doc.save(args.dst)

    # --- kiểm tra lại ---
    d2 = Document(args.dst)
    txt = " ".join(p.text for p in all_paragraphs(d2))
    print("\n=== SAU KHI SỬA ===")
    for pat, label in [(r"\butiliz", "utiliz*"), (r"\banalyz", "analyz*"),
                       (r"\bnormaliz", "normaliz*"), (r"\bbehavior\b", "behavior"),
                       (r"must be stated", "must be stated"),
                       (r"stated (?:plainly|openly|clearly)", "stated plainly/openly"),
                       (r"\S - \S", '" - " (gạch lệch)')]:
        print(f"  {label:26s} còn {len(re.findall(pat, txt))}")
    print(f"  {'rather than':26s} còn {txt.count('rather than')}")
    print(f"\n✓ Đã lưu: {args.dst}")


if __name__ == "__main__":
    main()
