"""
apply_review_fixes.py — Áp dụng bản kiểm tra văn phong `kiem_tra_van_phong_AI_rev15.md`.

Theo đúng thứ tự ưu tiên của bản kiểm tra:
  1. Xóa đoạn hướng dẫn template còn sót ở đầu Chương 4  (nghiêm trọng nhất)
  2. Đổi tiêu đề 5.1; sửa tham chiếu sai nghĩa (Table 3.7, Table 3.9, §3.4)
  3. Thống nhất chính tả Anh-Anh + thống nhất một ký tự gạch ngang
  4. Chuyển bullet "Nhãn In Đậm:" ở §1.4, §2.2, §2.3, §3.4 thành đoạn văn
  5. Thay thuật ngữ khoa trương ở §3.3.2, §3.4, mở đầu Chương 6
  6. Giảm điệp khúc "honest" và bớt "rather than"

Ghi chú về dấu gạch: bản kiểm tra yêu cầu chọn MỘT ký tự. Script chọn **en-dash có
khoảng trắng ( – )** vì nó xử lý được cả hai vấn đề cùng lúc: xoá hết em-dash (dấu hiệu
văn AI) và gom mọi cách dùng lẫn lộn (— / - ) về một chuẩn.

Usage:
    python scripts/apply_review_fixes.py --in  "reports/Thesis Report SU26IA09_rev15.docx" \\
                                         --out "reports/Thesis Report SU26IA09_rev16.docx"
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document

EN = "–"       # – en-dash
EM = "—"       # — em-dash

# ---------------------------------------------------------------- 2. tham chiếu sai
REF_FIXES = [
    ("All runs share the training configuration given in Table 3.7: AdamW,",
     "All runs share the same training configuration: AdamW,"),
    ("using the four scoring methods of Table 3.9.",
     "using the four scoring methods listed in Table 4.14."),
    ("split the data with a grouped, leakage-free strategy (§3.4).",
     "split the data with a grouped, leakage-free strategy."),
]

# ---------------------------------------------------------------- 5. thuật ngữ khoa trương
GRANDIOSE = [
    ("co-aligned, 3-channel composite spatial tensor",
     "three-channel image whose channels are aligned pixel by pixel"),
    ("Channel 1: Grayscale Native Structural Texture:",
     "Channel 1, raw bytes as grayscale:"),
    ("Channel 2: Local Shannon Entropy Vector:",
     "Channel 2, local Shannon entropy:"),
    ("Channel 3: Printable ASCII Density Profile:",
     "Channel 3, printable-ASCII ratio:"),
    ("necessitates substantial hardware assets", "requires significant GPU memory"),
    ("maximum file ingestion ceiling", "30 MB size cap"),
    ("This chapter synthesizes the overarching conclusions drawn from the entire "
     "research process, evaluates the degree to which the stated objectives were "
     "achieved, and asserts the core value of the",
     "This chapter summarises the main conclusions, reviews how far the stated "
     "objectives were met, and sets out the contribution of the"),
    ("a comprehensive extended research roadmap to respond to an ever-evolving "
     "cybersecurity landscape", "directions for future work"),
]

# ---------------------------------------------------------------- 6. "honest"
HONEST = [
    ("delivers an honest negative result regarding the boundaries",
     "reports a negative result about the boundaries"),
    ("The honest interpretation is that", "A more defensible reading is that"),
    ("This is an honest boundary of the static image approach",
     "This is a real boundary of the static image approach"),
    ("But the effect is small, and honesty requires noting that the difference",
     "But the effect is small: the difference"),
    ("so the honest conclusion is that", "so the defensible conclusion is that"),
    ("suggests the honest number will be lower", "suggests the true number will be lower"),
]

# ---------------------------------------------------------------- 6. "rather than"
RATHER = [
    ("a controlled ablation study rather than a single baseline comparison",
     "a controlled ablation study, not a single baseline comparison"),
    ("repository-specific artifacts rather than genuine malicious characteristics",
     "repository-specific artifacts instead of genuine malicious characteristics"),
    ("must be explicitly measured rather than assumed away",
     "must be measured, not assumed away"),
    ("to flag unfamiliar samples rather than mislabeling them",
     "to flag unfamiliar samples instead of mislabelling them"),
    ("have been selected by convention rather than empirical evidence",
     "have been selected by convention, not from empirical evidence"),
    ("rigorous measurements and statistical tests rather than intuition",
     "rigorous measurement and statistical testing, not intuition"),
    ("byte-wrapping widths) rather than relying on heuristic conventions",
     "byte-wrapping widths) instead of heuristic conventions"),
    ("inferred statically from visual patterns rather than active runtime monitoring",
     "inferred statically from visual patterns, not from runtime monitoring"),
    ("AVClass2, and ClarAVy, rather than manual reverse-engineering ground truth",
     "AVClass2, and ClarAVy, not on manual reverse-engineering ground truth"),
    ("as separate feature vectors rather than spatially aligned channels",
     "as separate feature vectors instead of spatially aligned channels"),
    ("pre-extracted numerical features rather than the raw binary byte streams",
     "pre-extracted numerical features instead of the raw binary byte streams"),
    ("a fixed wrapping width rather than a variable width proportional to file size",
     "a fixed wrapping width instead of one proportional to file size"),
    ("sandbox metadata rather than manual expert reverse-engineering audits",
     "sandbox metadata instead of manual expert reverse-engineering audits"),
    ("This is reported as a limitation rather than presented as a solved problem",
     "This is reported as a limitation, not presented as a solved problem"),
    ("into real sub-families rather than keep it as one class",
     "into real sub-families instead of keeping it as one class"),
    ("produces 1,273 features rather than the 2,381 of the original",
     "produces 1,273 features instead of the 2,381 of the original"),
    ("uses the pefile library rather than LIEF",
     "uses the pefile library instead of LIEF"),
    ("of the feature-engineering approach rather than as a reproduction of EMBER itself",
     "of the feature-engineering approach and not as a reproduction of EMBER itself"),
]

# ---------------------------------------------------------------- 4. bullet -> văn xuôi
# (chuỗi mở đầu cũ, đoạn văn mới trọn vẹn)
BULLETS = [
    # ---- §1.4 Academic Significance
    ("Novel Multi-Channel Byte Representation: It introduces",
     "The first contribution is the three-channel byte-image feature space itself, built "
     "entirely from a single one-dimensional byte stream. Benchmarking it against both a "
     "standard grayscale baseline and a duplicated-grayscale baseline inside a controlled "
     "ablation grid separates genuine information gain from the mere act of reshaping the "
     "input to fit a pre-trained network."),
    ("Methodological Focus on Label Integrity: Rather than assuming",
     "The second treats label quality as part of the method instead of an assumption. "
     "Re-checking all 27,340 raw samples against VirusTotal identified and corrected 2,447 "
     "mislabelled files, and showing how that cleaning changes the experimental outcome "
     "gives later work in static malware analysis a concrete reference point."),
    ("Empirical Exposure of Data Source Bias: Instead of masking",
     "The third measures data source bias openly by reporting per-source accuracy. A "
     "persistent drop on samples from the RAT collection survives even after label "
     "cleaning, and that negative result marks a real boundary of static byte-image "
     "features."),
    ("Statistical Rigor in Design Decisions: All architectural",
     "The fourth is that architectural and parametric choices rest on statistical "
     "evidence: three fixed random seeds, results as mean plus or minus standard "
     "deviation, and paired t-tests for input resolution and byte-wrapping width."),
    # ---- §1.4 Practical Significance
    ("Lightweight and Efficient Deployment: Inference executes",
     "Inference runs in tens of milliseconds on a single consumer GPU. The best model, "
     "DenseNet121, holds roughly 7 million parameters, so high-throughput file screening "
     "is feasible on modest hardware."),
    ("Actionable Security Operations Tooling: The integrated web dashboard converts",
     "The web dashboard turns those outputs into something an analyst can act on. Besides "
     "the detection verdict and its probability, it returns a family prediction, "
     "multi-label behaviour tags, and a Grad-CAM heat map showing which byte regions drove "
     "the decision."),
    ("Adaptable Decision Thresholds: The dashboard incorporates",
     "The dashboard also lets SOC teams tune the decision threshold, trading fewer missed "
     "detections against more false alarms as the situation demands."),
    # ---- §2.2 Research gaps
    ("Representation Stagnation: Most studies rely",
     "The first gap is representational. Most studies still use a single grayscale channel, "
     "or duplicate one grayscale channel three times to satisfy the input shape of a "
     "pre-trained network, which changes dimensions without adding information. Byte "
     "entropy and printable-string statistics are well-established static features, but "
     "they are usually handled as separate feature vectors instead of spatially aligned "
     "channels of one image, and their individual contributions are seldom isolated by "
     "ablation."),
    ("Unvalidated Image Geometry: Wrapping width",
     "The second concerns geometry. Wrapping width and input resolution shape the byte "
     "texture and set the computational cost, yet both are usually chosen by convention "
     "and almost never validated empirically."),
    ("Unverified Dataset and Label Integrity: Benchmark datasets",
     "The third concerns data. The benchmark datasets in common use cannot support binary "
     "detection at all; self-collected datasets are rarely re-verified against an "
     "independent source; and per-source accuracy, the most direct way to detect data "
     "source bias, is almost never reported."),
    ("The Closed-Set Assumption: Malware family classifiers",
     "The fourth is the closed-set assumption. Family classifiers are evaluated only on "
     "families seen during training, so what the model does when it meets a genuinely new "
     "family, and how confident it is while doing it, goes unmeasured."),
    # ---- §2.3 Contributions
    ("Aligned Multi-Channel Binary Representation: The study proposes",
     "The study proposes a three-channel composite representation in which all three "
     "channels come from one byte stream and stay spatially aligned: raw byte values "
     "(Channel 1), local Shannon entropy over non-overlapping 256-byte blocks (Channel 2), "
     "and the printable-ASCII ratio over the same blocks (Channel 3). Computing entropy "
     "and text density over one-dimensional byte windows preserves sequential context and "
     "avoids the distortion that appears when the same statistics are taken over a "
     "two-dimensional image grid."),
    ("Systematic Information Gain Ablation: It quantifies",
     "It then quantifies what each channel contributes, through a controlled grid of five "
     "channel configurations across three input resolutions and three fixed seeds. The "
     "grid deliberately includes a duplicated-grayscale baseline so that information gain "
     "can be told apart from a simple change of input shape."),
    ("Methodological Label Cleaning and Re-verification: It establishes",
     "Label quality is treated as an explicit part of the method. Re-verifying all 27,340 "
     "collected samples against VirusTotal reclassified 2,447 mislabelled malware samples "
     "as benign and removed 1,099 ambiguous files, and every experiment was then re-run on "
     "the cleaned dataset."),
    ("Transparent Data Source Bias Measurement: It explicitly measures",
     "Data source bias is measured and reported rather than left implicit: per-source "
     "accuracy accompanies every run, including the finding that the gap on the RAT "
     "collection persists after label cleaning."),
    ("Statistical Parametric Validation: It statistically validates",
     "The two geometric parameters, input resolution and byte-wrapping width, are validated "
     "with paired t-tests across seeds instead of being fixed by convention."),
    ("Extension to Multi-Task and Open-Set Recognition: It extends",
     "The same representation is carried beyond binary detection into 16-class family "
     "classification and multi-label behaviour prediction, and distance-based open-set "
     "recognition is added to the family classifier so that unfamiliar families can be "
     "flagged without retraining."),
    ("Deployable Explainable AI Dashboard: It delivers",
     "Finally, a working web dashboard runs the whole pipeline on an uploaded executable "
     "and returns detection probabilities, family and behaviour predictions, and Grad-CAM "
     "heat maps for operational decision support."),
    # ---- §3.4 Limitations of the Methodology
    ("Exclusion of Dynamic Runtime Context: The methodology relies",
     "The methodology is static throughout: it converts the byte footprint of a PE file "
     "into an image and never executes it. Anything visible only at runtime therefore lies "
     "outside its reach."),
    ("Sensitivity to Advanced Structural Obfuscation: While the local Shannon entropy",
     "The entropy and ASCII channels make packed and encrypted regions visible, but they "
     "do not undo the packing. A heavily obfuscated sample is still read through its "
     "wrapper."),
    ("Dependence on Silver-Standard Taxonomy: The ground-truth labels",
     "Ground-truth labels for the family and behaviour tasks come from automated "
     "multi-engine consensus, not from manual reverse engineering, so they are a silver "
     "standard and carry the residual error of the engines behind them."),
    ("Computational Resource and Ingest Boundaries: Processing large volumes",
     "Training at the larger resolutions requires significant GPU memory, and a 30 MB size "
     "cap applies to every ingested file, so the very largest binaries are truncated."),
]

# ---------------------------------------------------------------- 3. chính tả Anh-Anh
SPELL = [
    (r"\bbehavior\b", "behaviour"), (r"\bBehavior\b", "Behaviour"),
    (r"\bbehaviors\b", "behaviours"), (r"\bBehaviors\b", "Behaviours"),
    (r"\bbehavioral\b", "behavioural"), (r"\bBehavioral\b", "Behavioural"),
    (r"\blabeled\b", "labelled"), (r"\bLabeled\b", "Labelled"),
    (r"\bmislabeled\b", "mislabelled"), (r"\bmislabeling\b", "mislabelling"),
    (r"\blabeling\b", "labelling"), (r"\bLabeling\b", "Labelling"),
    (r"\brigor\b", "rigour"), (r"\bRigor\b", "Rigour"),
    (r"\borganization\b", "organisation"), (r"\borganizations\b", "organisations"),
    (r"\bnormalization\b", "normalisation"), (r"\bNormalization\b", "Normalisation"),
    (r"\bgeneralize\b", "generalise"), (r"\bgeneralizes\b", "generalises"),
    (r"\bemphasize\b", "emphasise"), (r"\butilized\b", "used"),
    (r"\butilizing\b", "using"), (r"\bartifacts\b", "artefacts"),
    (r"\bartifact\b", "artefact"), (r"\bsynthesizes\b", "synthesises"),
]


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


def apply_pairs(doc, pairs, label) -> int:
    n = 0
    for old, new in pairs:
        for p in doc.paragraphs:
            if replace_in_par(p, old, new):
                n += 1
                break
    print(f"  [{label}] {n}/{len(pairs)}")
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    args = ap.parse_args()

    doc = Document(args.src)
    ps = doc.paragraphs

    # --- 1. xoá đoạn template sót ---
    killed = 0
    for p in list(ps):
        if p.text.strip().startswith("Provide a concise and precise description of the "
                                     "experimental results"):
            p._p.getparent().remove(p._p)
            killed += 1
    print(f"  [1 template] xoá {killed} đoạn")

    # --- 2. tiêu đề 5.1 + tham chiếu sai ---
    for p in doc.paragraphs:
        if p.text.strip().startswith("5.1 Restate the Research Problem"):
            replace_in_par(p, "5.1 Restate the Research Problem or Objectives",
                           "5.1 The Research Problem in Brief")
            print("  [2 heading] 5.1 đã đổi tên")
            break
    apply_pairs(doc, REF_FIXES, "2 tham chiếu")

    # --- 4. bullet -> văn xuôi (làm TRƯỚC phần chính tả) ---
    nb = 0
    for old, new in BULLETS:
        for p in doc.paragraphs:
            if p.text.strip().startswith(old):
                for r in p.runs:
                    r.text = ""
                p.runs[0].text = new
                for r in p.runs:                 # bỏ in đậm của nhãn cũ
                    r.bold = None
                nb += 1
                break
    print(f"  [4 bullet] {nb}/{len(BULLETS)} chuyển thành văn xuôi")

    apply_pairs(doc, GRANDIOSE, "5 thuật ngữ")
    apply_pairs(doc, HONEST, "6 honest")
    apply_pairs(doc, RATHER, "6 rather than")

    # --- 3. chính tả + dấu gạch (bỏ qua mục REFERENCES) ---
    ref_i = next((i for i, p in enumerate(doc.paragraphs)
                  if p.text.strip() == "REFERENCES"), len(doc.paragraphs))
    ns, nd = 0, 0
    for p in doc.paragraphs[:ref_i]:
        for r in p.runs:
            if not r.text:
                continue
            t0 = r.text
            for pat, rep in SPELL:
                r.text = re.sub(pat, rep, r.text)
            if r.text != t0:
                ns += 1
            t1 = r.text
            r.text = r.text.replace(f" {EM} ", f" {EN} ").replace(EM, EN)
            r.text = re.sub(r"(?<=\w) - (?=\w)", f" {EN} ", r.text)
            if r.text != t1:
                nd += 1
    print(f"  [3 chính tả] {ns} run · [3 gạch ngang] {nd} run")

    doc.save(args.dst)

    # --- kiểm tra lại ---
    d2 = Document(args.dst)
    full = " ".join(p.text for p in d2.paragraphs)
    print("\n=== SAU KHI SỬA ===")
    for w in ["Provide a concise", "Table 3.7", "Table 3.9", "behavior", "labeled",
              "rigor ", "ever-evolving"]:
        print(f"  {w:20s} còn {full.count(w)}")
    print(f"  {'honest':20s} còn {len(re.findall('[Hh]onest', full))}")
    print(f"  {'rather than':20s} còn {full.count('rather than')}")
    print(f"  {'em-dash —':20s} còn {full.count(EM)}")
    print(f"  {'en-dash –':20s} có {full.count(EN)}")
    print(f"\n✓ Đã lưu: {args.dst}")


if __name__ == "__main__":
    main()
