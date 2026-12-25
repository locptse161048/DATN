# Slide content — Baseline Comparison (3 slides)

Chèn sau slide 39 (kết thúc Part 3), trước slide 40 (Demo Prototype).
Văn bản trên slide bằng tiếng Anh cho khớp deck. Phần "Nói gì" là gợi ý thuyết trình.

> Tất cả số đã kiểm chứng trên tập test `split_clean_test.csv`. Dùng được ngay.
> Slide 27 của deck **không cần sửa** — số ở đó đúng.

---

## Slide 1 — COMPARISON WITH ESTABLISHED METHODS

**Title:** HOW DOES OUR METHOD COMPARE?

**Why no public benchmark (3 dòng ngắn):**
- EMBER releases **feature vectors only — not the executable files** (legal). Our pipeline needs **raw bytes** → cannot run on it. Same for BODMAS, SOREL-20M.
- Solution: bring the benchmark's **method** to our data.
- All methods on the **same test set**: 2,163 samples (1,256 malware + 907 benign).

**Table:**

| Method | Precision | Recall | F1 |
|---|---|---|---|
| ClamAV (signature) | 1.0000 | 0.7150 | 0.8338 |
| **EMBER-style + LightGBM** | 0.9921 | **0.9936** | **0.9928** |
| 3-channel image (**delivered model**) | 0.9833 | 0.9849 | **0.9841** |

*The image row is the exact DenseNet121 checkpoint (seed 42) handed over for the dashboard — the same model used for the external test on the next slide.*

**Takeaway:**
ClamAV misses **28.5% of malware** → signatures only catch what is already known.
ClamAV precision 1.000 reflects **our benign set** (Windows system files), not a real advantage.

**Nói gì:** "Đây chính là Gap 1 nhóm nêu ở đầu bài. Không có benchmark ảnh chuẩn, lý do rất cụ thể: EMBER không phát hành file thô vì vấn đề pháp lý, mà pipeline của nhóm bắt buộc đọc byte thô. Nên nhóm đảo ngược — cài lại phương pháp của benchmark rồi chạy trên dữ liệu mình, dùng chung một tập test. Điểm mạnh nhất của bảng là dòng ClamAV bỏ lọt 28,5%: bằng chứng trực tiếp cho việc cần học máy."

---

## Slide 2 — EXTERNAL VALIDATION

**Title:** VALIDATION ON A REPOSITORY WE NEVER USED

**Setup (1 dòng):**
**URLhaus** — 84 PE files harvested from live malware URLs, collected **after training**, **0 overlap** with our 26,243 hashes. Malware only → recall is the only measurable metric.

**Table:**

| Method | Internal | External | Change |
|---|---|---|---|
| ClamAV | 0.715 | **0.214** | −50.1 pts |
| EMBER-style + LightGBM | 0.994 | **0.762** | −23.2 pts |
| 3-channel image | 0.985 | **0.845** | −14.0 pts |

**Why everything drops — the external samples are far more packed:**

| Entropy > 7 bits | Malware (train) | URLhaus |
|---|---|---|
| | 25% | **67%** |

- **LightGBM loses more:** packing rewrites the PE header and import table. An ablation showed **92 header features alone reach F1 0.9924** — almost the whole model. Packing removes exactly that.
- **The image model loses less:** a packed block is still bytes, still produces texture.

**Takeaway:** The ranking reverses — but more importantly, **all three drop**. Internal test figures overstate real-world performance.

**Nói gì:** "Tập này lấy từ kho chưa từng dùng, tải sau khi train xong, không trùng mẫu nào. Thứ hạng đảo ngược. Nhưng thông điệp quan trọng hơn là cả ba đều tụt, kể cả hai phương pháp học máy — nghĩa là con số 0,98 trên test nội bộ không phải hiệu năng thực tế. Nguyên nhân đo được chứ không suy đoán: mẫu ngoài bị đóng gói gấp gần ba lần, mà đóng gói xoá đúng phần thông tin LightGBM dựa vào."

---

## Slide 3 — HONEST READING

**Title:** WHAT THIS DOES AND DOES NOT SHOW

**It shows:**
- Machine learning is **necessary** — ClamAV misses 28.5% internally, 79% externally
- Accuracy on a test set drawn from the **same collection as training overstates** real-world performance, for **every** method
- How much it overstates depends on **how much the method relies on parsed PE structure**

**It does NOT show:**
- **Not** "image generalises better." The entire gap comes from one group — 15 ConnectWise samples, legitimate remote-admin software weaponised via Authenticode stuffing. Excluding it: **65/69 vs 64/69, a tie.**
- **Not** a generalisation claim from CoinMiner: both ML methods detect 23/23, and those 23 samples are only **3 distinct programs**.
- 84 samples = **50 distinct programs** → an evidence-backed indication, not a settled result.

**Open risk we report:** among detected samples 77% have entropy > 7 bits; among missed samples only 8%. The model may rely on "packed → malicious", implying **false alarms on legitimately packed software**. Our external set has no benign files, so this was not measured.

**Nói gì:** "Slide này nhóm cố ý đặt giới hạn cho chính kết quả của mình. Chênh lệch giữa hai phương pháp học máy nằm trọn ở một nhóm 15 mẫu — bỏ ra thì hoà. Và nhóm nêu luôn rủi ro chưa đo được: model có thể đang dựa nhiều vào dấu hiệu đóng gói, nên sẽ báo nhầm phần mềm hợp pháp bị đóng gói."

---

## Cập nhật 2 slide cũ

**Slide 4 (RESEARCH GAP)** — thêm dưới Gap 1:
> → Addressed later: no public benchmark ships raw binaries, so we reimplemented the benchmark method on our own data.

**Slide 41 (OVERALL PIPELINE SUMMARY)** — thêm một câu:
> Validated against ClamAV and an EMBER-style LightGBM baseline on the same test set, and against 84 unseen samples from an external repository.

---

## Ghi chú số liệu

Hàng model ảnh là **đúng checkpoint đã bàn giao cho dashboard**
(`detect_densenet121_224_clean_s42`), lấy từ `results/metrics/detect_clean_per_run.csv` —
tập test `split_clean_test.csv` (2.163 mẫu). Dùng đúng checkpoint này để hàng "nội bộ" và
"ngoài" ở slide 2 mô tả **cùng một model**.

Slide 27 báo trung bình 3 seed (DenseNet121 F1 0,9815) — **vẫn đúng**, chỉ khác mục đích:
slide 27 so kiến trúc, slide mới so phương pháp trên một model cụ thể. Không cần sửa slide 27.

⚠️ Khi tra cứu về sau, **đừng lấy số từ `best_metrics.json`** trong thư mục mỗi run:
file đó là chỉ số trên tập **validation** (2.166 mẫu, dùng để early-stopping và chọn
checkpoint), thấp hơn khoảng 0,3 điểm F1 — DenseNet121 val F1 = 0,9781 so với test 0,9815.

Khoảng cách LightGBM với model ảnh đã bàn giao: **0,87 điểm F1** (0,9928 vs 0,9841).
