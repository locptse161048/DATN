# CLAUDE.md

Tài liệu định hướng cho Claude (và người làm) khi làm việc trên dự án này. Đọc file này trước khi thực hiện bất kỳ tác vụ nào.

## 1. Tổng quan đồ án

- **Tên đề tài (EN):** Malware Detection using Image-based Deep Learning Techniques
- **Tên đề tài (VI):** Phát hiện mã độc bằng kỹ thuật học sâu dựa trên biểu diễn ảnh
- **Sinh viên:** Phạm Tuấn Lộc — ngành An toàn thông tin, Đại học FPT TP.HCM (năm 4)
- **Loại:** Đồ án tốt nghiệp (DATN)
- **Ý tưởng cốt lõi:** Đọc chuỗi bytes của file PE → chuyển thành ảnh 3 kênh composite (grayscale + entropy-byte + tỉ lệ ASCII), **cả 3 kênh sinh từ chuỗi byte** → dùng CNN (deep learning) để **phát hiện mã độc** (benign vs malware) và phân loại họ.

### Giả thuyết nghiên cứu
File benign và malware (và các họ malware khác nhau) khi biểu diễn dưới dạng ảnh byte có **cấu trúc texture phân biệt được**; CNN học các đặc trưng texture này để phát hiện/phân loại mà không cần dịch ngược (disassembly) hay chạy động (dynamic analysis).

## 2. Bài toán & dataset

### Bài toán
- **CHÍNH — Phát hiện nhị phân:** benign vs malware (đúng tên đề tài). Tập **detection** cân bằng **1.5:1** (`detect_subset.csv` — cap RAT & Winwebsec).
- **PHỤ 1 — Phân loại họ:** dùng **`labels_clean.csv` (malware, nhãn sạch)**. **CHỐT Phương án B (2026-07-27):** tách RAT-collection thành **các sub-family RAT thật** (theo thư mục builder, ngưỡng ≥150 mẫu) đặt ngang hàng họ figshare/Bazaar → **16 lớp** (8 họ figshare/Bazaar + 8 sub-family RAT: XWorm, LiberiumRat, NjRat, EagleMonitorRat, AsyncRAT, DcRat, Gh0stRat, LimeRat). Gộp alias Heodo→Emotet, njrat(Bazaar)→NjRat. Cap `MAX_PER_CLASS` để giảm mất cân bằng (thô 29:1). **DONE** — 9/9 run (VGG16/ResNet50/DenseNet121 × 3 seed), macro-F1 ~0.88–0.89. Chi tiết: `docs/EXPERIMENT_FAMILY.md`.
- **PHỤ 2 — Phân loại hành vi (multi-label, quyết định mới 2026-08-02):** bài **độc lập** với phân loại họ — dự đoán **nhiều hành vi cùng lúc** (backdoor/stealer/loader/ransomware/banking-trojan/worm) từ ảnh byte, dataset **thuần MalwareBazaar** (9.384 mẫu, nhãn từ ClarAVy + đối chiếu Triage/Capa). Thay thế cách tiếp cận cũ "suy hành vi qua bảng tra `family_behavior.csv`". **Dữ liệu & nhãn đã xong** (`data/interim/behavior_*.csv`); **chưa train** (còn thiếu: sinh ảnh 3 kênh cho tập này + chế độ multi-label cho `train.py`). Chi tiết: `docs/EXPERIMENT_BEHAVIOR.md`.

### Hai tập từ một nguồn raw (không phá hủy)
| Tập | File | Dùng cho |
|-----|------|----------|
| Đầy đủ | `data/interim/labels.csv` | phân loại họ (RAT/Winwebsec nguyên gốc) |
| Detection 1.5:1 | `data/interim/detect_subset.csv` | phát hiện nhị phân |
| Hợp lệ để train | `data/interim/valid_*.csv` | lọc min/max + cờ `res_eligible` (≥448²) |
| Split phát hiện (headline) | `data/interim/split_{train,val,test}.csv` | toàn bộ mẫu hợp lệ, `full @224` |
| Split lưới hợp nhất | `data/interim/sweep_{train,val,test}.csv` | **res_eligible cố định — dùng chung cho CẢ 15 ô của lưới 5×3** |
| **NHÃN SẠCH (dùng để train)** | `data/interim/{labels_clean,split_clean_*,sweep_clean_*}.csv` | **sau kiểm chứng VirusTotal+ClamAV (S6.3) — DÙNG BẢN NÀY để train lại.** Xem `docs/LABEL_VERIFICATION.md` |

> **Số liệu thực tế (2026-06-28):** 27,340 PE duy nhất = 21,511 malware + 5,829 benign. Tập detection ≈ 8,743 malware + 5,829 benign (1.5:1).
>
> **Sau làm sạch nhãn (2026-07-27):** `labels_clean.csv` = **26,241** (8,272 benign + 17,969 malware). Kiểm chứng VirusTotal 100% dataset → 2,447 RAT malware→benign, 1,095 malware loại, 4 benign loại. **Config train phải trỏ `split_prefix: split_clean` / `sweep_clean`.**
>
> **Hai bối cảnh dùng tệp khác nhau (đừng nhầm):** *Phát hiện tổng thể (headline)* dùng **`split_*.csv`** (toàn bộ ~14,547 mẫu), cấu hình `full` ở **224**. *Lưới hợp nhất (kênh × độ phân giải)* dùng **`sweep_*.csv`** (res_eligible native ≥448², ~7,806 mẫu) — **CẢ 15 ô (5 kênh × 3 size) chạy trên đúng cùng một bộ `sweep_*.csv`** để so sánh công bằng. KHÔNG so 14,547@224 với 7,806@336.

### Dataset (PE thô — KHÔNG dùng Malimg, KHÔNG dùng BIG2015)
| Vai trò | Nguồn | Ghi chú |
|---------|-------|---------|
| Malware | **figshare 6635642** (8.970 PE, 5 loại) | có sẵn benign kèm theo; verify VirusTotal |
| Malware | **MalwareBazaar** (abuse.ch) | kéo qua API theo `signature` (=họ); co giãn số lượng |
| Malware | **Ultimate-RAT-Collection** | ~500+ builder RAT; nhãn = tên thư mục; xử lý trong VM cô lập |
| Benign | **figshare benign** (1.000) + **Win10 `.dll/.bin`** (VMware) + phần mềm đa nguồn | **benign là lớp khan hiếm** → phải đa dạng nguồn để chống thiên lệch |

> **Lưu ý quan trọng:** tất cả là **PE thô đầy đủ header** (đồng nhất định dạng). Benign phải **đa dạng nguồn** — nếu benign chỉ là file Win10 sạch còn malware từ kho khác, model dễ học "nguồn dữ liệu" thay vì tính độc hại (bẫy thiên lệch nguồn). Không trộn dữ liệu defanged (kiểu BIG2015) vào đây.

## 3. Quyết định kỹ thuật đã chốt

| Hạng mục | Lựa chọn |
|----------|----------|
| Framework | **PyTorch** (+ torchvision), **timm** cho model hiện đại |
| Mô hình | Transfer learning: **VGG16**, **ResNet50**, **DenseNet121** (pretrained ImageNet) + **ConvNeXt-Tiny** (timm); tùy chọn ViT/Swin, CNN custom |
| Kênh ảnh | **3 kênh composite** (KHÔNG nhân bản), **cả 3 từ chuỗi byte**: k1=grayscale, k2=entropy (cửa sổ byte liền kề), k3=tỉ lệ ký tự in được (printable ASCII, cửa sổ byte). Cả 3 căn chỉnh không gian. Pretrained ImageNet `in_chans=3` |
| Width ảnh | **CỐ ĐỊNH = 448** (chốt sau EDA 2026-06-28; = độ phân giải lớn nhất → 224/336 là downsample thật, không thông tin giả). *`scripts/eda.py` gợi ý 128 nếu chỉ tối ưu %ảnh≥448, nhưng cố ý chọn 448 để sweep công bằng — bảng số & lý do: `docs/DATASET_PIPELINE.md` §3.2b.* Bỏ file < 4 KB; đọc tối đa 30 MB/file. height = ceil(len/width) |
| Độ phân giải | Đa kích thước **224 / 336 / 448** (`img_size` config-driven) — **trục 2 của lưới hợp nhất** |
| Đánh giá | Accuracy, Precision/Recall/F1, **ROC-AUC**, Confusion Matrix; split chống rò rỉ |
| Hướng nâng cao | **XAI** (Grad-CAM/HiResCAM) trên model tốt nhất; tùy chọn robustness FGSM |
| Ngôn ngữ | Python 3.10+ |

> **MỘT thí nghiệm hợp nhất (Thí nghiệm A) → 2 kết luận (co-primary)** — chi tiết: `docs/EXPERIMENTS.md`:
> Lưới **5 cấu hình kênh × 3 độ phân giải**: `{gray1, gray×3, +entropy, +ascii, full} × {224, 336, 448}` = 15 ô/model, ≥3 seed, trên cùng tập `sweep_*.csv` (res_eligible ≥448²). Output: **1 bảng config×size + cột metrics**, làm nổi ô tốt nhất.
> - **Kết luận 1 (đọc theo HÀNG — kênh):** `full > (+entropy,+ascii) > gray1 ≈ gray×3` → **3 kênh composite thêm thông tin hơn ảnh xám 1 kênh**, còn nhân bản (gray×3) thì không.
> - **Kết luận 2 (đọc theo CỘT — độ phân giải):** **224² đạt accuracy lớn hơn/xấp xỉ 336²/448² nhưng rẻ ~2–4×** → 224 tối ưu. Yêu cầu: **mean±std + kiểm định thống kê** + bảng **accuracy-vs-cost**. CNN đổi `img_size` là chạy; ViT/Swin nội suy positional embedding.

> **Về benchmark/SOTA:** bài toán **phát hiện dựa trên ảnh không có benchmark ảnh chuẩn** (EMBER/BODMAS là đặc trưng, không phải ảnh). Độ tin cậy dựa vào **phương pháp chặt** (split chống rò rỉ, chống bias nguồn, báo cáo P/R/F1/ROC-AUC), không dựa vào "gương". Khảo sát SOTA ảnh-mã-độc: `docs/SOTA_2026.md`.

## 4. Pipeline tổng thể

```
File PE thô (.exe/.dll/.bin)  —  malware (figshare/MalwareBazaar/RAT) + benign (figshare/Win10/đa nguồn)
   ▼
[Gán nhãn] dedup SHA-256 · VirusTotal verify · AVClass2 chuẩn hóa họ · gán benign/malware
   ▼
[Tiền xử lý] đọc bytes PE thô → ảnh xám (k1) + entropy-byte (k2) + tỉ lệ ASCII (k3), đều từ chuỗi byte → stack 3×H×W
   ▼
[Split] grouped/temporal chống rò rỉ · stratified · cân bằng lớp (benign khan hiếm)
   ▼
[Dataset/Dataloader] resize img_size∈{224,336,448}, normalize per-channel (stat train), augment
   ▼
[Model] in_chans=3 (pretrained ImageNet): VGG16 / ResNet50 / DenseNet121 / ConvNeXt-Tiny
   ▼
[Training] CrossEntropyLoss/BCE, AdamW, scheduler, early stopping
   ▼
[Đánh giá] Acc/P/R/F1, ROC-AUC, Confusion Matrix · ablation kênh · accuracy-vs-cost
   ▼
[XAI - tùy chọn] Grad-CAM minh họa vùng quyết định
   ▼
[Dashboard + Báo cáo]
```

### Quy ước bytes → ảnh 3 kênh composite
- **Kênh 1 (grayscale):** mỗi byte (0–255) = 1 pixel; **width CỐ ĐỊNH** (config `image_width`, chốt sau EDA), height = ceil(len(bytes)/width). Đọc **toàn bộ PE thô** (giữ header). Giữ native; chỉ pad 0 hàng cuối nếu lẻ. Width cố định → texture đồng nhất giữa các mẫu.
- **Kênh 2 (entropy):** entropy **TỪ CHUỖI BYTE** — chia byte thành cửa sổ **liên tiếp** (mặc định 256 byte), tính Shannon entropy mỗi khối (0–8 bit) rồi trải về đúng vị trí byte → chuẩn hóa 0–255, **cùng H×W** kênh 1. Đúng ngữ nghĩa entropy cho malware (phát hiện vùng packed/mã hóa). *Khác bản 2D cũ (cửa sổ 9×9 trên ảnh, trộn byte cách nhau `width`).*
- **Kênh 3 (tỉ lệ ASCII):** mỗi cửa sổ byte liên tiếp (mặc định 256) → tỉ lệ byte in được (0x20–0x7E) ∈ [0,1] → ×255 (tuyệt đối), **cùng H×W** kênh 1. Làm nổi vùng chuỗi/text/resource vs code/packed.
- Stack `[k1, k2, k3]` → `3×H×W`. Resize về `img_size` ở bước transform.
- **Normalize per-channel** bằng mean/std tính trên tập train (không dùng stat ImageNet RGB).
- **KHÔNG nhân bản kênh.** Chi tiết & ablation: `docs/EXPERIMENTS.md`.
- **Lưu trữ:** bản native (archive) + bản resize 224/336/448 để train. Chi tiết: `docs/ENVIRONMENT.md`.

## 5. Cấu trúc thư mục

```
DATN/
├── CLAUDE.md · README.md · requirements.txt · .gitignore
├── configs/              # YAML cho từng thí nghiệm
├── data/
│   ├── raw/              # malware/ (figshare,bazaar,rat) + benign/ — KHÔNG commit
│   ├── interim/          # nhãn, hash, split
│   ├── processed/        # ảnh 3 kênh đã resize + split
│   └── external/
├── src/
│   ├── preprocessing/    # đọc PE thô → ảnh 3 kênh, dedup, gán nhãn, split
│   ├── datasets/ · models/ · training/ · evaluation/ · utils/
├── scripts/             # collect.py, preprocess.py, train.py, evaluate.py
├── notebooks/ · experiments/ · results/ · reports/ · docs/ · tests/
```

## 6. Quy ước làm việc (cho Claude)

- **Reproducibility:** luôn set seed; ghi config mỗi run vào `experiments/`.
- **Config-driven:** đọc hyperparameter từ `configs/*.yaml`, không hard-code.
- **Không commit dữ liệu nặng / mẫu malware:** `data/raw/`, checkpoints, logs trong `.gitignore`.
- **Đặt tên run:** `{task}_{model}_{size}_{ngày}` (vd `detect_resnet50_224_20260625`).
- **Chống rò rỉ:** dedup SHA-256; biến thể/họ không vắt qua train/test (grouped split).
- **An toàn:** xử lý malware (figshare/RAT/bazaar) trong **VM cô lập**, chỉ đọc bytes, không chạy.
- **Ngôn ngữ:** tiếng Việt; code/comment có thể tiếng Anh.
- **GPU:** chạy được cả CPU lẫn GPU.
- **Phân vai môi trường:** xử lý/sinh ảnh trên **máy local (i9, trong VM cô lập)**; train trên **local RTX 4060 8GB** (việc nhẹ/224, nhiều seed) + **Google Colab** (việc nặng/448, song song). Chi tiết: `docs/ENVIRONMENT.md`.

## 7. Tiêu chí thành công

- Pipeline PE thô → ảnh 3 kênh → phát hiện nhị phân chạy end-to-end.
- So sánh ≥ 4 model (VGG16, ResNet50, DenseNet121, ConvNeXt-Tiny); báo cáo Acc/P/R/F1/ROC-AUC + confusion matrix.
- Chứng minh 2 kết luận từ **lưới hợp nhất 5×3** (5 cấu hình kênh × 3 độ phân giải): (1) composite 3 kênh > ảnh xám 1 kênh; (2) 224² ≥/≈ 336²/448² nhưng rẻ hơn.
- Split chống rò rỉ + kiểm tra thiên lệch nguồn; kết quả tái lập (cùng seed).
- (Phụ 1) phân loại họ 16 lớp (softmax, đơn nhãn) — **DONE**, macro-F1 ~0.88–0.89.
- (Phụ 2) phân loại hành vi multi-label 6 nhãn (sigmoid/BCE) — **đã train 9/9 run**, còn tổng hợp & báo cáo.

## 8. Trạng thái hiện tại

> ## ✅ ĐỒ ÁN ĐÃ BẢO VỆ THÀNH CÔNG (2026-09)
>
> Toàn bộ nội dung nghiên cứu, thực nghiệm, báo cáo và hệ thống demo đã hoàn tất và được bảo vệ.
> Repo từ đây ở trạng thái **lưu trữ / tham khảo**. Các mục dưới giữ nguyên làm hồ sơ kết quả.
>
> 👉 **Đọc `docs/PROJECT_SUMMARY.md` để có bản tổng hợp toàn dự án** (kết quả, đóng góp, hạn chế,
> bản đồ tài liệu & script, hướng phát triển).
>
> **Tổng kết quy mô:** 78 run chính (nhãn sạch) + 9 run hành vi + 3 run width native = **90 run**;
> 3 bài toán (phát hiện / phân loại họ / phân loại hành vi) + **3 nhánh mở rộng** (open-set /
> calibration / baseline & kiểm chứng ngoài) + **hệ thống demo MalVision Lab**;
> 26.241 mẫu PE đã kiểm chứng nhãn 100%.
>
> ---
>
> Cập nhật **2026-08-06**: **Toàn bộ pipeline chính đã hoàn tất, có báo cáo tổng hợp — `reports/BAO_CAO_TONG_HOP.md`.** Sau khi làm sạch nhãn (S6.3, 2026-07-27), đã **train lại toàn bộ trên nhãn sạch**: phát hiện nhị phân (12 run = 4 model × 3 seed), lưới hợp nhất 5×3 (54 run), phân loại họ 16 lớp (9 run = 3 model × 3 seed), thí nghiệm bổ sung width 448 vs 512 (3 run) — tổng **78 run**.
>
> **Phát hiện nhị phân (nhãn sạch):** F1 0,974–0,982, ROC-AUC >0,994 cả 4 model; DenseNet121 hiệu quả nhất (chính xác nhất + rẻ nhất).
>
> **Phân loại họ (16 lớp):** macro-F1 ~0,88–0,89 cả 3 model; VGG16 nhỉnh nhất nhưng đắt ~4,5× DenseNet121 (thời gian) và ~19× (tham số).
>
> **Lưới hợp nhất 5×3 (nhãn sạch) — cập nhật quan trọng so với lần chạy đầu (2026-07-07):** Kết luận 1 (kênh) giữ nguyên — composite > ảnh xám, nhân bản không thêm thông tin. Kết luận 2 (độ phân giải) **không còn tuyệt đối**: 13/15 cặp vẫn tương đương trong nhiễu, nhưng 2 cấu hình tốt nhất (`full`, `+entropy`) có 448² nhỉnh hơn 224² **có ý nghĩa thống kê** (p<0.02) — cần nêu rõ giới hạn này, không nói "224² luôn đủ" nữa.
>
> **Width 448 vs 512 (thí nghiệm bổ sung):** 448 tốt hơn 512 có ý nghĩa thống kê (p=0,0387) — củng cố quyết định `width=448`.
>
> **Bias nguồn RAT vẫn tồn tại sau làm sạch nhãn** (Δacc −6% đến −12,5%, nhất quán mọi model/seed, cả detect lẫn phân loại họ) — hạn chế thật của đặc trưng ảnh byte, ghi rõ trong báo cáo.
>
> **Nhánh hành vi multi-label (2026-08-02→06, HOÀN TẤT):** 6 nhãn, thuần MalwareBazaar — thu thập/gán nhãn 9.384 mẫu (4 nguồn: ClarAVy/Triage/Capa/VT, có bảng độ tin cậy) → sinh ảnh + split (`behavior_split_*.csv`, `channel_stats_behavior.json`) → **đã train 9/9 run** (VGG16/ResNet50/DenseNet121 × 3 seed) trong `experiments/behavior_*`. Kết quả bản bàn giao (DenseNet121 seed 42): **macro-F1 0,838 · micro-F1 0,822 · mAP 0,904 · macro-AUC 0,951**; per-role F1 từ 0,754 (stealer) đến 0,967 (worm). Đã tổng hợp vào báo cáo đầy đủ. Chi tiết: `docs/EXPERIMENT_BEHAVIOR.md`.
>
> **Nhánh open-set (2026-08-08, ĐÃ CHẠY):** phát hiện **họ lạ** (unknown family) trên model `family_densenet121` s2026, **không train lại** — trích embedding 1024-d + chấm điểm khoảng cách. Tập unknown = 4 họ bị loại khi dựng 16 lớp (Formbook/SnakeKeylogger/AgentTesla/RemcosRAT, 293 mẫu). Kết quả: **`maha` tốt nhất (AUROC 0,894; FPR@95TPR 0,203)** vs baseline `msp` (0,859; **0,687**) → khoảng cách đặc trưng giảm **3,4×** báo động giả so với ngưỡng softmax; tái lập được hiện tượng "softmax quá tự tin với đầu vào lạ". Đã xuất `results/openset/hard_samples.csv` (FP/FN/borderline). Chi tiết: `docs/EXPERIMENT_OPENSET.md`.
>
> **Nhánh calibration (2026-08-09, ĐÃ CHẠY):** hiệu chỉnh độ tin cậy model hành vi bằng **temperature scaling per-label** (6 giá trị T, fit trên val, báo cáo trên test). Model quá tự tin ở **cả 6 nhãn** (T từ 1,17 đến 2,44). Kết quả: **ECE giảm 76,4%** (0,0508 → 0,0120), Brier −8,9%, **macro-F1 không đổi** (0,8383) — vì chia logit cho T>0 không đổi dấu nên quyết định ở ngưỡng 0,5 giữ nguyên y hệt. Đã bàn giao `results/calibration/temperature.json` cho dashboard. Chi tiết: `docs/EXPERIMENT_CALIBRATION.md`.
>
> **Nhánh baseline & kiểm chứng ngoài (2026-08-18, ĐÃ CHẠY):** trả lời câu hỏi hội đồng *"có benchmark so sánh không?"*. Không dùng được EMBER làm benchmark (không phát hành PE thô) → tự dựng baseline **ClamAV** + **EMBER-features & LightGBM**, và tập kiểm chứng ngoài **URLhaus** (84 mẫu, thu sau khi train xong). Kết quả: nội bộ **LightGBM thắng** (F1 0,993 vs 0,984 của ảnh); nguồn ngoài **hai phương pháp học máy hòa nhau** (65/69 vs 64/69 sau khi bỏ nhóm ConnectWise) và **CẢ HAI đều tụt sâu** (ảnh −14,0 điểm Recall; LightGBM −23,2; ClamAV −50,1). Kết luận quan trọng: **F1 ~0,98 nội bộ KHÔNG phải hiệu năng thực tế**. Chi tiết: `docs/EXPERIMENT_BASELINE.md`.
>
> **Hệ thống demo MalVision Lab:** backend `malvision-backend/` + frontend `malvision-frontend/` (có module tra cứu VirusTotal). Hướng dẫn chạy demo trên Kali: `docs/DEMO_GUIDE.md`.
>
> **Khung nghiên cứu cho luận án:** research gap → research question → mục tiêu → literature review — bản chuẩn DUY NHẤT là **`docs/RESEARCH_FRAMING.md`** (6 gap + 4 RQ + 7 mục tiêu + lit review 5 chủ đề + bảng ánh xạ Gap→RQ→Mục tiêu→Kết quả + hạn chế hiệu lực). Đã gộp bản `RESEARCH_FRAMEWORK.md` (18/8) vào đây; file đó nay chỉ còn ghi chú chuyển hướng, **xóa bằng tay khi tiện**.
>
> **Chưa làm (ngoài phạm vi đã bảo vệ):** robustness/FGSM (S6b); calibration cho model detect & family.

- [x] Khung dự án & tài liệu
- [x] Khảo sát SOTA (`docs/SOTA_2026.md`)
- [x] Thu thập dữ liệu + dedup + gán nhãn (figshare+bazaar+RAT+benign) → labels.csv, detect_subset.csv (1.5:1), valid_*.csv
- [x] EDA + chốt `image_width=448` + lọc outlier + kiểm tra bias (S1.4)
- [x] Pipeline PE thô → ảnh 3 kênh
- [x] Dataset/DataLoader + split chống rò rỉ
- [x] Huấn luyện + lưới hợp nhất 5×3 (2 kết luận) — 54/54 run (nhãn sạch), xem `docs/EXPERIMENTS.md` §2
- [x] Đánh giá & so sánh + kiểm tra bias nguồn (S6.2)
- [x] Kiểm chứng & làm sạch nhãn toàn dataset bằng VirusTotal + ClamAV (S6.3) → `labels_clean.csv`, `docs/LABEL_VERIFICATION.md`
- [x] Train lại TẤT CẢ trên nhãn sạch (detect 12 run + lưới 54 run) + thí nghiệm width 448 vs 512 (3 run)
- [x] (Phụ 1) phân loại họ (16 lớp, tách sub-family RAT — Phương án B, `docs/EXPERIMENT_FAMILY.md`) — 9/9 run
- [x] Viết báo cáo tổng hợp DATN → `reports/BAO_CAO_TONG_HOP.md`
- [x] (Phụ 2) phân loại hành vi multi-label (6 nhãn, sigmoid/BCE) — 9/9 run; macro-F1 0,838 · mAP 0,904 (`docs/EXPERIMENT_BEHAVIOR.md`)
- [x] (Phụ 3) **Open-set — phát hiện họ lạ** (msp/knn_cos/knn_l2/maha, không train lại) — `maha` AUROC 0,894 / FPR@95TPR 0,203; `docs/EXPERIMENT_OPENSET.md`
- [x] (Phụ 4) **Calibration — temperature scaling per-label** cho model hành vi — ECE −76,4%, macro-F1 không đổi; `docs/EXPERIMENT_CALIBRATION.md`
- [x] (Phụ 5) **Baseline & kiểm chứng ngoài** — ClamAV / EMBER+LightGBM / URLhaus; `docs/EXPERIMENT_BASELINE.md`
- [x] **Hệ thống demo MalVision Lab** (backend + frontend + VirusTotal) — `docs/DEMO_GUIDE.md`
- [x] XAI Grad-CAM (`scripts/gradcam.py`, mode `red`/`jet`, dùng chung cho cả 3 model)
- [x] Dashboard bàn giao model — 3 gói `dashboard_handoff*`, đã bổ sung hệ số hiệu chỉnh (`docs/MODEL_HANDOFF.md` §7)
- [x] Khung nghiên cứu cho luận án (gap → RQ → mục tiêu → literature review) — `docs/RESEARCH_FRAMING.md`
- [x] **Bảo vệ đồ án tốt nghiệp** (2026-09)
- [ ] (Ngoài phạm vi) robustness/FGSM (S6b); calibration cho model detect & family

> Lộ trình: `docs/ROADMAP.md` · Task: `docs/BACKLOG.md` · Thí nghiệm: `docs/EXPERIMENTS.md` · Môi trường: `docs/ENVIRONMENT.md` · SOTA: `docs/SOTA_2026.md` · Báo cáo: `reports/BAO_CAO_TONG_HOP.md`.
>
> **Nhánh mở rộng:** open-set `docs/EXPERIMENT_OPENSET.md` · calibration `docs/EXPERIMENT_CALIBRATION.md` · khung nghiên cứu `docs/RESEARCH_FRAMING.md`.
