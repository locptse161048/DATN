"""
replot_openset_figure.py — Vẽ lại Figure 4.17 (phân bố điểm open-set) theo lưới 2×2
và thay ảnh đó trong file .docx.

VÌ SAO: bản cũ là lưới 1×4, kích thước 2520×540 px. Khi đặt vào trang Word rộng ~6,3 inch,
mỗi biểu đồ con chỉ còn khoảng 1,5 inch — chữ và trục gần như không đọc được.
Lưới 2×2 cho mỗi biểu đồ ~3,1 inch, gấp đôi bề rộng.

Vẽ lại TỪ DỮ LIỆU GỐC `results/openset/openset_scores.npz`, không phóng to ảnh cũ,
nên nét chữ vẫn sắc.

Cải tiến kèm theo (đều nhằm mục tiêu dễ đọc):
  - cỡ chữ lớn hơn, một chú giải chung thay vì bốn chú giải nhỏ
  - vẽ thêm đường ngưỡng đang dùng (lấy từ openset_metrics.csv)
  - trục x theo log cho msp và maha vì hai phân bố này lệch rất mạnh

Usage:
    python scripts/replot_openset_figure.py                       # chỉ vẽ lại PNG
    python scripts/replot_openset_figure.py \\
        --docx "reports/Thesis Report SU26IA09_rev21.docx" \\
        --out  "reports/Thesis Report SU26IA09_rev22.docx"        # vẽ + thay trong docx
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / "results/openset/openset_scores.npz"
METRICS = ROOT / "results/openset/openset_metrics.csv"
PNG = ROOT / "reports/figures/openset_scores_2x2.png"

ORDER = ["msp", "knn_cos", "knn_l2", "maha"]
NICE = {"msp": "msp (softmax baseline)", "knn_cos": "knn_cos",
        "knn_l2": "knn_l2", "maha": "maha (Mahalanobis)"}
LOG_X = {"msp", "maha"}          # hai phân bố lệch mạnh -> trục log dễ đọc hơn


def build_figure(dpi: int = 200) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    z = np.load(NPZ, allow_pickle=True)
    met = {r["method"]: r for r in csv.DictReader(open(METRICS, encoding="utf-8"))}

    plt.rcParams.update({
        "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
        "xtick.labelsize": 10, "ytick.labelsize": 10, "font.family": "DejaVu Sans",
    })

    fig, axes = plt.subplots(2, 2, figsize=(10.0, 7.2))
    for ax, m in zip(axes.ravel(), ORDER):
        kn = np.asarray(z[f"{m}_known"], dtype=float)
        un = np.asarray(z[f"{m}_unknown"], dtype=float)

        if m in LOG_X:
            eps = max(1e-6, min(kn[kn > 0].min(), un[un > 0].min()) * 0.5)
            kn_p, un_p = np.maximum(kn, eps), np.maximum(un, eps)
            bins = np.logspace(np.log10(eps),
                               np.log10(max(kn_p.max(), un_p.max())), 45)
            ax.set_xscale("log")
        else:
            kn_p, un_p = kn, un
            lo = float(min(kn.min(), un.min()))
            hi = float(max(kn.max(), un.max()))
            bins = np.linspace(lo, hi, 45)

        ax.hist(kn_p, bins=bins, alpha=.70, density=True,
                color="#4a9eea", label="known (16 families)")
        ax.hist(un_p, bins=bins, alpha=.70, density=True,
                color="#e8710a", label="unknown family")

        r = met.get(m)
        if r:
            thr = float(r["threshold"])
            if not (m in LOG_X and thr <= 0):
                ax.axvline(thr, color="#444444", linestyle="--", linewidth=1.4)
                ax.annotate("threshold", xy=(thr, ax.get_ylim()[1] * 0.92),
                            fontsize=9, color="#444444", rotation=90,
                            ha="right", va="top")
            ax.set_title(f"{NICE[m]}\nAUROC {float(r['auroc']):.3f}  ·  "
                         f"FPR@95TPR {float(r['fpr_at_95tpr']):.3f}")
        ax.set_xlabel("unknown-score" + ("  (log scale)" if m in LOG_X else ""))
        ax.set_ylabel("density")
        ax.grid(alpha=.25, linewidth=.6)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2,
               frameon=False, fontsize=11, bbox_to_anchor=(0.5, -0.005))
    fig.suptitle("Open-set family detection — score distributions", fontsize=13.5)
    fig.tight_layout(rect=(0, 0.045, 1, 0.97))

    PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PNG, dpi=dpi)
    plt.close(fig)
    return PNG


def replace_in_docx(docx_in: Path, docx_out: Path, png: Path) -> None:
    """Thay ảnh của Figure 4.17 và đặt lại khung cho đúng tỉ lệ mới."""
    from docx import Document
    from docx.oxml.ns import qn
    from docx.shared import Emu, Inches
    from PIL import Image

    doc = Document(docx_in)
    ps = doc.paragraphs

    cap_i = next((i for i, p in enumerate(ps)
                  if p.text.strip().startswith("Figure 4.17.")), None)
    if cap_i is None:
        raise SystemExit("Không thấy chú thích 'Figure 4.17.'")

    img_p = next((ps[j] for j in range(cap_i - 1, max(-1, cap_i - 4), -1)
                  if ps[j]._p.findall(".//" + qn("a:blip"))), None)
    if img_p is None:
        raise SystemExit("Không thấy đoạn chứa ảnh ngay trước chú thích.")

    blip = img_p._p.findall(".//" + qn("a:blip"))[0]
    rid = blip.get(qn("r:embed"))
    part = doc.part.related_parts[rid]
    print(f"  ảnh cũ: {part.partname}  ({len(part.blob):,} byte)")

    part._blob = png.read_bytes()

    sec = doc.sections[0]
    usable = sec.page_width - sec.left_margin - sec.right_margin
    w, h = Image.open(png).size
    new_cx = int(usable)
    new_cy = int(usable * h / w)
    for ext in img_p._p.findall(".//" + qn("wp:extent")):
        ext.set("cx", str(new_cx)); ext.set("cy", str(new_cy))
    for ext in img_p._p.findall(".//" + qn("a:ext")):
        if ext.get("cx"):
            ext.set("cx", str(new_cx)); ext.set("cy", str(new_cy))

    print(f"  ảnh mới: {w}×{h} px -> khung {Emu(new_cx).inches:.2f}×"
          f"{Emu(new_cy).inches:.2f} inch")
    doc.save(docx_out)
    print(f"\n✓ Đã lưu: {docx_out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--dpi", type=int, default=200)
    args = ap.parse_args()

    png = build_figure(args.dpi)
    from PIL import Image
    print(f"✓ Đã vẽ {png}  ({Image.open(png).size[0]}×{Image.open(png).size[1]} px)")

    if args.docx:
        if not args.out:
            raise SystemExit("Cần --out khi dùng --docx.")
        replace_in_docx(args.docx, args.out, png)


if __name__ == "__main__":
    main()
