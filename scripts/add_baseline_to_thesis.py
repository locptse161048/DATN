"""
add_baseline_to_thesis.py — Chèn mục so sánh baseline vào Thesis Report (bản tiếng Anh).

Chèn mục mới "4.10. Comparison with Established Detection Methods" ngay trước mục
"4.10. Summary of Results" hiện có, rồi đánh số lại mục cũ thành 4.11 và bảng 4.16 -> 4.20.
Đồng thời cập nhật §5.4.8 (Scope of Comparison) vì nội dung cũ nói "chưa so sánh với
EMBER-style features" — nay đã so rồi, để nguyên sẽ mâu thuẫn.

Định dạng bám đúng tài liệu gốc: Times New Roman 13pt (sz=26), căn đều, bảng style af4,
viền đơn 8sz, ô căn giữa.

Usage:
    python scripts/add_baseline_to_thesis.py \
        --in "reports/Thesis Report SU26IA09_rev1.docx" \
        --out "reports/Thesis Report SU26IA09_rev2.docx"
"""
from __future__ import annotations

import argparse
import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

FONT = "Times New Roman"
SZ = Pt(13)


# ---------------------------------------------------------------- helpers
def _fmt_run(run, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = SZ
    run.bold = bold
    run.italic = italic
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = rpr.makeelement(qn("w:rFonts"), {})
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), FONT)
    return run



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


def _spacing(par, before=180, after=180):
    ppr = par._p.get_or_add_pPr()
    sp = pPr_child(ppr, "spacing")
    sp.set(qn("w:before"), str(before))
    sp.set(qn("w:after"), str(after))
    sp.set(qn("w:line"), "240")
    sp.set(qn("w:lineRule"), "auto")


def add_para(doc, anchor, text, style="Normal", bold=False, italic=False):
    """Chèn một đoạn NGAY TRƯỚC `anchor`."""
    p = anchor.insert_paragraph_before("", style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if style.startswith("Heading"):
        _spacing(p, 160, 80)
    else:
        _spacing(p, 180, 180)
    if text:
        _fmt_run(p.add_run(text), bold=bold, italic=italic)
    return p


# Thu tu bat buoc cua the con trong <w:tblPr> (CT_TblPr).
_TBLPR_ORDER = [
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
    "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
    "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription",
    "tblPrChange",
]


def tblPr_child(tblpr, tag: str):
    """Lay (hoac tao) the con cua tblPr, CHEN DUNG VI TRI theo lucid OOXML."""
    q = qn("w:" + tag)
    el = tblpr.find(q)
    if el is not None:
        return el
    el = tblpr.makeelement(q, {})
    rank = _TBLPR_ORDER.index(tag)
    for child in tblpr:
        name = child.tag.split("}")[-1]
        if name in _TBLPR_ORDER and _TBLPR_ORDER.index(name) > rank:
            child.addprevious(el)
            return el
    tblpr.append(el)
    return el


def _cell_borders(cell):
    tcpr = cell._tc.get_or_add_tcPr()
    borders = tcpr.makeelement(qn("w:tcBorders"), {})
    for side in ("top", "left", "bottom", "right"):
        e = borders.makeelement(qn(f"w:{side}"), {})
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "8")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        borders.append(e)
    tcpr.append(borders)


def add_table(doc, anchor, rows, widths, header_bold=True):
    """Tạo bảng khớp định dạng gốc rồi chuyển lên trước `anchor`."""
    n_r, n_c = len(rows), len(rows[0])
    t = doc.add_table(rows=n_r, cols=n_c)
    try:
        t.style = doc.styles["af4"]  # noqa
    except KeyError:
        pass
    layout = tblPr_child(t._tbl.tblPr, "tblLayout")
    layout.set(qn("w:type"), "fixed")

    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = t.cell(r_i, c_i)
            cell.width = widths[c_i]
            _cell_borders(cell)
            par = cell.paragraphs[0]
            par.alignment = (WD_ALIGN_PARAGRAPH.LEFT if c_i == 0
                             else WD_ALIGN_PARAGRAPH.CENTER)
            _spacing(par, 36, 36)
            _fmt_run(par.add_run(str(val)), bold=(header_bold and r_i == 0))
    anchor._p.addprevious(t._tbl)
    return t


def fix_heading_styles(doc) -> int:
    """Sửa các đoạn bị gán nhầm style Heading trong bản gốc.

    Ba lỗi có sẵn trong rev1, chỉ lộ ra khi mục lục được tính lại:
      - đoạn văn "The two benchmark datasets..." mang style Heading 3 -> phải là Normal
      - tiêu đề "3.2.2 Data Sources" mang style Normal          -> phải là Heading 3
      - đoạn văn "The system demonstrates..."  mang style Heading 2 -> phải là Normal
    Hệ quả: mục lục thiếu mục 3.2.2 nhưng lại chèn cả đoạn văn vào.

    Định dạng được sao chép từ một đoạn cùng loại đã đúng, thay vì đặt tay.
    """
    paras = doc.paragraphs

    def find(prefix, exact=False):
        for p in paras:
            t = p.text.strip()
            if (t == prefix) if exact else t.startswith(prefix):
                return p
        return None

    # mẫu định dạng chuẩn để sao chép
    good_h3 = find("3.2.3 Label Verification and Cleaning")
    good_body = find("All malware was handled inside an isolated virtual machine")

    def apply(par, style_name, template):
        par.style = doc.styles[style_name]
        if template is not None and template._p.pPr is not None:
            if par._p.pPr is not None:
                par._p.remove(par._p.pPr)
            par._p.insert(0, copy.deepcopy(template._p.pPr))
        for r in par.runs:                       # bỏ định dạng trực tiếp còn sót
            r.bold = None
            r.italic = None
            r.font.size = SZ
            r.font.name = FONT
        return 1

    n = 0
    p1 = find("The two benchmark datasets most frequently cited")
    if p1 is not None and (p1.style.name or "").startswith("Heading"):
        n += apply(p1, "Normal", good_body)
        print("  sửa: 'The two benchmark datasets...' Heading 3 -> Normal")

    p2 = find("3.2.2 Data Sources")
    if p2 is not None and not (p2.style.name or "").startswith("Heading"):
        n += apply(p2, "Heading 3", good_h3)
        print("  sửa: '3.2.2 Data Sources' Normal -> Heading 3")

    p3 = find("The system demonstrates that the approach works")
    if p3 is not None and (p3.style.name or "").startswith("Heading"):
        n += apply(p3, "Normal", good_body)
        print("  sửa: 'The system demonstrates...' Heading 2 -> Normal")

    return n


def mark_toc_dirty(doc) -> bool:
    """Đánh dấu trường mục lục là 'cũ' để Word TỰ cập nhật khi mở file.

    Mục lục trong Word là một FIELD có lưu sẵn kết quả lần render cuối. Sửa tài liệu
    bằng python-docx không đụng tới phần lưu sẵn đó, nên mục lục vẫn hiện số cũ.
    Đặt w:dirty="true" trên fldChar mở đầu -> Word tính lại trường ngay khi mở.
    """
    body = doc.element.body
    begins, marked = [], 0
    for el in body.iter():
        tag = el.tag
        if tag == qn("w:fldChar") and el.get(qn("w:fldCharType")) == "begin":
            begins.append(el)
        elif tag == qn("w:instrText") and begins:
            if "TOC" in (el.text or ""):
                begins[-1].set(qn("w:dirty"), "true")
                marked += 1
        elif tag == qn("w:fldChar") and el.get(qn("w:fldCharType")) == "end":
            if begins:
                begins.pop()
    return marked > 0


def find_par(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def retext(par, new_text):
    """Thay text của đoạn, giữ định dạng run đầu."""
    runs = par.runs
    if not runs:
        _fmt_run(par.add_run(new_text))
        return
    runs[0].text = new_text
    for r in runs[1:]:
        r.text = ""


# ---------------------------------------------------------------- content
def build(doc, anchor, W):
    """W = list bề rộng cột cho từng bảng."""
    P = lambda t, **k: add_para(doc, anchor, t, **k)
    H2 = lambda t: add_para(doc, anchor, t, style="Heading 2")
    H3 = lambda t: add_para(doc, anchor, t, style="Heading 3")
    T = lambda rows, w: add_table(doc, anchor, rows, w)

    H2("4.10. Comparison with Established Detection Methods")

    P("Every experiment reported so far compares one image-based configuration against "
      "another. That design answers which settings work best inside the proposed approach, "
      "but it cannot show whether the approach itself is competitive. This section addresses "
      "that gap by comparing the image-based detector against two established methods that "
      "represent the two dominant alternatives in practice: a signature scanner and a "
      "feature-engineering model.")

    H3("4.10.1 Why a Public Benchmark Could Not Be Used")

    P("The obvious way to position this work would be to run it on a public benchmark. The "
      "standard benchmark for static Windows malware detection is EMBER. The name refers to "
      "three separate things: a dataset of 1.1 million samples, a feature extractor that "
      "produces 2,381 numeric features from a PE file, and a LightGBM model trained on those "
      "features. A comparison against the published EMBER score would require running the "
      "image pipeline on the EMBER dataset.")

    P("This is not possible. For legal reasons EMBER distributes only the extracted feature "
      "vectors and file hashes, not the executable files themselves. The pipeline in this "
      "thesis begins by reading the raw byte sequence of a PE file, so without the original "
      "binaries it cannot produce a single image. The same restriction applies to the other "
      "widely cited feature datasets, including BODMAS and SOREL-20M.")

    P("The comparison was therefore inverted. Instead of moving this project's data to the "
      "benchmark, the benchmark's method was reimplemented and applied to this project's "
      "data. All three methods were then evaluated on exactly the same test set, "
      "split_clean_test.csv, containing 2,163 samples (1,256 malware and 907 benign). "
      "Identical data for every method makes the comparison fair, even though the absolute "
      "numbers cannot be compared against published EMBER results.")

    H3("4.10.2 The Two Comparison Methods")

    P("ClamAV was selected as the signature-based reference. It is the most widely deployed "
      "open-source antivirus engine, and it represents the detection method that dominated "
      "the industry before machine learning. Its signature database was updated immediately "
      "before the scan. ClamAV returns only a binary verdict and no probability score, so no "
      "ROC-AUC can be computed for it.")

    P("The second method reimplements the EMBER feature extractor and trains a LightGBM "
      "model on the result. The reimplementation produces 1,273 features rather than the "
      "2,381 of the original, and uses the pefile library rather than LIEF. The reduction "
      "comes from using smaller hash tables for the import and export features. The feature "
      "groups are the same as in the original design: a byte-value histogram, a byte-entropy "
      "histogram, printable-string statistics, general file properties, PE header fields, "
      "section properties, imported and exported functions, and data directory sizes. Because "
      "this is a reduced reimplementation, its results should be read as representative of "
      "the feature-engineering approach rather than as a reproduction of EMBER itself.")

    P("Both methods were given the same treatment as the image models. The LightGBM decision "
      "threshold was selected on the validation split and then applied unchanged to the test "
      "split, so no information from the test set influenced the threshold.")

    H3("4.10.3 Results on the Internal Test Set")

    P("Table 4.16. Detection performance of all three methods on the internal test set "
      "(2,163 samples)")

    T([["Method", "Precision", "Recall", "F1", "ROC-AUC"],
       ["ClamAV (signature)", "1.0000", "0.7150", "0.8338", "—"],
       ["EMBER-style + LightGBM", "0.9921", "0.9936", "0.9928", "0.9996"],
       ["3-channel image (delivered model)", "0.9833", "0.9849", "0.9841", "0.9947"]], W[0])

    P("The image row is the exact DenseNet121 checkpoint (seed 42) delivered for deployment, "
      "so that the internal and external figures describe the same model. For reference, the "
      "three-seed means on the same test split are DenseNet121 0.9815 ± 0.0018, ResNet50 "
      "0.9779 ± 0.0012 and VGG16 0.9742 ± 0.0013.", italic=True)

    P("Three results stand out. First, the feature-based model is the most accurate on this "
      "test set. Its F1 of 0.9928 exceeds the image model by 0.87 points, and that gap is "
      "far larger than the variation between seeds, so it is a real difference rather than "
      "noise. This is consistent with the published literature, where hand-designed PE "
      "features combined with gradient boosting remain very strong for static detection.")

    P("Second, ClamAV misses 28.5% of the malware in the test set, or 358 of 1,256 samples. "
      "This is the clearest evidence in the thesis for why machine learning is needed at all. "
      "A signature scanner can only detect what has already been analysed and catalogued, and "
      "more than a quarter of this test set had no matching signature.")

    P("Third, the perfect precision of ClamAV requires an explanation, because it appears to "
      "be an advantage and is not one. The benign portion of the dataset consists of Windows "
      "system files and widely distributed application software. No antivirus vendor produces "
      "false alarms on such files, because doing so would break customer systems. With a "
      "benign set of this composition, every method achieves very high specificity, and the "
      "differences between methods appear almost entirely in recall. A benign set containing "
      "rare, packed, or custom-built legitimate software would produce a much less flattering "
      "precision figure for all three methods.")

    P("One argument that might be expected in favour of the image approach can be dismissed "
      "on the evidence. It is sometimes claimed that byte-image methods are more robust "
      "because they do not need to parse PE structure. In this test set only 3 of 2,163 "
      "samples failed to parse, which is 0.14%. That advantage is real in principle but "
      "negligible in practice here, and it is not used as a claim in this thesis.")

    H3("4.10.4 What the Feature-Based Model Actually Depends On")

    P("To understand where the accuracy of the LightGBM model comes from, it was retrained "
      "several times with different feature groups removed. Two groups are of particular "
      "interest. Content features are computed directly from the byte sequence and consist of "
      "the byte-value histogram, the byte-entropy histogram and the printable-string "
      "statistics, giving 532 features in total. Header features are read from the parsed PE "
      "structure and consist of the PE header fields and the data directory sizes, giving 92 "
      "features in total. The remaining features describe sections, imports and exports.")

    P("Table 4.17. Effect of removing feature groups from the LightGBM baseline")

    T([["Feature set", "Dimensions", "F1"],
       ["Full", "1,273", "0.9928"],
       ["Without header and data directories", "1,181", "0.9877"],
       ["Content features only", "532", "0.9849"],
       ["Header and data directories only", "92", "0.9924"]], W[1])

    P("The informative result is the last row. Ninety-two features, describing only the PE "
      "header and the sizes of the data directories, reach an F1 of 0.9924, which is within "
      "0.0004 of the full 1,273-feature model. Almost all of the accuracy of the "
      "feature-based method is therefore available from a small set of structural "
      "declarations near the start of the file, rather than from the byte content. Removing "
      "those 92 features costs only 0.0051, which shows that the remaining features can "
      "compensate for most of the loss; the two sources of information overlap heavily.")

    P("This observation matters for interpreting the external validation in the next "
      "subsection, because the header fields and data directory entries are exactly what "
      "packing software rewrites.")

    H3("4.10.5 Validation on an External Repository")

    P("A test set drawn from the same collection as the training data shares its "
      "characteristics: the same repositories, the same collection period, a similar mix of "
      "malware types, and a similar proportion of packed files. Strong results on such a set "
      "show that a model has learned a general rule rather than memorised individual files, "
      "but they cannot show how the model behaves on data that differs in composition.")

    P("To test that, an additional evaluation set was collected from URLhaus, a repository "
      "that was not used at any stage of this project. URLhaus collects payloads "
      "automatically from URLs that are actively distributing malware, which is a different "
      "collection mechanism from MalwareBazaar, where researchers submit samples manually. "
      "Collection took place on 17 and 18 August 2026, after all training was complete, and "
      "produced 84 PE files. Every SHA-256 hash was checked against the 26,243 hashes already "
      "in the project, and none matched. One qualification must be stated: URLhaus and "
      "MalwareBazaar are operated by the same organisation, abuse.ch, so this is a different "
      "repository with a different collection mechanism rather than a fully independent "
      "source.")

    P("The set contains only malware, because URLhaus does not distribute benign files. Only "
      "recall can therefore be measured; precision, specificity and ROC-AUC cannot. Recall is "
      "the appropriate measure here in any case, since the question is how much real malware "
      "each method fails to detect. All three methods were run on the same 84 files, using "
      "the DenseNet121 detection model exactly as delivered, with no retraining and no "
      "threshold adjustment.")

    P("Table 4.18. Recall on the external URLhaus set (84 malware samples), by malware family")

    T([["Family (samples)", "ClamAV", "LightGBM", "3-channel image"],
       ["Unlabelled (41)", "2/41", "36/41", "37/41"],
       ["CoinMiner (23)", "16/23", "23/23", "23/23"],
       ["ConnectWise (15)", "0/15", "0/15", "6/15"],
       ["Five single-sample families (5)", "0/5", "5/5", "5/5"],
       ["Overall recall", "0.214", "0.762", "0.845"],
       ["Recall on internal test set", "0.715", "0.994", "0.985"],
       ["Change", "−50.1 pts", "−23.2 pts", "−14.0 pts"],
       ["Overall, excluding ConnectWise", "0.261", "0.928", "0.942"]], W[2])

    P("The ranking observed on the internal test set is reversed. On internal data the "
      "feature-based model was the most accurate; on external data it falls behind the image "
      "model. Before drawing any conclusion from that reversal, two points must be recorded.")

    P("The collapse of ClamAV is the largest single effect in the table. Its recall falls "
      "from 0.715 to 0.214, a loss of just over 50 points. The cause is signature lag. The "
      "internal test set contains malware that has been in circulation long enough for "
      "signatures to be written and distributed, whereas the URLhaus samples were being "
      "distributed at the time of collection and mostly had no signature yet. This is a "
      "stronger demonstration of the limits of signature detection than the 28.5% miss rate "
      "measured on internal data.")

    P("Both machine-learning methods also lose substantial accuracy. This is the more "
      "important finding for the thesis as a whole: the internal test figures of 0.98 to 0.99 "
      "overstate what either method would achieve against currently circulating malware. Any "
      "reported accuracy on a test set drawn from the same collection as the training data "
      "should be read as an upper bound rather than as an expected operational figure.")

    H3("4.10.6 Why Every Method Loses Accuracy on External Data")

    P("The two evaluation sets differ measurably in how heavily their files are packed. "
      "Packing compresses or encrypts the real program and wraps it in a small loader, which "
      "raises the randomness of the byte sequence. Shannon entropy above 7 bits per byte "
      "indicates that the bytes are close to random, which is characteristic of compressed or "
      "encrypted content.")

    P("Table 4.19. Entropy of the byte sequence across the evaluation sets")

    T([["Sample set", "Mean entropy (bits)", "Share above 7 bits"],
       ["Benign, training data", "5.42", "1%"],
       ["Malware, training data", "6.16", "25%"],
       ["URLhaus, external", "6.69", "67%"],
       ["URLhaus, detected by the model", "6.90", "77%"],
       ["URLhaus, missed by the model", "5.56", "8%"]], W[3])

    P("Two-thirds of the external samples are packed, against a quarter of the malware in the "
      "training data. This explains the two loss figures in different ways.")

    P("The feature-based model loses more because packing rewrites precisely the information "
      "it relies on most. Subsection 4.10.4 showed that the 92 header and data directory "
      "features alone reproduce almost the full accuracy of that model. A packer replaces the "
      "original program with a compressed block and builds a minimal PE wrapper around it: "
      "the entry point moves into the unpacking stub, section names and declared sizes no "
      "longer describe the real program, and the import table shrinks to the few functions "
      "the stub needs in order to load the rest at run time. These features are not merely "
      "altered, they take values the model rarely encountered during training. A "
      "gradient-boosted tree partitions the feature space it saw during training and cannot "
      "extrapolate beyond it, so for such inputs it falls back to whichever leaf is nearest.")

    P("The image-based model loses less because it reads the raw byte sequence. A compressed "
      "block is still a sequence of bytes and still produces visible texture, and the entropy "
      "channel encodes the presence of packing directly. The information changes form rather "
      "than disappearing.")

    P("The same table also indicates a limitation that must be stated openly. Among the "
      "external samples the model detected, 77% have entropy above 7 bits; among those it "
      "missed, only 8% do. In the training data, entropy above 7 bits occurs in 25% of malware "
      "but in only 1% of benign files. This is a strong correlation that the model may have "
      "learned as a shortcut, and it implies a risk of false alarms on legitimate software "
      "that is packed, such as installers or commercially protected applications. Because the "
      "external set contains no benign files, this risk could not be measured. Two follow-up "
      "tests would settle the question: evaluating the external set with the gray1 "
      "configuration, which has no entropy channel, and measuring the false-alarm rate on a "
      "set of deliberately packed benign files.")

    H3("4.10.7 The ConnectWise Group")

    P("Fifteen of the 84 external samples are ConnectWise ScreenConnect, a commercial remote "
      "administration product. All three methods perform poorly on this group, and the "
      "difference between the two machine-learning methods comes entirely from it. Excluding "
      "the group, the image model detects 65 of 69 and the feature-based model 64 of 69, "
      "which is effectively a tie.")

    P("The status of these files requires precision. ScreenConnect is legitimate, legally "
      "distributed, code-signed software. However, the attacker does modify the file: a "
      "technique known as Authenticode stuffing inserts configuration data, including the "
      "address of the attacker's relay server, into a region of the signature structure that "
      "can be changed without invalidating the signature. The file therefore remains validly "
      "signed by ConnectWise while being configured to serve the attacker. The malware label "
      "is justified, and these samples should not be discarded as mislabelled.")

    P("What makes them undetectable by static analysis is the size of the difference. The "
      "inserted configuration amounts to a few hundred bytes inside a file of 312 KB to "
      "5.6 MB. After the byte sequence is wrapped to a width of 448 and resized to 224 by 224 "
      "pixels, that region occupies less than one pixel row. The distinguishing signal exists "
      "but lies below the resolution of the representation. This is a limit of the method, "
      "not an error in the labels.")

    P("The six samples the image model does detect do not contradict this. Those six have "
      "entropy above 7 bits, indicating they were repacked after modification, while the nine "
      "it misses are unpacked and have entropy near 5.3. The separation is exact at the 7-bit "
      "boundary. The model is not recognising the malicious configuration; it is responding "
      "to the presence of packing, which is consistent with the concern raised in subsection "
      "4.10.6.")

    H3("4.10.8 Sample Independence in the External Set")

    P("The 84 external samples do not represent 84 independent programs. Grouping samples "
      "whose images have a cosine similarity above 0.999 and whose file sizes differ by less "
      "than 5% reduces the set to 50 distinct programs. The largest group contains 16 "
      "CoinMiner samples, and eight ConnectWise samples differ from one another by as little "
      "as 8 bytes, which is enough to give each a different SHA-256 hash and therefore to "
      "escape hash-based deduplication.")

    P("This has one favourable and one unfavourable implication. Favourably, the model's "
      "decision is consistent within every group without exception: 16 of 16, 6 of 6, 8 of 8, "
      "0 of 8. Changing a few dozen configuration bytes does not change the verdict, which is "
      "the behaviour required against malware families that generate large numbers of minor "
      "variants specifically to defeat signature matching. Unfavourably, errors are equally "
      "correlated, so the effective sample size for a confidence interval is 50 rather than "
      "84. Measured per distinct program rather than per sample, recall is 44 of 50, or 0.880.")

    P("For the same reason, the observation that both machine-learning methods detect all 23 "
      "CoinMiner samples should be reported carefully. CoinMiner is a cryptocurrency miner, a "
      "category entirely absent from the training data, so detecting it indicates some "
      "generalisation beyond the families seen during training. However, those 23 samples "
      "represent only 3 distinct programs, and the feature-based model achieves the same "
      "result, so this is not an advantage specific to the image representation.")

    H3("4.10.9 What the Comparison Establishes")

    P("On the internal test set, the feature-engineering approach is more accurate than the "
      "image-based approach by 0.87 F1 points, and both are far more accurate than signature "
      "scanning. On external data collected after training from a different repository, all "
      "three methods lose accuracy: signature scanning loses about 50 points, the "
      "feature-based model about 23, and the image-based model about 13. The two "
      "machine-learning methods are statistically indistinguishable on the external set once "
      "the ConnectWise group, which none of them can address, is excluded.")

    P("The defensible conclusion is therefore not that one representation generalises better "
      "than the other. It is that accuracy measured on a test set drawn from the same "
      "collection as the training data substantially overstates operational performance for "
      "every method examined, and that the size of the overstatement depends on how much the "
      "method relies on parsed PE structure, which packing removes. The advantages that "
      "remain specific to the image-based approach are that it requires no hand-designed "
      "features and no PE parsing, and that it degrades less under the distribution shift "
      "observed here.")

    P("These conclusions rest on 50 distinct external programs from a single repository "
      "collected over two days, which is a small basis. They should be treated as an "
      "indication supported by evidence rather than as a settled result. Section 6.2 "
      "identifies the extensions needed to establish them firmly.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    ap.add_argument("--toc-dirty", action="store_true",
                    help="Đặt cờ để Word tự cập nhật mục lục khi mở "
                         "(kèm hộp thoại hỏi mỗi lần mở — mặc định TẮT).")
    args = ap.parse_args()

    doc = Document(args.src)

    sec = doc.sections[0]
    usable = sec.page_width - sec.left_margin - sec.right_margin
    from docx.shared import Emu

    def cols(fracs):
        return [Emu(int(usable * f)) for f in fracs]

    W = [cols([0.32, 0.17, 0.17, 0.17, 0.17]),       # 4.16
         cols([0.46, 0.27, 0.27]),                    # 4.17
         cols([0.37, 0.21, 0.21, 0.21]),              # 4.18
         cols([0.44, 0.28, 0.28])]                    # 4.19

    anchor = find_par(doc, "4.10. Summary of Results")
    if anchor is None:
        raise SystemExit("Không tìm thấy mục '4.10. Summary of Results'.")

    build(doc, anchor, W)

    # --- đánh số lại mục cũ ---
    retext(anchor, "4.11. Summary of Results")
    old_tbl = find_par(doc, "Table 4.16. Summary of the best result")
    if old_tbl is not None:
        retext(old_tbl, "Table 4.20. Summary of the best result for each task")
        print("  đã đổi Table 4.16 -> 4.20")

    # --- cập nhật §5.4.8 vì nội dung cũ nay đã sai ---
    paras = doc.paragraphs
    idx = next((i for i, p in enumerate(paras)
                if p.text.strip().startswith("5.4.8. Scope of Comparison")), None)
    if idx is not None:
        body = next((p for p in paras[idx + 1:] if p.text.strip()), None)
    else:
        body = None
    if body is not None:
        retext(body,
               "The comparison in Section 4.10 covers two established alternatives: a "
               "signature scanner (ClamAV) and a reimplementation of the EMBER feature "
               "extractor combined with LightGBM. It does not cover dynamic sandbox "
               "analysis, nor the published EMBER model itself, since the EMBER dataset "
               "does not distribute the raw binaries this pipeline requires. The "
               "feature-based baseline is a reduced reimplementation using 1,273 of the "
               "original 2,381 features, so it represents the feature-engineering approach "
               "rather than reproducing EMBER exactly. The external validation rests on 50 "
               "distinct programs from a single repository collected over two days, and "
               "contains no benign samples, so precision outside the training distribution "
               "was not measured.")
        print("  đã cập nhật §5.4.8")

    fix_heading_styles(doc)

    # Mặc định KHÔNG đặt cờ dirty: cờ này khiến Word hiện hộp thoại hỏi cập nhật
    # trường mỗi lần mở, gây phiền khi chia sẻ file cho người khác.
    # Cập nhật mục lục một lần bằng tay (Ctrl+A, F9) rồi lưu là xong vĩnh viễn.
    if args.toc_dirty:
        if mark_toc_dirty(doc):
            print("  đã đánh dấu mục lục -> Word sẽ hỏi cập nhật khi mở")
    else:
        print("  mục lục: KHÔNG đặt cờ tự cập nhật (tránh hộp thoại lặp lại)")
        print("           -> mở Word, Ctrl+A, F9, chọn 'Update entire table', rồi Ctrl+S")

    doc.save(args.dst)
    print(f"\n✓ Đã lưu: {args.dst}")


if __name__ == "__main__":
    main()
