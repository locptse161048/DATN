# Lộ trình triển khai — Phát hiện mã độc dựa trên ảnh

Lộ trình theo giai đoạn. Mỗi giai đoạn có deliverable rõ ràng để bám tiến độ DATN.

> ## ✅ TOÀN BỘ LỘ TRÌNH ĐÃ HOÀN TẤT — ĐỒ ÁN ĐÃ BẢO VỆ (2026-09)
>
> Tất cả giai đoạn dưới đây đã xong, cộng thêm **2 nhánh mở rộng ngoài kế hoạch ban đầu**:
> **open-set** (phát hiện họ lạ) và **calibration** (hiệu chỉnh độ tin cậy).
> Bản tổng hợp kết quả: **`docs/PROJECT_SUMMARY.md`**.
> Phần chưa làm (ngoài phạm vi bảo vệ): robustness/FGSM; calibration cho detect & family.

> Cập nhật 2026-06-25: **pivot sang phát hiện nhị phân (benign vs malware) trên PE thô** (figshare + MalwareBazaar + RAT + benign tự thu). **Bỏ Malimg & BIG2015.** Giữ 2 kết luận chính từ lưới hợp nhất 5×3 (ảnh 3-kênh composite + hiệu quả độ phân giải 224²) và nhánh phụ phân loại họ (AVClass2 + family→behavior).

## Giai đoạn 0 — Khởi tạo (ĐÃ XONG)
- Cấu trúc thư mục, CLAUDE.md, README, requirements, .gitignore, khảo sát SOTA.

## Giai đoạn 1 — Thu thập & gán nhãn dữ liệu
- Thu thập **malware** (figshare 8.970 + MalwareBazaar theo `signature` + RAT) trong **VM cô lập**; **benign** đa nguồn (figshare 1.000 + Win10 + phần mềm khác).
- **Dedup SHA-256**, gán benign/malware, **AVClass2** chuẩn hóa tên họ.
- EDA: phân bố lớp/họ/nguồn, chốt `image_width`, **kiểm tra thiên lệch nguồn**.
- *Ước lượng:* 4–6 ngày (benign là nút thắt — phải đa dạng để chống bias).

## Giai đoạn 2 — Tiền xử lý PE thô → ảnh 3 kênh composite
- Đọc **PE thô đầy đủ** → ảnh xám (k1) + entropy-byte (k2) + tỉ lệ ASCII (k3), đều từ chuỗi byte → stack `3×H×W`.
- Sinh ảnh toàn dataset (streaming), 2 tầng: native (archive) + resize 224/336/448.
- **Split chống rò rỉ** (grouped/temporal) + stat per-channel.
- *Ước lượng:* 3–4 ngày.

## Giai đoạn 3 — Dataset & DataLoader
- Dataset PyTorch, transform (resize, normalize per-channel, augment), cân bằng lớp (benign khan hiếm).
- *Ước lượng:* 1–2 ngày.

## Giai đoạn 4 — Mô hình
- Factory VGG16 / ResNet50 / DenseNet121 pretrained + **ConvNeXt-Tiny** (timm); tùy chọn ViT/Swin, CNN custom. `in_chans=3`, `img_size` cấu hình được.
- *Ước lượng:* 1–2 ngày.

## Giai đoạn 5 — Huấn luyện
- Train loop config-driven; **phát hiện nhị phân** (4 model) là chính; **phân loại họ** (top-N) là phụ.
- *Ước lượng:* 4–6 ngày (GPU).

## Giai đoạn 5b — Thí nghiệm hợp nhất (lưới 5 kênh × 3 độ phân giải)
- **Lưới:** `{gray1, gray×3, +entropy, +ascii, full} × {224, 336, 448}` = 15 ô/model × **≥3 seed**, trên cùng tập `sweep_*.csv` (res_eligible ≥448²). Model: ResNet50 (đủ lưới) + ConvNeXt-Tiny (khẳng định trục độ phân giải với `full`).
- **Rút 2 kết luận:** (1) đọc theo hàng → composite > ảnh xám (`full > (+entropy,+ascii) > gray1 ≈ gray×3`); (2) đọc theo cột → 224² ≥/≈ 336²/448² nhưng rẻ ~2–4× (mean±std + kiểm định thống kê + bảng accuracy-vs-cost). Output: **1 bảng config×size, làm nổi ô tốt nhất**.
- *Ước lượng:* 3–4 ngày (GPU). Chi tiết: `docs/EXPERIMENTS.md`.

## Giai đoạn 6 — Đánh giá & so sánh (ĐÃ XONG phần lõi)
- Acc/P/R/F1, **ROC-AUC**, confusion matrix; bảng so sánh model; **kiểm tra thiên lệch nguồn** (temporal không khả thi, đã ghi giới hạn); phân tích lỗi.
- **S6.3 — Kiểm chứng & làm sạch nhãn (đóng góp lớn):** tra VirusTotal 100% dataset (27.340) + ClamAV Kali → phát hiện ~17–21% nhãn RAT sai → `labels_clean.csv` (26.241). Chi tiết: `docs/LABEL_VERIFICATION.md`.
- **Đang làm:** train lại TẤT CẢ trên nhãn sạch (`*_clean.csv`) + thí nghiệm width 448 vs 512.
- *Ước lượng:* +~15h GPU cho train lại.

## Giai đoạn 6b — XAI & Robustness (tùy chọn)
- Grad-CAM/HiResCAM trên model tốt nhất (phục vụ dashboard — xem `docs/MODEL_HANDOFF.md`); (tùy chọn) FGSM đo độ bền.
- *Ước lượng:* 2–3 ngày.

## Giai đoạn 6c — Dashboard (tích hợp best model)
- Backend FastAPI (Render) + frontend (Vercel): upload file → detect → (family) → Grad-CAM khoanh vùng. Bàn giao model: `docs/MODEL_HANDOFF.md`. File demo held-out: `data/interim/demo_holdout.csv`.
- *Ước lượng:* làm sau khi có model nhãn sạch.

## Giai đoạn 7 — Báo cáo DATN
- Tổng hợp số liệu/biểu đồ; viết các chương; nêu rõ 2 câu hỏi nghiên cứu (RQ1 composite, RQ2 độ phân giải).
- *Ước lượng:* song song.

## Tổng kết
| GĐ | Nội dung | Ước lượng |
|----|----------|-----------|
| 1 | Thu thập + nhãn + EDA | 4–6 ngày |
| 2 | Tiền xử lý PE→ảnh | 3–4 ngày |
| 3 | Dataset | 1–2 ngày |
| 4 | Model | 1–2 ngày |
| 5 | Train | 4–6 ngày |
| 5b | Lưới hợp nhất 5×3 (2 kết luận) | 3–4 ngày |
| 6 | Đánh giá | 2–3 ngày |
| 6b | XAI/Robustness (tùy chọn) | 2–3 ngày |
| 7 | Báo cáo | song song |

> Khuyến nghị: chạy thông pipeline phát hiện nhị phân trước (đúng tên đề tài), rồi mở rộng nhánh phụ phân loại họ.
