"""
unify_captions.py — Đồng bộ định dạng chú thích Bảng và Hình theo chuẩn của rev17.

Chuẩn được XÁC ĐỊNH TỪ CHÍNH TÀI LIỆU, không đặt tuỳ ý: đếm định dạng của toàn bộ
chú thích rồi lấy nhóm đông nhất làm mẫu. Trong rev17 (bản người dùng chỉnh tay) đó là
**in nghiêng + căn giữa** — 16/18 chú thích Hình và 13/26 chú thích Bảng đã theo chuẩn này.

Bốn bảng 4.16–4.19 (thêm ở mục 4.10) không in nghiêng và căn đều, nên lệch hẳn; thêm 9
chú thích Bảng và 2 chú thích Hình căn đều thay vì căn giữa.

KHÔNG đụng tới:
  - Danh mục LIST OF TABLES / LIST OF EQUATIONS (cũng bắt đầu bằng "Table ...")
  - Ghi chú in nghiêng NẰM DƯỚI bảng (khác loại với chú thích nằm trên)

Usage:
    python scripts/unify_captions.py --in  "reports/Thesis Report SU26IA09_rev17.docx" \\
                                     --out "reports/Thesis Report SU26IA09_rev18.docx"
    python scripts/unify_captions.py --in "..." --check      # chỉ thống kê
"""
from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

CAPTION = re.compile(r"^(Table|Figure)\s+\d+(\.\d+)?\.\s+\S")


def caption_paragraphs(doc):
    """Chú thích trong THÂN BÀI, dừng trước phần danh mục ở cuối."""
    stop = len(doc.paragraphs)
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip() in ("LIST OF TABLES", "LIST OF EQUATIONS", "REFERENCES"):
            stop = i
            break
    for i, p in enumerate(doc.paragraphs[:stop]):
        if CAPTION.match(p.text.strip()):
            yield i, p


def survey(doc):
    c = collections.Counter()
    for _, p in caption_paragraphs(doc):
        r = p.runs[0] if p.runs else None
        c[(p.alignment, bool(r.italic) if r else False)] += 1
    return c


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    doc = Document(args.src)

    before = survey(doc)
    print("Định dạng chú thích hiện tại:")
    for (al, it), n in before.most_common():
        print(f"  căn {str(al):<18} nghiêng={str(it):<6} → {n}")

    # chuẩn = nhóm đông nhất
    (std_align, std_italic), _ = before.most_common(1)[0]
    print(f"\n→ Chuẩn lấy theo nhóm đông nhất: căn {std_align}, nghiêng={std_italic}")

    if args.check:
        return
    if not args.dst:
        raise SystemExit("Cần --out.")

    changed = []
    for i, p in caption_paragraphs(doc):
        r0 = p.runs[0] if p.runs else None
        cur = (p.alignment, bool(r0.italic) if r0 else False)
        if cur == (std_align, std_italic):
            continue
        p.alignment = std_align
        for r in p.runs:
            r.italic = std_italic
        changed.append((i, p.text.strip()[:52], cur))

    print(f"\nĐã chỉnh {len(changed)} chú thích:")
    for i, t, cur in changed:
        print(f"  [{i:>4}] {t:<54} (trước: căn {str(cur[0])[:8]}, nghiêng={cur[1]})")

    doc.save(args.dst)

    after = survey(Document(args.dst))
    print("\nSau khi sửa:")
    for (al, it), n in after.most_common():
        print(f"  căn {str(al):<18} nghiêng={str(it):<6} → {n}")
    print(f"\n✓ Đã lưu: {args.dst}")


if __name__ == "__main__":
    main()
