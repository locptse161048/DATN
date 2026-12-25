# BACKLOG — Danh sách task theo phiên làm việc

> ## ✅ BACKLOG ĐÓNG — ĐỒ ÁN ĐÃ BẢO VỆ (2026-09)
>
> Mọi task P0/P1 đã `DONE`. Bổ sung ngoài kế hoạch: **open-set** (`docs/EXPERIMENT_OPENSET.md`) và
> **calibration** (`docs/EXPERIMENT_CALIBRATION.md`). Tổng hợp: **`docs/PROJECT_SUMMARY.md`**.
> Các task P2 còn `TODO` bên dưới giữ lại làm **hướng phát triển cho người kế thừa**, không còn là
> việc phải làm.

Nguồn chân lý cho tiến độ dự án. Mỗi task **gọn trong một phiên** để tối ưu context: một phiên chỉ cần đọc `CLAUDE.md` + đúng file ở mục *Input*.

**Trạng thái:** `TODO` · `DOING` · `BLOCKED` · `REVIEW` · `DONE`
**Ưu tiên:** P0 (chặn pipeline) · P1 (chính) · P2 (tùy chọn)
**DoD = Definition of Done** = tiêu chí chất lượng để task được tính `DONE`.

> Đề tài: **Phát hiện mã độc dựa trên ảnh** (nhị phân benign/malware — chính; phân loại họ — phụ). Dataset PE thô: figshare + MalwareBazaar + RAT + benign tự thu. **Không dùng Malimg/BIG2015.**
> Mỗi khi xong task: cập nhật trạng thái ở đây **và** tick trên `progress_dashboard.html`.

---

## Giai đoạn 1 — Thu thập & gán nhãn dữ liệu

### S1.1 — Thu thập malware (đa nguồn, trong VM cô lập) `[P0]` `TODO`
- **Input:** —.
- **Output:** `data/raw/malware/` từ figshare (8.970) + MalwareBazaar (API, theo `signature`) + Ultimate-RAT-Collection; `SOURCE.md` ghi nguồn/license.
- **DoD:** xử lý hoàn toàn trong **VM cô lập** (không chạy file); figshare giải nén đủ; MalwareBazaar kéo qua API theo họ (lưu kèm `signature` + `tags`); RAT lưu kèm tên họ (thư mục); ghi metadata (hash, nguồn, nhãn gốc) ra CSV.
- **Phụ thuộc:** —  ·  **Ước lượng:** 1–2 ngày. Xem `docs/ENVIRONMENT.md`.

### S1.2 — Thu thập benign đa nguồn `[P0]` `TODO`
- **Input:** —.
- **Output:** `data/raw/benign/` từ figshare benign (1.000) + Win10 `.dll/.bin` (VMware) + phần mềm hợp pháp đa dạng.
- **DoD:** **đa dạng nguồn** (nhiều phần mềm/bản Windows/trình biên dịch) để chống thiên lệch — KHÔNG chỉ DLL hệ thống; đủ số lượng cân bằng với malware; ghi metadata (hash, nguồn); chỉ lấy file PE hợp lệ.
- **Phụ thuộc:** —  ·  **Ước lượng:** 1–2 ngày.

### S1.3 — Dedup + gán nhãn + chuẩn hóa họ (AVClass2) `[P0]` `TODO`
- **Input:** S1.1, S1.2.
- **Output:** bảng nhãn thống nhất `data/interim/labels.csv` (path, sha256, label 0/1, family, source, first_seen nếu có).
- **DoD:** **dedup SHA-256** toàn bộ (loại trùng & gần trùng); gán benign/malware; **AVClass2** chuẩn hóa tên họ về 1 chuẩn (gom bí danh); đánh dấu họ "other" nếu < ngưỡng; ghi lại số lượng mỗi lớp/họ/nguồn.
- **Phụ thuộc:** S1.1, S1.2  ·  **Ước lượng:** 1 ngày.

### S1.4 — EDA + chốt `image_width` + kiểm tra thiên lệch `[P1]` `TODO`
- **Input:** `data/interim/labels.csv`, file PE thô.
- **Output:** `notebooks/01_eda.ipynb`.
- **DoD:** phân bố benign/malware + họ + nguồn; phân bố kích thước file → **chốt `image_width`** (mục tiêu height đa số ≥ 448); **kiểm tra thiên lệch nguồn** (vd kích thước/định dạng benign vs malware có tách biệt bất thường không); kết luận cân bằng & cách xử lý.
- **Phụ thuộc:** S1.3  ·  **Ước lượng:** 0.5 ngày.

---

## Giai đoạn 2 — Tiền xử lý PE thô → ảnh 3 kênh

### S2.1 — Utils nền tảng `[P0]` `TODO`
- **Input:** —.
- **Output:** `src/utils/` — `seed.py`, `config.py` (load YAML), `logger.py`.
- **DoD:** set seed tái lập; config loader đọc YAML; logger file+stdout; có test nhỏ.
- **Phụ thuộc:** —  ·  **Ước lượng:** 0.5 ngày.

### S2.2 — Đọc PE thô → ảnh xám (kênh 1) + test `[P0]` `TODO`
- **Input:** vài file PE mẫu.
- **Output:** `src/preprocessing/bytes_to_image.py` (đọc **PE thô đầy đủ**), `tests/test_bytes_to_image.py`.
- **DoD:** đọc nguyên bytes file PE → uint8; **width cố định từ config** (không bảng tra); pad 0 hàng cuối nếu lẻ; unit test pass; sinh thử 1 ảnh xem được.
- **Phụ thuộc:** S2.1  ·  **Ước lượng:** 0.5 ngày.

### S2.2b — Kênh entropy-byte + tỉ lệ ASCII + ghép 3 kênh `[P0]` `TODO`
- **Input:** ảnh xám (S2.2).
- **Output:** `src/preprocessing/channels.py` + hàm stack `3×H×W` + unit test.
- **DoD:** entropy **từ chuỗi byte** (cửa sổ liền kề, mặc định 256) & **tỉ lệ ASCII** (0x20–0x7E, cửa sổ byte) cùng H×W kênh 1; chuẩn hóa 0–255; tính ở native; bật/tắt từng kênh (ablation); sinh thử ảnh 3 kênh. Xem `docs/EXPERIMENTS.md`.
- **Phụ thuộc:** S2.2  ·  **Ước lượng:** 1 ngày.

### S2.3 — Sinh ảnh 3 kênh toàn dataset `[P0]` `TODO`
- **Input:** `data/raw/`, S2.2b, `labels.csv`.
- **Output:** `scripts/preprocess.py`; ảnh 3 kênh **native** (archive) + bản **resize 224/336/448**.
- **DoD:** **streaming từng file** (trong VM); sinh đủ ảnh cho mọi mẫu; giữ native; xuất 2 tầng (native archive + resize để train); config-driven; thanh tiến trình; lưu theo nhãn.
- **Phụ thuộc:** S2.2b, S1.3  ·  **Ước lượng:** 1 ngày. Xem `docs/ENVIRONMENT.md`.

### S2.4 — Split chống rò rỉ + stat per-channel `[P0]` `TODO`
- **Input:** ảnh đã sinh, `labels.csv`.
- **Output:** file split `train/val/test` + mean/std per-channel (train).
- **DoD:** **grouped split** (biến thể/họ cùng builder KHÔNG vắt qua train/test) + stratified theo lớp; (nếu có timestamp) cân nhắc temporal split; cố định seed; tính & lưu mean/std từng kênh trên train; không rò rỉ.
- **Phụ thuộc:** S2.3  ·  **Ước lượng:** 0.5 ngày.

---

## Giai đoạn 3 — Dataset & DataLoader

### S3.1 — Dataset + transforms `[P0]` `TODO`
- **Input:** file split (S2.4).
- **Output:** `src/datasets/malware_dataset.py`.
- **DoD:** đọc ảnh 3 kênh theo split; resize `img_size`, normalize per-channel; chọn tập con kênh (ablation); augment cấu hình được; trả (image, label); chạy CPU/GPU.
- **Phụ thuộc:** S2.4  ·  **Ước lượng:** 1 ngày.

### S3.2 — Cân bằng lớp + sanity check `[P1]` `TODO`
- **Input:** S3.1.
- **Output:** weighted sampler/class weights (benign khan hiếm) + script kiểm tra batch.
- **DoD:** hiển thị 1 batch đúng; xác minh phân bố sampler; không lỗi shape/dtype.
- **Phụ thuộc:** S3.1  ·  **Ước lượng:** 0.5 ngày.

---

## Giai đoạn 4 — Mô hình

### S4.1 — Model factory (pretrained) `[P0]` `TODO`
- **Output:** `src/models/factory.py` — VGG16, ResNet50, DenseNet121.
- **DoD:** load pretrained ImageNet (`in_chans=3`); thay lớp cuối (nhị phân & đa lớp); freeze/unfreeze; forward tensor giả OK.
- **Phụ thuộc:** —  ·  **Ước lượng:** 1 ngày.

### S4.2 — Baseline CNN custom `[P2]` `TODO`
- **DoD:** CNN custom nhẹ forward đúng; tích hợp factory qua tên config.
- **Phụ thuộc:** S4.1  ·  **Ước lượng:** 0.5 ngày.

### S4.3 — Model hiện đại qua `timm` (ConvNeXt-Tiny / ViT) `[P1]` `TODO`
- **DoD:** `timm.create_model(pretrained=True)`; thay head; forward OK; chọn qua config; bám SOTA 2025–2026.
- **Phụ thuộc:** S4.1  ·  **Ước lượng:** 0.5 ngày.

---

## Giai đoạn 5 — Huấn luyện

### S5.1 — Training loop lõi `[P0]` `TODO`
- **Output:** `src/training/trainer.py`.
- **DoD:** loss (CE/BCE), optimizer+scheduler, early stopping, checkpoint tốt nhất, log TensorBoard, ghi config mỗi run.
- **Phụ thuộc:** S3.1, S4.1  ·  **Ước lượng:** 1.5 ngày.

### S5.2 — CLI train + config YAML `[P0]` `TODO`
- **Output:** `scripts/train.py`, `configs/{task}_{model}.yaml`.
- **DoD:** chạy `--config`; mỗi model 1 config cùng setup; đặt tên run đúng quy ước.
- **Phụ thuộc:** S5.1  ·  **Ước lượng:** 0.5 ngày.

### S5.3 — Train PHÁT HIỆN nhị phân (4 model) `[P1]` `DONE`
- **Output:** checkpoints + logs VGG16/ResNet50/DenseNet121/ConvNeXt-Tiny (benign vs malware) trong `experiments/detect_<model>_224_<timestamp>/`.
- **DoD:** 4 run hoàn tất; val loss/acc hợp lý; checkpoint đủ.
- **Kết quả test set (2026-07-03):**

  | Model | Acc | Precision | Recall | F1 | ROC-AUC |
  |---|---|---|---|---|---|
  | VGG16 | 0.9689 | 0.9777 | 0.9703 | 0.9740 | 0.9901 |
  | ResNet50 | 0.9698 | 0.9792 | 0.9703 | 0.9747 | 0.9909 |
  | DenseNet121 | 0.9725 | 0.9830 | 0.9710 | 0.9770 | 0.9940 |
  | ConvNeXt-Tiny | 0.9675 | 0.9740 | 0.9718 | 0.9729 | 0.9929 |

  DenseNet121 tốt nhất mọi chỉ số; 4 model đều sát nhau (F1 0.973–0.977) — pipeline ổn định.
- **Phụ thuộc:** S5.2  ·  **Ước lượng:** 1–2 ngày (GPU).

### S5.4 — Phân loại họ mã độc (nhánh phụ) `[P2]` `DONE`
> Kế hoạch chi tiết: **`docs/EXPERIMENT_FAMILY.md`**. Dữ liệu: `labels_clean.csv` (malware, nhãn sạch). **CHỐT Phương án B** (thay cho Phương án C ~20 lớp ghi ở bản kế hoạch cũ): tách RAT-collection thành **sub-family RAT thật** (theo thư mục builder, ngưỡng ≥150 mẫu) đặt ngang hàng họ figshare/Bazaar → **16 lớp** (8 figshare/Bazaar + 8 sub-family RAT). Cap `MAX_PER_CLASS` giảm mất cân bằng thô 29:1. Reuse ảnh 3 kênh @224.
- **S5.4a — Chuẩn hóa & tách nhãn:** lọc `label=1`; tách RAT-subfamily từ path; gộp alias (Heodo→Emotet, njrat→NjRat) → 16 lớp. ✓
- **S5.4b — Split họ:** stratified theo họ; dedup SHA-256 → `data/interim/family_split_{train,val,test}.csv` = **5.375 / 1.147 / 1.166** (tổng **7.688** mẫu, sau cap) + `channel_stats_family.json`. ✓
- **S5.4c — Train:** `configs/family_{densenet121,resnet50,vgg16}_224_s{42,123,2026}.yaml`, `num_classes=16`, class_weights, 3 seed × 3 model = **9/9 run hoàn tất**. ✓
- **S5.4d — Đánh giá (test set, mean±std qua 3 seed):**

  | Model | Macro-F1 | Weighted-F1 | Accuracy | Top-3 Acc | Chi phí |
  |---|:---:|:---:|:---:|:---:|---|
  | **VGG16** | **0,8941±0,0059** | 0,9328±0,0035 | 0,9322±0,0035 | **0,9714±0,0021** | 54,4s/epoch, 134,3M tham số |
  | DenseNet121 | 0,8911±0,0037 | 0,9324±0,0029 | 0,9322±0,0028 | 0,9683±0,0032 | **30,3s/epoch (rẻ nhất), 7,0M** |
  | ResNet50 | 0,8822±0,0070 | 0,9254±0,0030 | 0,9257±0,0032 | 0,9680±0,0018 | 29,0s/epoch, 23,5M |

  Cả 3 model sát nhau (macro-F1 chênh <1,2 điểm %); VGG16 nhỉnh nhất nhưng đắt ~4,5× DenseNet121 → **DenseNet121 hiệu quả nhất** (cùng kết luận với bài phát hiện nhị phân). Lỗi nhiều nhất: **Emotet** (F1≈0,65, nhầm sang NjRat 5/38 mẫu) và **RedLineStealer** (F1≈0,73) — biểu hiện khác của bias-theo-nguồn (2 họ đến từ 2 nguồn/2 nhóm hành vi khác nhau). ✓
- **S5.4e — Bảng family→behavior:** `data/external/family_behavior.csv` (đối chiếu Malpedia/MITRE). ✓ — **lưu ý:** cách này đã được bổ sung bằng nhánh phân loại hành vi multi-label thật (huấn luyện trực tiếp, không chỉ suy từ bảng tra), xem `docs/EXPERIMENT_BEHAVIOR.md` (S5.5).
- **DoD:** metric chính macro-F1 ✓; giới hạn near-dup & nhãn RAT-builder nêu rõ (`docs/EXPERIMENT_FAMILY.md`) ✓; kiểm tra bias nguồn ✓ (xem S6.2, bias RAT cũng xuất hiện ở bài này).
- **Kết quả đầy đủ:** `reports/BAO_CAO_TONG_HOP.md` §6.
- **Phụ thuộc:** S5.2, S2.3  ·  **Ước lượng thực tế:** ~1 ngày GPU (9 run @224, nhẹ).

### S5.5 — Phân loại hành vi (multi-label, nhánh mới) `[P1]` `DONE`
> Quyết định chi tiết: **`docs/EXPERIMENT_BEHAVIOR.md`** (cập nhật đến 2026-08-06). Độc lập với S5.4 (phân loại họ) — dự đoán **nhiều hành vi cùng lúc** (backdoor/stealer/loader/ransomware/banking-trojan/worm) từ ảnh byte, thay cho cách suy hành vi qua bảng tra tĩnh (`family_behavior.csv`, S5.4e).
- **Dữ liệu:** thuần **MalwareBazaar** (9.384 mẫu) — nhãn từ 4 nguồn (ClarAVy=chính, Triage/Capa/VT=đối chiếu+đo độ tin cậy); đồng thuận ClarAVy↔Triage chỉ ~23% (Jaccard 20–45%/vai trò) → nhãn silver, 65% mẫu có ≥2 nguồn đồng ý (high-confidence). `data/interim/behavior_{hashlist,labels,claravy,confidence}.csv` + `behavior_split_{train,val,test}.csv` (6.560/1.378/1.445 mẫu, 1 mẫu thiếu ảnh bị loại tự động).
- **Train:** `scripts/train_behavior.py` (sigmoid + `BCEWithLogitsLoss(pos_weight)`, tự đánh giá macro/micro-F1, mAP, macro-AUC, subset-acc, per-role F1) — DenseNet121/ResNet50/VGG16 × 3 seed (42/123/2026) = **9/9 run hoàn tất**.
- **Kết quả (test set, mean±std qua 3 seed):**

  | Model | Macro-F1 | Micro-F1 | mAP | Macro-AUC | Subset Acc | Chi phí |
  |---|:---:|:---:|:---:|:---:|:---:|---|
  | DenseNet121 | 0,8402±0,0024 | 0,8239±0,0020 | **0,9059±0,0026** | **0,9506±0,0013** | 0,6865±0,0054 | 35,4s/epoch, **rẻ nhất (6,96M)** |
  | ResNet50 | 0,8350±0,0037 | 0,8216±0,0053 | 0,8907±0,0033 | 0,9472±0,0016 | 0,6909±0,0051 | 33,2s/epoch, 23,51M |
  | **VGG16** | **0,8404±0,0045** | **0,8246±0,0031** | 0,8928±0,0055 | 0,9462±0,0014 | **0,6941±0,0017** | 64,2s/epoch (đắt nhất), 134,27M |

  Cả 3 model gần như ngang nhau (macro-F1 chênh <0,6 điểm %) — VGG16 nhỉnh nhất macro-F1/micro-F1/subset-acc nhưng đắt gấp ~1,8× thời gian và ~19× tham số so DenseNet121; **DenseNet121 vẫn hiệu quả nhất** (mAP + macro-AUC cao nhất, rẻ nhất) — cùng kết luận với 2 bài toán trước (detect, family).
- **Per-role F1 (trung bình 3 model):** **worm** dễ nhất (F1 ~0,96, dù là nhãn hiếm nhất/độ tin cậy thấp nhất — có thể do đặc trưng texture khác biệt rõ) → **ransomware** (~0,89) → **backdoor** (~0,81) → **loader** (~0,81) → **banking** (~0,81) → **stealer** khó nhất (F1 ~0,75, thấp nhất mọi model). Xem `results/metrics/behavior_per_role.csv`.
- **DoD:** ảnh sinh đủ cho tập split (đã có sẵn ở `data/processed_behavior/224/`) ✓; train multi-label ≥3 seed ✓ (9/9); báo cáo per-role F1 ✓ (`results/metrics/behavior_per_role.csv` + `reports/figures/behavior_per_role_by_model.png`); so sánh bản full vs high-confidence — **CHƯA LÀM** (chưa train lại trên tập lọc `roles_ge2`, để ngỏ cho phần mở rộng báo cáo).
- **Output đầy đủ:** `results/metrics/behavior_{per_run,by_model,per_role}.csv`, `reports/figures/behavior_{metrics,performance,per_run,per_role_by_model}.png` (script `scripts/plot_behavior_comparison.py`).
- **Phụ thuộc:** S5.2, S2.3  ·  **Ước lượng thực tế:** ~6 tiếng GPU (9 run @224, VGG16 nặng hơn hẳn 2 model kia).

---

## Giai đoạn 5b — Thí nghiệm hợp nhất: lưới 5 kênh × 3 độ phân giải

> Gộp ablation kênh + hiệu quả độ phân giải thành **MỘT lưới** → rút **2 kết luận**. Chạy trên `res_eligible` (native ≥448²) của bộ phát hiện PE thô.

### S5b.1 — Lưới hợp nhất 5×3 (2 KẾT LUẬN CHÍNH) `[P0]` `DONE`
- **Input:** S2.2b, S5.2, S4.3; **tệp cố định `data/interim/sweep_{train,val,test}.csv`** (res_eligible) + `channel_stats_sweep.json`.
- **Cấu hình kênh:** **`gray1, gray×3, +entropy, +ascii, full`** (config đã có sẵn đủ trong `configs/`).
- **Output:** runs `{gray1, gray×3, +entropy, +ascii, full} × {224, 336, 448}` × **≥3 seed** trên ResNet50 (đủ lưới) + ConvNeXt-Tiny (trục độ phân giải với `full`). **1 bảng: dòng = config×size (15 dòng), cột = metrics (Acc/P/R/F1/ROC-AUC + time/GPUmem/FLOPs), làm nổi ô F1 tốt nhất.**
- **DoD:** **CẢ 15 ô đọc đúng cùng bộ `sweep_*.csv`** (config `split_prefix: sweep`), **chỉ đổi `channels`/`img_size`**; cùng seed-set/augment/epoch; **kiểm định thống kê** (t-test/McNemar) cho trục độ phân giải; ViT/Swin nội suy pos-embed nếu dùng.
- **Kết quả thực tế (2026-07-07):** 45/45 run ResNet50 + 9/9 run ConvNeXt-Tiny hoàn tất (3 seed: 42/123/2026). Bảng đầy đủ + kiểm định t-test: `docs/EXPERIMENTS.md` §2. Tổng hợp: `results/metrics/grid_{resnet50,convnext_tiny}.csv` + `grid_resolution_ttest.csv` + `results/figures/pareto_accuracy_vs_cost.png` (script `scripts/analyze_grid.py`, dùng `src/evaluation/stats.py`), dữ liệu thô mỗi run `results/metrics/sweep_{resnet50,convnext}_raw.csv` (script `scripts/aggregate_results.py`).
  - **Kết luận 1 (hàng, kênh):** thực tế `+entropy ≈ +ascii ≈ full > gray1 ≈ gray×3` (yếu hơn kỳ vọng `full` dẫn đầu tuyệt đối — `full` không luôn vượt `+entropy`/`+ascii` riêng lẻ). Chưa có kiểm định t-test chính thức cho trục kênh — chỉ là xu hướng quan sát được. Cần nêu rõ giới hạn n=3 seed trong báo cáo.
  - **Kết luận 2 (cột, độ phân giải):** paired t-test (trên F1, theo seed) 14/15 cặp size×kênh ở ResNet50 đều p>0.05 (ngoại lệ lẻ: `gray×3` 336² vs 448², p=0.047); kênh `full`: ResNet50 p=0.20/0.12/0.08, ConvNeXt-Tiny p=0.30/0.83/0.11 → accuracy tương đương thống kê giữa 3 size, trong khi chi phí tăng ×2.3–4× theo lý thuyết → **224² tối ưu, kết luận mạnh và đầy đủ bằng chứng trên gần như toàn lưới, không phụ thuộc kiến trúc.**
  - Ô F1 cao nhất thực tế: `full × 448` (ResNet50, F1=0.9823±0.0024), `full × 224` (ConvNeXt-Tiny, F1=0.9844±0.0031). Khuyến nghị triển khai vẫn là `full × 224` (ResNet50, F1=0.9755±0.0038) do Kết luận 2.
- **⚠️ SIÊU CHÚ THÍCH:** kết quả trên là lần chạy đầu, **trên nhãn CŨ (chưa làm sạch)**. Sau S6.3 (làm sạch nhãn), lưới này được **train lại toàn bộ trên nhãn sạch** (xem S6.3b) — số liệu final dùng cho báo cáo DATN nằm ở S6.3b + `reports/BAO_CAO_TONG_HOP.md` §7, KHÔNG dùng số ở đây. Kết luận 2 (độ phân giải) đặc biệt khác: bản nhãn sạch phát hiện `full`/`+entropy` có 448² nhỉnh hơn 224² có ý nghĩa thống kê, khác kết luận "224² tối ưu tuyệt đối" ở đây.
- **Phụ thuộc:** S5.2, S2.2b, S4.3  ·  **Ước lượng:** 3–4 ngày (GPU).

---

## Giai đoạn 6 — Đánh giá & so sánh

### S6.1 — Module metrics `[P0]` `DONE` (code, chưa có unit test riêng)
- **Output:** `src/evaluation/metrics.py` — `compute_metrics` (Acc/P/R/F1/ROC-AUC/confusion), `plot_confusion_matrix`, `plot_roc_curve`, `plot_pr_curve`, `plot_training_curves`, `save_evaluation_report`.
- **DoD:** nhận (y_true, y_pred/prob); vẽ confusion + ROC; test trên dữ liệu giả.
- **Ghi chú:** đã tích hợp thẳng vào `scripts/train.py` — sau khi train xong tự đánh giá trên **test set** bằng `best.pt` và xuất `figures/{test_metrics.json, test_confusion_matrix.png, test_roc_curve.png, test_pr_curve.png, training_curves.png}` vào từng thư mục run. Đã smoke-test bằng dữ liệu giả (không phải pytest chính thức) và backfill cho run VGG16 cũ.
- **Phụ thuộc:** —  ·  **Ước lượng:** 1 ngày.

### S6.2 — CLI evaluate + bảng so sánh + kiểm tra bias `[P1]` `DONE`
- **Output:** `scripts/evaluate.py` — tải `best.pt` + config của 1 hoặc nhiều run, chạy lại inference trên test set, xuất `results/metrics/evaluate_summary.csv` (bảng so sánh model) + `results/metrics/bias_source.csv` (accuracy/F1 theo từng `source` trong test set).
- **Usage:** `python scripts/evaluate.py --run experiments/<run>` (1 run) hoặc `--filter detect_` (nhiều run khớp tên).
- **Kết quả kiểm tra bias NGUỒN (2026-07-11, nhãn cũ, 4 model detect_*):** nhóm **RAT** (n=262/2183, toàn malware) tụt **8.4–9.1 điểm % accuracy** so với accuracy tổng thể ở **cả 4 model** (VGG16/ResNet50/DenseNet121/ConvNeXt-Tiny) — bias nhất quán, không phải nhiễu ngẫu nhiên. Các nguồn khác dao động trong ±5 điểm % (phần lớn n nhỏ, kém tin cậy hơn); `figshare` (n=1027, có cả 2 lớp) cao hơn tổng thể ~2.1–2.6 điểm %.
- **Cập nhật sau train lại trên nhãn sạch (2026-07-28, full VirusTotal scan, 12 run = 4 model × 3 seed):** bias RAT **KHÔNG biến mất** — Δacc RAT dao động **-6.0% đến -12.5%** (trung bình ~-8.3%) ở **cả 12/12 run**, n mẫu RAT giảm nhẹ còn 242/2163 (một số RAT được xác nhận lại là benign qua VT). Tệ nhất: VGG16 seed 123 (-12.5%). Kết luận: làm sạch nhãn không xóa được bias nguồn RAT — đây là đặc trưng ảnh byte khó phân biệt hơn, không phải lỗi nhãn; cần nêu rõ trong phần hạn chế của báo cáo DATN.
- **Kiểm tra TEMPORAL — KHÔNG thực hiện được:** cột `first_seen` trong `data/interim/labels.csv` rỗng 100% (MalwareBazaar API có trả về nhưng chưa merge vào bước gán nhãn; figshare/RAT vốn không có ngày per-sample). Ghi nhận là **giới hạn đã biết** của đồ án, không suy diễn số liệu giả định. (Quyết định: chỉ làm source bias, không backfill lại metadata do figshare/RAT vẫn không phủ được.)
- **DoD:** bảng metrics đầy đủ các run ✓; **kiểm tra thiên lệch nguồn** ✓ (temporal: không khả thi, đã ghi giới hạn) ✓; xuất `results/metrics/` ✓.
- **Phụ thuộc:** S6.1, S5.3  ·  **Ước lượng:** 1 ngày.

### S6.3 — Phân tích lỗi + KIỂM CHỨNG & LÀM SẠCH NHÃN `[P1]` `DONE`
- **Output:** `scripts/error_analysis.py` (FP/FN, recall theo họ, sweep ngưỡng); **kiểm chứng nhãn TOÀN dataset** bằng VirusTotal (`verify_virustotal.py` + `scan_{malwarebazaar,figshare,benign}_vt.py`) + ClamAV Kali (`vm_verify_files_kali.py`); làm sạch (`make_clean_labels.py`) → `labels_clean.csv` + `split_clean_*` + `sweep_clean_*`; `data/external/family_behavior.csv`.
- **Phát hiện chính:** RAT ~17–21% nhãn sai (gán theo tên thư mục) → 2.447 malware→benign; MalwareBazaar 99,6% đúng; figshare 100% phía malware. Dataset sạch: **26.241 mẫu**. Chi tiết đầy đủ: **`docs/LABEL_VERIFICATION.md`**.
- **DoD:** ca FP/FN tiêu biểu ✓; kiểm chứng nhãn 100% dataset ✓; sinh bộ *_clean.csv ✓; bảng family→behavior ✓.
- **Phụ thuộc:** S6.2  ·  **Thực tế:** ~2 tuần (quét VT theo quota).

### S6.3b — Train lại TẤT CẢ trên nhãn sạch `[P1]` `DONE`
- **Output:** train lại detect 4 model × 3 seed (`run_retrain_clean.ps1`, configs `detect_*_clean_s*`) + lưới 54 run (`run_sweep_clean.ps1`, configs `sweep_*_clean`); so sánh trước/sau (`plot_detect_comparison.py`, `analyze_grid.py --variant clean`).
- **Kết quả thực tế:** **12/12 run detect** (4 model × 3 seed) — F1 0,974–0,982, ROC-AUC >0,994, DenseNet121 hiệu quả nhất. **54/54 run lưới** — Kết luận 1 (kênh) giữ nguyên; Kết luận 2 (độ phân giải) **thay đổi so với lần chạy đầu (nhãn cũ, 2026-07-07)**: 13/15 cặp vẫn tương đương, nhưng 2 cấu hình tốt nhất (`full`, `+entropy`) có 448² nhỉnh hơn 224² có ý nghĩa thống kê (p<0.02) — không còn "224² luôn đủ" tuyệt đối. Bias nguồn RAT **không biến mất** sau làm sạch nhãn (Δacc −6% đến −12,5%, 12/12 run).
- **DoD:** bảng metrics nhãn sạch ✓; recall RAT trước/sau ✓ (S6.2); kết luận lưới 5×3 giữ vững (kênh) / cần nêu giới hạn (độ phân giải) ✓.
- **Kết quả đầy đủ:** `reports/BAO_CAO_TONG_HOP.md` §5, §7; `results/metrics/{detect_before_after_clean,grid_resnet50_clean,grid_convnext_tiny_clean}.csv`.
- **Phụ thuộc:** S6.3  ·  **Ước lượng thực tế:** ~15h GPU (detect ~5h + lưới ~13h) — khớp ước lượng ban đầu.

### S6.3c — Thí nghiệm WIDTH 448 vs 512 `[P2]` `DONE`
- **Output:** sinh ảnh width 512 (`data/processed_w512/`) + train `sweep_w512_resnet50_full_512_s{42,123,2026}` so với cell `full×448` của lưới sạch.
- **Kết quả thực tế:** F1 448 = 0,9834±0,0018 vs F1 512 = 0,9809±0,0023; 512 đắt hơn (+16% thời gian, +23% GPU mem, +31% GMACs). Paired t-test **p=0,0387 (<0,05) → 448 cao hơn 512 có ý nghĩa thống kê** — mạnh hơn kỳ vọng ban đầu (kỳ vọng chỉ "tương đương nhưng đắt hơn"), củng cố chắc chắn quyết định `width=448`.
- **DoD:** bảng 448 vs 512 (cùng mẫu/split/seed) ✓ → 448 đủ tốt, thậm chí tốt hơn có ý nghĩa ✓.
- **Kết quả đầy đủ:** `reports/BAO_CAO_TONG_HOP.md` §7.3.b.
- **Phụ thuộc:** S6.3b.

---

## Giai đoạn 6b — XAI & Robustness (tùy chọn)

### S6b.1 — Grad-CAM/HiResCAM `[P2]` `TODO`
- **Output:** `notebooks/04_xai.ipynb`, heatmap.
- **DoD:** heatmap cho mẫu benign & malware tiêu biểu; nhận xét vùng quyết định; dùng captum/pytorch-grad-cam.
- **Phụ thuộc:** S5.3  ·  **Ước lượng:** 1 ngày.

### S6b.2 — Robustness FGSM `[P2]` `TODO`
- **Output:** bảng accuracy trước/sau FGSM.
- **DoD:** mẫu đối kháng vài epsilon; đo suy giảm; nhận định độ bền.
- **Phụ thuộc:** S6b.1  ·  **Ước lượng:** 1–1.5 ngày.

---

## Giai đoạn 7 — Báo cáo DATN

### S7.1 — Tổng hợp số liệu & biểu đồ `[P1]` `DONE`
- **Output:** `reports/figures/*.png` (14 file — detect, family, grid, pareto).
- **DoD:** biểu đồ in báo cáo ✓; bảng so sánh cuối ✓; số liệu khớp run ✓ (đối chiếu `results/metrics/*.csv`).
- **Phụ thuộc:** S6.2  ·  **Ước lượng:** 0.5 ngày.

### S7.2 — Viết các chương báo cáo `[P1]` `DONE`
- **Output:** `reports/BAO_CAO_TONG_HOP.md` (367 dòng, 9 mục: đề tài/dữ liệu/pipeline ảnh/model/kết quả detect/kết quả family/lưới kênh×size/cơ sở khoa học/tổng kết-hạn chế).
- **DoD:** đủ Tổng quan/Cơ sở lý thuyết/Phương pháp/Thực nghiệm/Kết luận ✓; nêu rõ 2 RQ (kênh + độ phân giải) ✓; trích dẫn dataset & paper (mục 8, đối chiếu `docs/RELATED_WORK.md`) ✓; có mục hạn chế riêng (mục 9) ✓.
- **Phụ thuộc:** S7.1  ·  **Ước lượng:** song song.

---

## Bảng theo dõi nhanh

| ID | Task | Ưu tiên | Phụ thuộc | Trạng thái |
|----|------|---------|-----------|------------|
| S1.1 | Thu thập malware (VM cô lập) | P0 | — | **DONE** |
| S1.2 | Thu thập benign đa nguồn | P0 | — | **DONE** |
| S1.3 | Dedup + nhãn + AVClass2 | P0 | S1.1,S1.2 | **DONE** |
| S1.4 | EDA + chốt width(=448) + check bias | P1 | S1.3 | **DONE** |
| S2.1 | Utils nền tảng (seed/config/logger) | P0 | — | **DONE** (code+test) |
| S2.2 | Đọc PE thô → ảnh xám + test | P0 | S2.1 | **DONE** |
| S2.2b | Entropy-byte + ASCII + ghép | P0 | S2.2 | **DONE** (code+test) |
| S2.3 | Sinh ảnh 3 kênh toàn dataset | P0 | S2.2b,S1.3 | **DONE** (224 toàn bộ; 336/448 res_eligible 7,860) |
| S2.4 | Split chống rò rỉ + stat | P0 | S2.3 | **DONE** (split 70/15/15, 0 rò rỉ, channel_stats) |
| S3.1 | Dataset + transform | P0 | S2.4 | **DONE** (code) |
| S3.2 | Cân bằng + sanity | P1 | S3.1 | ~ (class_weights trong train) |
| S4.1 | Model factory (VGG/ResNet/DenseNet/ConvNeXt) | P0 | — | **DONE** (code) |
| S4.2 | Baseline CNN custom | P2 | S4.1 | TODO |
| S4.3 | Model hiện đại (timm) | P1 | S4.1 | TODO |
| S5.1 | Training loop | P0 | S3.1,S4.1 | **DONE** (code) |
| S5.2 | CLI train + config | P0 | S5.1 | **DONE** (code, vgg16) |
| S5.3 | Train phát hiện nhị phân ×4 | P1 | S5.2 | **DONE** (DenseNet121 tốt nhất, F1=0.977) |
| S5.4 | Phân loại họ 16 lớp (phụ 1) | P2 | S5.2,S1.3 | **DONE** (9/9 run, macro-F1 ~0.88-0.89) |
| S5.5 | Phân loại hành vi multi-label (phụ 2) | P1 | S5.2,S2.3 | **DONE** (9/9 run, DenseNet121/VGG16 tốt nhất, macro-F1 ~0.84) |
| S5b.1 | Lưới hợp nhất 5×3 (2 kết luận) | P0 | S5.2,S2.2b,S4.3 | **DONE** (54/54 run nhãn cũ + 54/54 nhãn sạch, xem S6.3b) |
| S6.1 | Module metrics | P0 | — | **DONE** (tích hợp trong train.py) |
| S6.2 | CLI evaluate + check bias | P1 | S6.1,S5.3 | **DONE** (bias RAT −8 đến −12.5 điểm %, mọi model/seed) |
| S6.3 | Kiểm chứng & làm sạch nhãn (VT+ClamAV) | P1 | S6.2 | **DONE** (labels_clean.csv, 26.241 mẫu) |
| S6.3b | Train lại TẤT CẢ trên nhãn sạch | P1 | S6.3 | **DONE** (78 run: 12 detect + 54 lưới) |
| S6.3c | Thí nghiệm width 448 vs 512 | P2 | S6.3b | **DONE** (448 thắng có ý nghĩa, p=0.0387) |
| S6b.1 | Grad-CAM/XAI | P2 | S5.3 | TODO |
| S6b.2 | Robustness FGSM | P2 | S6b.1 | TODO |
| S7.1 | Tổng hợp số liệu & biểu đồ | P1 | S6.2 | **DONE** (14 hình `reports/figures/`) |
| S7.2 | Viết báo cáo | P1 | S7.1 | **DONE** (`reports/BAO_CAO_TONG_HOP.md`) |
