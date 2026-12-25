# TỔNG HỢP DỰ ÁN — Đồ án tốt nghiệp (ĐÃ BẢO VỆ 2026-09)

> **Đề tài:** Phát hiện mã độc bằng kỹ thuật học sâu dựa trên biểu diễn ảnh
> (*Malware Detection using Image-based Deep Learning Techniques*)
> **Nhóm:** SU26IA09_GSU09 · FPT University HCMC · GVHD: Trần Văn Ninh
> **Trạng thái:** hoàn tất toàn bộ, đã bảo vệ. Repo chuyển sang chế độ **lưu trữ / tham khảo**.

---

## 1. Tóm tắt một trang

Đồ án xây dựng hệ thống phát hiện mã độc **chỉ đọc chuỗi byte** của tệp PE thô — không dịch ngược,
không thực thi tệp — bằng cách chuyển byte thành **ảnh 3 kênh composite** rồi phân loại bằng CNN.

Điểm khác biệt so với phần lớn công trình cùng hướng nằm ở **tính chặt chẽ phương pháp luận**:
dữ liệu tự thu thập với header nguyên vẹn và benign đa nguồn, **kiểm chứng nhãn 100% dataset**,
mọi so sánh đều **≥3 seed kèm kiểm định thống kê**, và **báo cáo trung thực các hạn chế** còn tồn tại.

**Quy mô:** 26.241 mẫu PE (17.969 malware + 8.272 benign) đã kiểm chứng nhãn · **90 run huấn luyện** ·
3 bài toán chính + **3 nhánh mở rộng** (open-set · calibration · baseline & kiểm chứng ngoài) ·
hệ thống demo **MalVision Lab** (backend + frontend).

---

## 2. Kiến trúc giải pháp

```
Tệp PE thô (giữ nguyên header)
        │  đọc bytes, KHÔNG thực thi
        ▼
Ảnh 3 kênh composite — cả 3 kênh cùng sinh từ chuỗi byte, căn chỉnh trùng khớp
   k1 grayscale · k2 entropy (cửa sổ byte 256B) · k3 tỉ lệ ASCII in được
   width native CỐ ĐỊNH = 448  →  resize 224 (BILINEAR)
   normalize per-channel bằng thống kê tập TRAIN (không dùng stat ImageNet)
        ▼
   ┌────────────┬──────────────────┬───────────────────┐
   │  PHÁT HIỆN │  PHÂN LOẠI HỌ    │  PHÂN LOẠI HÀNH VI│
   │  2 softmax │  16 softmax      │  6 sigmoid        │
   │  argmax    │  argmax          │  ngưỡng 0,5 độc lập│
   └────────────┴──────────────────┴───────────────────┘
        ▼
   Dashboard: chạy nối tiếp trên cùng một tệp + Grad-CAM + độ tin cậy đã hiệu chỉnh
```

---

## 3. Kết quả chính

### 3.1. Phát hiện nhị phân — kết quả headline

| Model | Accuracy | F1 | ROC-AUC | Params | T/run |
|---|---:|---:|---:|---:|---:|
| **DenseNet121** ★ | 0,9786 | **0,9815** | 0,9952 | 6,96M | 12,9 ph |
| ResNet50 | 0,9743 | 0,9779 | 0,9940 | 23,5M | 17,1 ph |
| VGG16 | 0,9699 | 0,9742 | 0,9954 | 134,3M | 28,4 ph |

DenseNet121 vừa chính xác nhất vừa **nhẹ hơn VGG16 ~19×** → được chọn bàn giao.

### 3.2. Lưới hợp nhất 5 kênh × 3 độ phân giải (ResNet50, nhãn sạch)

- **Kết luận 1 (kênh):** kênh kỹ thuật thêm thông tin **thật**. Ở 448²: `+entropy` 98,36% và `full`
  98,34% vượt hẳn ảnh xám (~97,6%), trong khi **`gray×3` không hơn `gray1`** → lợi ích đến từ
  thông tin mới, không phải từ việc có đủ 3 kênh.
- **Kết luận 2 (độ phân giải):** 13/15 cặp 224² vs 448² tương đương trong nhiễu, **nhưng** ở đúng
  2 cấu hình tốt nhất (`full` p=0,016; `+entropy` p=0,015) thì 448² **cao hơn có ý nghĩa thống kê**
  → không kết luận "224² luôn đủ".

### 3.3. Chiều rộng native

| Width | F1 (3 seed) | T/epoch | GMACs |
|---|---:|---:|---:|
| 224 | 0,9769 ± 0,0051 | 36,7s | 4,13 |
| **448** ★ | **0,9834 ± 0,0018** | 82,7s | 16,53 |
| 512 | 0,9809 ± 0,0019 | 97,0s | 21,59 |

448 cao hơn 512 **có ý nghĩa** (p = 0,0387) dù 512 đắt hơn 16–31% → chốt `image_width = 448`.

### 3.4. Phân loại họ (16 lớp)

macro-F1 **0,88–0,89** cả 3 model, top-3 ~0,97. VGG16 nhỉnh nhất (0,8941) nhưng DenseNet121 (0,8911)
gần bằng mà rẻ hơn nhiều. Hai họ khó nhất: Emotet (F1 ≈ 0,65) và RedLineStealer (≈ 0,73).

### 3.5. Phân loại hành vi (6 nhãn multi-label)

macro-F1 **0,838** · micro-F1 0,822 · **mAP 0,904** · macro-AUC 0,951 · subset-acc 0,679.
Per-role: worm 0,967 (dễ nhất) → stealer 0,754 (khó nhất, chồng lấn nhiều hành vi).

### 3.6. Open-set — phát hiện họ lạ *(nhánh mở rộng)*

Dùng 4 họ bị loại khi dựng 16 lớp làm tập "unknown" thật (293 mẫu), **không train lại model**:

| Phương pháp | AUROC | FPR@95TPR |
|---|---:|---:|
| `msp` (ngưỡng softmax) | 0,859 | **0,687** |
| **`maha`** ★ | **0,894** | **0,203** |

**Phát hiện đáng chú ý:** AUROC chỉ chênh 3,5 điểm nhưng **FPR@95TPR giảm 3,4 lần**. Biểu đồ cho thấy
với `msp`, mẫu họ lạ **dồn đống ở vùng "rất chắc chắn"** — tái lập đúng hiện tượng *softmax quá tự tin
với đầu vào lạ* mà OpenMax (2016) nêu.

### 3.7. So sánh baseline & kiểm chứng ngoài *(nhánh mở rộng — trả lời câu hỏi hội đồng)*

Trả lời câu hỏi *"có benchmark để so sánh không, phương pháp ảnh hơn/kém ở chỗ nào?"*.
Không dùng được EMBER làm benchmark vì EMBER **không phát hành PE thô** (chỉ vector đặc trưng),
trong khi pipeline ảnh cần byte thô. Vì vậy tự dựng 2 baseline + 1 tập kiểm chứng ngoài (URLhaus).

| Tiêu chí | Ảnh 3 kênh + CNN | EMBER + LightGBM | ClamAV |
|---|---:|---:|---:|
| **Nội bộ** — F1 (2.163 mẫu) | 0,984 | **0,993** | 0,834 |
| **Ngoài** — Recall (84 mẫu URLhaus) | **0,845** | 0,762 | 0,214 |
| Mức sụt Recall nội bộ → ngoài | **−14,0 điểm** | −23,2 điểm | −50,1 điểm |
| Cần thiết kế đặc trưng thủ công | **không** | có | có |
| Cần parse cấu trúc PE | **không** | có | — |

**Ba phát hiện quan trọng và trung thực:**

1. **Trên test nội bộ, LightGBM thắng** (F1 0,993 vs 0,984) — chênh lệch vượt độ lệch giữa các seed.
   Đổi lại, phương pháp ảnh **không cần thiết kế đặc trưng** và **không cần parse PE**.
2. **Trên nguồn ngoài thứ hạng đảo lại**, nhưng phân tích kỹ cho thấy toàn bộ chênh lệch nằm ở nhóm
   ConnectWise, và trong nhóm đó model chỉ tách theo entropy. Bỏ nhóm đó ra thì **65/69 vs 64/69 — hòa**.
   Phát biểu an toàn là *"hai phương pháp học máy tương đương trên nguồn ngoài"*, **không** phải
   "phương pháp ảnh khái quát hóa tốt hơn".
3. **Cả hai phương pháp đều tụt sâu khi ra nguồn ngoài** → F1 ~0,98–0,99 trên test nội bộ
   **không phải** mức hiệu năng thực tế. Đây là bằng chứng thực nghiệm cho đúng cảnh báo của TESSERACT.

Ablation cho thấy **92 chiều metadata cấu trúc PE (7% số đặc trưng) đã đạt F1 0,9924** — tức baseline
mạnh chủ yếu nhờ metadata header, không phải toàn bộ bộ đặc trưng. Chi tiết: `docs/EXPERIMENT_BASELINE.md`.

### 3.8. Calibration *(nhánh mở rộng)*

Temperature scaling per-label cho model hành vi: **ECE giảm 76,4%** (0,0508 → 0,0120) trong khi
**macro-F1 không đổi** (0,8383) — vì chia logit cho T>0 không đổi dấu nên quyết định ở ngưỡng 0,5
giữ nguyên. Độ tin cậy hiển thị từ 0,968 về 0,921, khớp sát độ chính xác thực 0,917.

---

## 4. Đóng góp của đồ án

1. **Bộ dữ liệu PE thô nguyên vẹn header** với benign **đa nguồn** — khắc phục giới hạn của
   Malimg (không có benign) và BIG2015 (mất header).
2. **Biểu diễn ảnh 3 kênh đồng nhất ngữ nghĩa** — cả 3 kênh cùng tính trên chuỗi byte một chiều,
   kèm **ablation có đối chứng `gray×3`** chứng minh lợi ích đến từ thông tin thật.
3. **Thí nghiệm hợp nhất 2 trục** (kênh × độ phân giải) trên cùng tập dữ liệu, có kiểm định thống kê.
4. **Kiểm chứng nhãn 100% dataset** — phát hiện ~21% nhãn RAT sai (2.447 mẫu builder thực chất lành
   tính), train lại toàn bộ và báo cáo song song trước/sau.
5. **Đo trực tiếp thiên lệch nguồn** và ghi nhận như hạn chế thật thay vì che giấu.
6. **Ba nhánh mở rộng** hiếm gặp ở đồ án cùng cấp: nhận biết họ lạ (open-set), hiệu chỉnh độ tin cậy
   (calibration), và **so sánh baseline + kiểm chứng trên nguồn ngoài** — trong đó nhánh thứ ba cho
   kết luận trung thực rằng **F1 nội bộ không phải hiệu năng thực tế**, kể cả khi điều đó bất lợi
   cho chính phương pháp đề xuất.

---

## 5. Hạn chế đã ghi nhận trung thực

- **Thiên lệch nguồn RAT vẫn tồn tại** sau khi làm sạch nhãn (Δacc −6% đến −12,5%, nhất quán mọi
  model/seed) — hạn chế thật của đặc trưng ảnh byte, không phải lỗi gán nhãn.
- **Nhãn hành vi là silver-standard** (đồng thuận AV/sandbox, 65% high-confidence), không phải chân lý
  do con người xác minh từng mẫu.
- **Tập đóng:** phân loại họ vẫn ép mẫu vào 1 trong 16 lớp; nhánh open-set mới ở mức cảnh báo
  (AUROC 0,894, còn ~20% báo nhầm ở ngưỡng bắt 95%) — nên dùng để **gợi ý người xem lại**,
  không tự động từ chối.
- **Chỉ phân tích tĩnh:** không phát hiện được hành vi chỉ bộc lộ khi thực thi.
- **Không đánh giá theo trục thời gian** (temporal split) nên chưa đo được *concept drift*.
- **F1 ~0,98 trên test nội bộ KHÔNG phải hiệu năng thực tế.** Kiểm chứng trên kho ngoài (URLhaus)
  cho thấy Recall tụt **14 điểm** (0,985 → 0,845); baseline LightGBM tụt còn nặng hơn (−23,2 điểm)
  và ClamAV tụt −50,1 điểm. Đây là bằng chứng thực nghiệm cho cảnh báo của TESSERACT — phải nêu rõ
  trong mọi phát biểu về hiệu năng.
- **Baseline đặc trưng tĩnh + LightGBM chính xác hơn trên test nội bộ** (F1 0,993 vs 0,984).
  Ưu thế của phương pháp ảnh là **không cần thiết kế đặc trưng và không cần parse PE**, không phải
  độ chính xác tuyệt đối.
- **Tập kiểm chứng ngoài chỉ có malware** (84 mẫu) → chỉ đo được Recall, không có Precision/ROC-AUC.

---

## 6. Bản đồ tài liệu

| Chủ đề | Tài liệu |
|---|---|
| Chỉ dẫn tổng thể & trạng thái | `CLAUDE.md` |
| **Tổng hợp dự án (file này)** | `docs/PROJECT_SUMMARY.md` |
| Khung nghiên cứu (gap → RQ → mục tiêu → lit. review) | `docs/RESEARCH_FRAMING.md` — **bản chuẩn duy nhất** (đã gộp `RESEARCH_FRAMEWORK.md`; file cũ chỉ còn ghi chú chuyển hướng, xóa tay khi tiện) |
| Tổng quan tài liệu chi tiết (trích dẫn đầy đủ) | `docs/RELATED_WORK.md` · `docs/SOTA_2026.md` |
| Thí nghiệm chính (lưới, độ phân giải, width) | `docs/EXPERIMENTS.md` |
| Phân loại họ | `docs/EXPERIMENT_FAMILY.md` |
| Phân loại hành vi | `docs/EXPERIMENT_BEHAVIOR.md` |
| Open-set (họ lạ) | `docs/EXPERIMENT_OPENSET.md` |
| Calibration (độ tin cậy) | `docs/EXPERIMENT_CALIBRATION.md` |
| Kiểm chứng & làm sạch nhãn | `docs/LABEL_VERIFICATION.md` |
| **So sánh baseline & kiểm chứng ngoài** | `docs/EXPERIMENT_BASELINE.md` |
| Dữ liệu & pipeline | `docs/DATA_COLLECTION.md` · `docs/DATASET_PIPELINE.md` |
| Bàn giao dashboard (có §7 calibration) | `docs/MODEL_HANDOFF.md` |
| **Hướng dẫn chạy demo MalVision Lab** | `docs/DEMO_GUIDE.md` |
| Môi trường & quy trình | `docs/ENVIRONMENT.md` · `docs/WORKFLOW.md` |
| Kịch bản bảo vệ & giải thích công thức | `SCRIPT_BAO_VE.md` · `SCRIPT_SLIDE_4_10.md` · `GIAI_THICH_CONG_THUC.md` · `GHI_CHU_HO_VA_THUAT_NGU.md` |

### Hệ thống demo — MalVision Lab

| Thành phần | Đường dẫn |
|---|---|
| Backend (API) | `malvision-backend/` — `README.md`, `ARCHITECTURE.md`, `SERVICE.md` |
| Frontend | `malvision-frontend/` — có module tra cứu VirusTotal |
| Hướng dẫn chạy demo trên Kali | `docs/DEMO_GUIDE.md` (IP VM cố định `192.168.61.131`) |

## 7. Bản đồ kết quả & script

| Nội dung | Đường dẫn |
|---|---|
| Chỉ số tổng hợp mọi thí nghiệm | `results/metrics/*.csv` |
| Kết quả open-set + mẫu khó | `results/openset/` |
| Hệ số hiệu chỉnh + logits | `results/calibration/` |
| Mẫu demo hành vi (6 vai trò) | `results/demo/demo_holdout_paths.csv` |
| Biểu đồ báo cáo (VI + EN) | `reports/figures/` |
| Gói bàn giao 3 model | `dashboard_handoff*/` |
| Script open-set | `scripts/openset_family.py` · `scripts/openset_hard_samples.py` |
| Script calibration | `scripts/dump_behavior_logits.py` · `scripts/fit_temperature.py` |
| Script XAI | `scripts/gradcam.py` |
| Script baseline & kiểm chứng ngoài | `scripts/baseline_{clamav,ember_features,lightgbm,lightgbm_ablation}.py` · `scripts/collect_urlhaus.py` · `scripts/eval_external.py` |
| Kết quả baseline & ngoài | `results/baseline/` · `results/external/` |

## 8. Hướng phát triển tiếp (nếu ai đó kế thừa)

1. **Robustness:** đánh giá dưới tấn công đối kháng (FGSM/PGD) và các biến đổi né tránh như chèn byte,
   đóng gói lại (S6b — đã khảo sát tài liệu ở `docs/RELATED_WORK.md` §5.7 nhưng chưa thực nghiệm).
2. **Open-set mạnh hơn:** OpenMax (hiệu chỉnh EVT) hoặc CADE (học hàm khoảng cách bằng contrastive
   learning) thay cho khoảng cách Mahalanobis cố định.
3. **Calibration cho detect & family:** cùng phương pháp, nhưng softmax đơn nhãn chỉ cần **một T chung**.
4. **Đánh giá theo thời gian:** chia tập theo `first_seen` để đo *concept drift* đúng chuẩn TESSERACT.
5. **Nhãn gold cho tập con:** xác minh thủ công vài trăm mẫu hành vi để ước lượng sai số của nhãn silver.
