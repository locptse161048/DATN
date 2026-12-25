"""
destyle_ai_prose.py — Giảm mật độ dấu hiệu văn phong AI ở những mục bị chấm cao nhất.

Nguyên tắc: SỬA BỀ MẶT, không đổi nội dung, không đổi số liệu, không đổi lập luận.
Chỉ phá ba mẫu câu mà `ai_style_audit.py` chỉ ra là dày nhất:

  1. Chuỗi trạng ngữ dẫn dắt Moreover -> Furthermore -> Additionally (§1.5.2)
  2. Liệt kê bộ ba dồn dập (ACKNOWLEDGEMENT, §1.1)
  3. Gạch dài (—) dùng thay dấu phẩy/hai chấm (§4.1 và rải rác chương 4)

NHÂN TIỆN sửa một mâu thuẫn nội dung: §1.5.2 đang viết "model performance is benchmarked
strictly within the image-based deep learning paradigm rather than against ... traditional
feature-engineering baselines" — câu này SAI sau khi thêm mục 4.10 (đã so với ClamAV và
EMBER-style LightGBM). Cùng loại lỗi với §5.4.8 đã sửa trước đó.

Usage:
    python scripts/destyle_ai_prose.py --in  "reports/Thesis Report SU26IA09_rev14.docx" \\
                                       --out "reports/Thesis Report SU26IA09_rev15.docx"
"""
from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document

# (mô tả, chuỗi cũ, chuỗi mới)
EDITS = [
    # ---------------------------------------------------- §1.5.2 chuỗi trạng ngữ
    ("1.5.2 bỏ em-dash + gạch nối lỗi",
     "Dynamic behaviors observable only at runtime—such as API call sequences, dynamic "
     "memory modifications, network traffic, and fileless in-memory execution-cannot be "
     "captured.",
     "Behaviours that appear only at runtime cannot be captured: API call sequences, "
     "memory modification during execution, network traffic, and fileless in-memory "
     "payloads."),

    ("1.5.2 bỏ 'Furthermore'",
     "Furthermore, the scope of this research is strictly confined to the Windows "
     "Portable Executable (PE) architecture.",
     "The scope is also confined to the Windows Portable Executable (PE) format."),

    ("1.5.2 bỏ 'Additionally' + em-dash",
     "Additionally, due to the absence of first_seen timestamps across the dataset, "
     "time-based temporal splitting—as recommended by the TESSERACT framework-could not "
     "be conducted to evaluate performance degradation over future malware variants.",
     "The dataset also lacks first_seen timestamps, so the time-based split recommended "
     "by the TESSERACT framework could not be applied. Degradation against future "
     "malware variants therefore remains unmeasured."),

    ("1.5.2 bỏ 'Moreover' + SỬA CÂU ĐÃ SAI sau khi thêm §4.10",
     "Moreover, model performance is benchmarked strictly within the image-based deep "
     "learning paradigm rather than against dynamic sandbox analysis or traditional "
     "feature-engineering baselines.",
     "Benchmarking covers two established alternatives, a signature scanner and a "
     "feature-engineering baseline (§4.10), but not dynamic sandbox analysis."),

    # ---------------------------------------------------- §4.1 gạch dài
    ("4.1 bỏ 2 gạch dài",
     "It then reports on two controlled experiments — the channel × resolution grid and "
     "the wrapping-width experiment — before detailing three extension tasks:",
     "It then reports on two controlled experiments (the channel × resolution grid and "
     "the wrapping-width experiment) before detailing three extension tasks:"),

    # ---------------------------------------------------- ACKNOWLEDGEMENT bộ ba
    ("ACK bộ ba 1",
     "without the continuous support, guidance, and contributions of numerous "
     "individuals and institutions.",
     "without the support and guidance of many people and institutions."),

    ("ACK bộ ba 2",
     "for his invaluable guidance, expert insights, and constructive feedback throughout "
     "the course of this research.",
     "for his guidance and his constructive feedback throughout this research."),

    ("ACK bộ ba 3",
     "providing the necessary infrastructure, facilities, and resources to conduct this "
     "study.",
     "providing the facilities and computing resources this study required."),

    ("ACK bỏ 'Additionally' + bộ ba 4",
     "Additionally, we acknowledge the open-source research community and dataset "
     "contributors in malware analysis and computer vision. Their publicly available "
     "tools, benchmarks, and datasets laid a crucial foundation for our experimental "
     "evaluation.",
     "We also thank the open-source research community and the dataset contributors in "
     "malware analysis and computer vision. Their public tools and datasets were the "
     "foundation our experimental work was built on."),

    ("ACK bộ ba 5",
     "for their unwavering support, understanding, and encouragement during the "
     "intensive stages of this capstone project.",
     "for their patience and encouragement through the demanding stages of this project."),

    # ---------------------------------------------------- §1.1 bộ ba + phân từ
    ("1.1 bộ ba kép trong một câu",
     "capable of causing severe financial losses, data breaches, and operational "
     "disruptions for individuals, enterprises, and governments.",
     "capable of causing severe financial loss, data breaches, and prolonged operational "
     "disruption to organisations of every size."),

    ("1.1 tách bộ ba về feature engineering",
     "However, feature engineering is labor-intensive, requires substantial domain "
     "expertise, and often struggles to generalize across rapidly evolving malware "
     "families.",
     "However, feature engineering is labour-intensive and requires substantial domain "
     "expertise, and the features it produces often fail to generalize as malware "
     "families evolve."),

    ("1.1 bỏ mệnh đề phân từ đuôi câu",
     "stacks them with the grayscale image into a single three-channel picture, allowing "
     "a standard ImageNet-pretrained CNN to read all three views simultaneously.",
     "stacks them with the grayscale image into a single three-channel picture, so that "
     "a standard ImageNet-pretrained CNN reads all three views at once."),

    # ---------------------------------------------------- chương 4: gạch dài
    ("4.3.4 gạch dài",
     "at a threshold of 0.19, not 0.5 — but the improvement is marginal",
     "at a threshold of 0.19 rather than 0.5, but the improvement is marginal"),

    ("4.5.2 gạch dài",
     "and +0.0004 — no consistent direction",
     "and +0.0004: no consistent direction"),

    ("4.5.3 gạch dài",
     "4× fewer GMACs — a clear win",
     "4× fewer GMACs, which is a clear win"),

    ("4.6 gạch dài (1)",
     "t = 4.93, p = 0.0387 — significant.",
     "t = 4.93, p = 0.0387, which is significant."),

    ("4.6 gạch dài (2)",
     "t = −1.47, p = 0.280 — not significant.",
     "t = −1.47, p = 0.280, which is not significant."),

    ("4.6 gạch dài (3)",
     "and 14% faster — expressed the other way round,",
     "and 14% faster; expressed the other way round,"),

    ("4.7.3 gạch dài",
     "on the same model and the same run — macro-F1 = 0.8954",
     "on the same model and the same run: macro-F1 = 0.8954"),

    ("4.8 gạch dài (1)",
     "The three architectures are again nearly indistinguishable — macro-F1 differs by "
     "0.5 percentage points.",
     "The three architectures are again nearly indistinguishable: macro-F1 differs by "
     "0.5 percentage points."),

    ("4.8 gạch dài (2)",
     "Subset accuracy is much lower than macro-F1 — about 0.69 against 0.84 — and this "
     "is expected rather than alarming.",
     "Subset accuracy is much lower than macro-F1, about 0.69 against 0.84, and this is "
     "expected rather than alarming."),
]


def replace_in_par(par, old: str, new: str) -> bool:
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    args = ap.parse_args()

    doc = Document(args.src)
    done, missed = 0, []
    for label, old, new in EDITS:
        hit = False
        for p in doc.paragraphs:
            if replace_in_par(p, old, new):
                hit = True
                break
        if hit:
            done += 1
            print(f"  ✓ {label}")
        else:
            missed.append(label)

    if missed:
        print(f"\n⚠️  Không khớp {len(missed)} chỗ (văn bản có thể đã đổi):")
        for m in missed:
            print(f"     - {m}")

    doc.save(args.dst)
    print(f"\n✓ Sửa {done}/{len(EDITS)} chỗ -> {args.dst}")


if __name__ == "__main__":
    main()
