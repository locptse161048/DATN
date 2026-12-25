"""
fix_crossrefs.py — Sửa tham chiếu chéo trỏ tới mục KHÔNG TỒN TẠI trong Thesis Report.

VẤN ĐỀ: chương 3 từng được lên khung 9 mục nhưng bản cuối chỉ còn tới 3.4. Các câu
tham chiếu §3.5–§3.9 thì chưa sửa theo, thành ra trỏ vào hư không (11 chỗ). Nội dung
mà chúng hứa hẹn vẫn còn, chỉ nằm ở chương 4 và 6.

Script tự đối chiếu mọi tham chiếu §X.Y với danh sách tiêu đề CÓ THẬT trong tài liệu,
báo cáo chỗ hỏng, rồi thay theo bảng ánh xạ bên dưới. Chạy lại sau khi sửa để xác nhận
không còn tham chiếu hỏng nào.

Usage:
    python scripts/fix_crossrefs.py --in  "reports/Thesis Report SU26IA09_rev12.docx" \\
                                    --out "reports/Thesis Report SU26IA09_rev13.docx"
    python scripts/fix_crossrefs.py --in  "reports/...docx" --check   # chỉ kiểm tra
"""
from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path

from docx import Document

# Ánh xạ: mục không tồn tại -> mục thật đang chứa nội dung đó.
# Thứ tự QUAN TRỌNG: khoá dài đặt trước để '§3.8.1' không bị '§3.8' nuốt mất.
MAPPING = [
    ("§3.7.1", "§4.5"),      # trục cấu hình kênh của lưới
    ("§3.7.2", "§4.5"),      # trục độ phân giải của lưới
    ("§3.8.1", "§4.7.1"),    # cách dựng 16 lớp họ
    ("§3.5",   "§4.2"),      # thiết lập huấn luyện, 3 seed
    ("§3.6",   "§4.4"),      # đánh giá + accuracy theo nguồn
    ("§3.7",   "§4.5"),      # thí nghiệm kênh × độ phân giải
    ("§3.8",   "§4.7"),      # mở rộng sang họ/hành vi/open-set
    ("§3.9",   "§6.1.5"),    # bàn giao dashboard
]

# Vài chỗ cần chỉnh cả câu cho khớp nghĩa, không chỉ đổi số mục.
SENTENCE_FIXES = [
    # §3.6 xuat hien 3 lan voi HAI nghia khac nhau: 2 lan la "per-source accuracy"
    # (-> §4.4, dung anh xa chung) va 1 lan la "ablation grid" (-> §4.5).
    # Cau duoi sua lai dung cho con lai do.
    ("as required by the ablation grid in §4.4",
     "as required by the ablation grid in §4.5"),
    ("evaluate them on classification quality, cost, and per-source accuracy (§4.4)",
     "evaluate them on classification quality and cost (§4.3) and on per-source "
     "accuracy (§4.4)"),
    ("run the two controlled experiments on channel configuration, input resolution, "
     "and wrapping width (§4.5)",
     "run the controlled experiments on channel configuration and input resolution "
     "(§4.5) and on wrapping width (§4.6)"),
    ("Extend the same pipeline to family classification, behaviour classification, "
     "and open-set recognition (§4.7)",
     "Extend the same pipeline to family classification (§4.7), behaviour "
     "classification (§4.8), and open-set recognition (§4.9)"),
]


def real_sections(doc) -> set[str]:
    out = set()
    for p in doc.paragraphs:
        if (p.style.name or "").startswith("Heading"):
            m = re.match(r"^(\d+(?:\.\d+)*)\.?\s", p.text.strip())
            if m:
                out.add(m.group(1))
    return out


def scan(doc):
    heads = real_sections(doc)
    refs = defaultdict(list)
    for i, p in enumerate(doc.paragraphs):
        for m in re.finditer(r"§\s*(\d+(?:\.\d+)*)", p.text):
            refs[m.group(1)].append(i)
    broken = {k: v for k, v in refs.items() if k not in heads}
    return heads, refs, broken


def replace_in_par(par, old: str, new: str) -> int:
    """Thay chuỗi trong đoạn, giữ định dạng. Gộp run nếu chuỗi bị cắt ngang."""
    if old not in par.text:
        return 0
    for r in par.runs:                     # trường hợp gọn: nằm trong 1 run
        if old in r.text:
            r.text = r.text.replace(old, new)
            return 1
    # trường hợp bị cắt ngang nhiều run -> dồn vào run đầu
    full = par.text.replace(old, new)
    if not par.runs:
        return 0
    par.runs[0].text = full
    for r in par.runs[1:]:
        r.text = ""
    return 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path)
    ap.add_argument("--check", action="store_true", help="Chỉ kiểm tra, không sửa.")
    args = ap.parse_args()

    doc = Document(args.src)
    heads, refs, broken = scan(doc)

    print(f"Mục có thật: {len(heads)} · tham chiếu §: {sum(len(v) for v in refs.values())}")
    if broken:
        print(f"\n⚠️  {sum(len(v) for v in broken.values())} tham chiếu HỎNG:")
        for k in sorted(broken, key=lambda s: [int(x) for x in s.split(".")]):
            print(f"    §{k:8s} x{len(broken[k])}  (đoạn {broken[k]})")
    else:
        print("\n✓ Không có tham chiếu hỏng.")

    if args.check or not broken:
        return
    if not args.dst:
        raise SystemExit("Cần --out để ghi bản đã sửa.")

    print("\nĐang sửa:")
    n = 0
    for old, new in MAPPING:
        cnt = 0
        for p in doc.paragraphs:
            cnt += replace_in_par(p, old, new)
        if cnt:
            print(f"    {old:8s} -> {new:8s}  ({cnt} chỗ)")
            n += cnt

    print("\nChỉnh câu cho khớp nghĩa:")
    for old, new in SENTENCE_FIXES:
        if old == new:
            continue
        for p in doc.paragraphs:
            if replace_in_par(p, old, new):
                print(f"    ✓ {old[:58]}...")
                break

    doc.save(args.dst)

    doc2 = Document(args.dst)
    _, _, still = scan(doc2)
    print(f"\n✓ Đã sửa {n} tham chiếu -> {args.dst}")
    if still:
        print(f"⚠️  Còn hỏng: {sorted(still)}")
    else:
        print("✓ Kiểm tra lại: không còn tham chiếu hỏng.")


if __name__ == "__main__":
    main()
