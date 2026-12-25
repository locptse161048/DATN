# Thí nghiệm OPEN-SET — phát hiện HỌ LẠ (unknown family)

> Trạng thái: **ĐÃ CHẠY (2026-08-08)** — kết quả ở §5b.
> Script: `scripts/openset_family.py` · Dữ liệu: `data/interim/openset_unknown.csv`
> Kết quả: `results/openset/` · Hình: `reports/figures/openset_scores.png`

## 1. Vấn đề

Model phân loại họ hiện tại dùng **softmax 16 lớp** = **tập đóng (closed-set)**: 16 xác suất buộc
cộng lại = 1, **không có ô "không thuộc họ nào"**. Nếu người dùng đưa một mẫu thuộc **họ thứ 17**
(chưa từng có lúc train), model vẫn ép nó vào 1 trong 16 họ → **trả lời sai một cách tự tin**.

Trong văn liệu, đây là bài toán **Open-Set Recognition (OSR)**; riêng cho mã độc gọi là
**MOSR (Malware Open-Set Recognition)**.

## 2. Cách tiếp cận (KHÔNG train lại)

Tận dụng model `family_densenet121` đã train: trích **embedding lớp áp chót (1024-d)**, rồi chấm
điểm "lạ" bằng **khoảng cách trong không gian đặc trưng**. Điểm càng cao = càng giống họ lạ.

| Phương pháp | Cách tính | Ghi chú |
|---|---|---|
| `msp` | 1 − max softmax probability | **Baseline** của văn liệu; biết là softmax hay QUÁ TỰ TIN với đầu vào lạ |
| `knn_cos` | khoảng cách cosine tới láng giềng thứ k trong tập train | deep k-NN (Sun 2022) — chuẩn hóa vector |
| `knn_l2` | khoảng cách Euclid thô tới láng giềng thứ k | giữ cả độ lớn activation |
| `maha` | khoảng cách Mahalanobis tới centroid lớp gần nhất (shared covariance) | tinh thần OpenMax nhưng đơn giản hơn |

## 3. Dữ liệu "unknown" — dùng họ BỊ LOẠI làm tập kiểm chứng thật

Khi dựng 16 lớp, các họ **< 150 mẫu** đã bị loại. Chính chúng là tập "họ lạ" **có thật**, không phải
mô phỏng — đây là cách đánh giá chuẩn của văn liệu (**held-out families**).

| Họ unknown | Số mẫu |
|---|---|
| Formbook | 113 |
| SnakeKeylogger | 82 |
| AgentTesla | 62 |
| RemcosRAT | 36 |
| **TỔNG** | **293** |

> **Đã loại trừ:** `njrat` (alias của NjRat) và `Heodo` (alias của Emotet) — chúng là họ ĐÃ BIẾT
> nên không được tính là unknown; nhãn `RAT` generic (7.968) cũng loại vì đã tách thành sub-family.
> Đã kiểm tra **không mẫu nào trùng** với train/val/test của bài phân loại họ.

## 4. Cách chạy

```bash
python scripts/openset_family.py \
    --ckpt experiments/family_densenet121_224_s2026_1785262408/best.pt \
    --out-dir results/openset
```

Đầu ra:

- `results/openset/openset_metrics.csv` — AUROC + FPR@95TPR cho 4 phương pháp
- `results/openset/openset_per_family.csv` — tỉ lệ bắt được theo TỪNG họ lạ
- `results/openset/openset_scores.npz` — điểm thô (để vẽ lại)
- `reports/figures/openset_scores.png` — phân bố điểm known vs unknown

## 5. Chỉ số đánh giá

- **AUROC** — khả năng phân tách known vs unknown, **độc lập ngưỡng** (0,5 = ngẫu nhiên; 1,0 = hoàn hảo).
- **FPR@95TPR** — đặt ngưỡng để bắt được 95% họ lạ thì **bao nhiêu % mẫu họ quen bị báo nhầm** là lạ.
  Càng thấp càng tốt. Đây là con số quyết định tính khả dụng thực tế.

## 5b. KẾT QUẢ (2026-08-08, DenseNet121 seed 2026 — known=1.166, unknown=293)

| Phương pháp | AUROC | **FPR@95TPR** | Ngưỡng |
|---|---:|---:|---:|
| `msp` (baseline softmax) | 0,8586 | **0,6870** | 0,0003 |
| `knn_cos` | 0,8573 | 0,3165 | 0,0586 |
| `knn_l2` | 0,8871 | 0,2281 | 15,6514 |
| **`maha` (tốt nhất)** | **0,8941** | **0,2033** ★ | 1010,77 |

### Phát hiện chính — AUROC che giấu sự khác biệt, FPR@95TPR mới lộ ra

Xét **AUROC**, `maha` (0,894) chỉ hơn baseline `msp` (0,859) **3,5 điểm** — nhìn qua tưởng "không
đáng kể". Nhưng ở **chế độ vận hành thực tế** (đặt ngưỡng để bắt được 95% họ lạ), khác biệt là rất lớn:

> **`msp` báo nhầm 68,7% mẫu họ quen thành "lạ"** — gần như vô dụng.
> **`maha` chỉ báo nhầm 20,3%** → **giảm 3,4 lần** tỉ lệ báo động giả.

**Hình `openset_scores.png` giải thích vì sao:** ở panel `msp`, mẫu họ lạ (cam) **dồn đống ngay tại
điểm ≈ 0** — tức softmax **rất tự tin** rằng chúng thuộc một họ đã biết, dù chưa từng thấy chúng bao
giờ. Ở panel `maha`/`knn_l2`, hai phân bố **tách rõ** thành hai cụm. Đây chính là **hiện tượng softmax
quá tự tin với đầu vào lạ** mà Bendale & Boult 2016 nêu — đồ án tái lập được bằng dữ liệu của mình.

### Chi tiết theo từng họ lạ (`maha`, ngưỡng 1010,77)

| Họ lạ | Bắt được | Tỉ lệ |
|---|---:|---:|
| RemcosRAT | 36/36 | **100,0%** |
| Formbook | 110/113 | 97,3% |
| AgentTesla | 59/62 | 95,2% |
| SnakeKeylogger | 73/82 | **89,0%** (khó nhất) |

**Nhận xét:** SnakeKeylogger khó nhất — hợp lý vì nó là **stealer**, gần với RedLineStealer đã có
trong 16 lớp, nên ảnh byte dễ trùng đặc trưng. Ngược lại RemcosRAT bắt được 100% dù tập known đã có
tới 8 sub-family RAT — cho thấy đặc trưng ảnh byte của Remcos khác biệt thật sự.

### Kết luận

1. **Khoảng cách trong không gian đặc trưng > ngưỡng trên softmax** — đúng như văn liệu, và ở đây
   chênh lệch thể hiện rõ nhất ở chỉ số vận hành (FPR@95TPR) chứ không phải AUROC.
2. **`maha` > `knn_l2` > `knn_cos` > `msp`.** `knn_cos` kém hơn `knn_l2` cho thấy **độ lớn activation
   mang thông tin hữu ích** — chuẩn hóa vector làm mất tín hiệu này.
3. **Không cần train lại model**: chỉ trích embedding sẵn có là đã bổ sung được năng lực từ chối họ lạ.
4. **Giới hạn cần nêu:** AUROC ~0,89 nghĩa là **vẫn còn nhầm**; ở ngưỡng bắt 95% họ lạ, ~20% mẫu họ
   quen bị gắn cờ sai. Nên dùng như **cảnh báo "mẫu này khả nghi, cần người xem lại"**, KHÔNG dùng để
   tự động từ chối.

## 7. Hướng mở rộng (nếu còn thời gian)

1. **Đổi đầu ra sang 16 sigmoid** (giống bài hành vi) + quy ước "không họ nào > 0,5 → other".
   Cần train lại; lưu ý có thể **giảm nhẹ** macro-F1 trên 16 họ quen vì mất tính loại-trừ của softmax.
2. **OpenMax** (Bendale & Boult 2016) — hiệu chỉnh activation bằng EVT/Weibull, thêm hẳn ô unknown.
3. **CADE** (USENIX Security 2021) — **học** hàm khoảng cách bằng contrastive learning thay vì dùng
   metric cố định; kèm giải thích. Đây là hướng mạnh nhất cho bảo mật.

## 8. Cơ sở tài liệu

- **OpenMax — Bendale & Boult 2016** (arXiv:1511.06233): thay softmax bằng hiệu chỉnh EVT trên lớp áp
  chót, thêm ô "unknown" → nền tảng của OSR hiện đại; chỉ rõ **thresholding softmax là chưa đủ**.
- **G-OpenMax — Ge 2017** (arXiv:1707.07418): dùng GAN sinh mẫu lạ giả để học ranh giới.
- **CADE — Yang et al., USENIX Security 2021**: contrastive learning học hàm khoảng cách để phát hiện
  + GIẢI THÍCH mẫu trôi (họ chưa từng thấy); F1 0,96 trên Drebin so với baseline 0,80/0,72.
- **Transcend / Transcendent** (arXiv:2010.03856): conformal evaluation, dùng p-value độ tin cậy để
  từ chối mẫu không "hợp" với dữ liệu train.
- **MDENet** (arXiv:2305.01245): mạng dual-embedding đa phương thức chuyên cho **MOSR**.
- **Few-shot multi-prototype** (Comput. Secur. 2021): nhận diện họ mới với rất ít mẫu, không train lại.
