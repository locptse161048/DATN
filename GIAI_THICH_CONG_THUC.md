# GIẢI THÍCH CÔNG THỨC & ĐẠI LƯỢNG

**Tài liệu đi kèm** `SCRIPT_BAO_VE.md`
**Đề tài:** Malware Detection using Image-based Deep Learning Techniques — Nhóm GSU26IA09

> **Cách dùng file này**
> Đây là tài liệu **ôn tập và tra cứu**, không phải thứ đọc trên sân khấu.
> **Phần 1** tra theo slide: slide đang chiếu có những đại lượng gì, mỗi đại lượng nghĩa là gì, và nói gì nếu bị hỏi.
> **Phần 2** đi sâu vào từng công thức toán, giữ nguyên đánh số B.1–B.13 để các dẫn chiếu 💡 trong file script vẫn khớp.

---
---

# PHẦN 1 — ĐẠI LƯỢNG XUẤT HIỆN TRÊN TỪNG SLIDE

Tra nhanh trước khi lên bảo vệ: **slide nào có con số gì, và con số đó nghĩa là gì.**

---

<a id="s10"></a>

## 1.0 — Bốn ô nền tảng: TP · TN · FP · FN

**Đọc mục này trước tiên.** Gần như mọi con số trong cả bài — Precision, Recall, F1, Accuracy, FPR, macro-F1, mAP — đều được xây từ **bốn ô đếm** này. Nắm chắc bốn ô thì phần còn lại chỉ là cách gộp chúng lại.

### Ma trận nhầm lẫn (confusion matrix)

Với **một câu hỏi có/không** — ví dụ *"file này có phải mã độc không?"* — mỗi mẫu rơi vào đúng **một trong bốn ô**:

| | Mô hình đoán: **CÓ** | Mô hình đoán: **KHÔNG** |
|---|---|---|
| **Thật sự: CÓ** | **TP** ✅ đúng | **FN** ❌ sai |
| **Thật sự: KHÔNG** | **FP** ❌ sai | **TN** ✅ đúng |

Cách nhớ tên: chữ **đầu** cho biết mô hình **đúng hay sai** (True/False), chữ **sau** cho biết mô hình **đã nói gì** (Positive = "có", Negative = "không").

| Ký hiệu | Tên đầy đủ | Nghĩa | Trong bài toán phát hiện mã độc |
|---|---|---|---|
| **TP** | True Positive | Nói "có", và **đúng là có** | Bắt được mã độc ✅ |
| **TN** | True Negative | Nói "không", và **đúng là không** | Để file lành đi qua ✅ |
| **FP** | False Positive | Nói "có", nhưng **thật ra không** | **Báo động giả** — làm phiền analyst |
| **FN** | False Negative | Nói "không", nhưng **thật ra có** | **Bỏ sót mã độc** — nguy hiểm nhất |

> 💡 **Hai loại sai không ngang nhau.** FP chỉ tốn thời gian analyst kiểm tra rồi bỏ qua. FN nghĩa là **mã độc lọt vào hệ thống**. Đó là lý do khóa luận nghiêng về ngưỡng thấp — chấp nhận nhiều FP hơn để giảm FN.

### Ma trận thật của mô hình đã bàn giao

Đây là số liệu thật, DenseNet121 seed 42, ngưỡng 0,5, trên **2.163 mẫu test** (1.256 mã độc + 907 lành tính):

| | Đoán: mã độc | Đoán: lành tính | Tổng hàng |
|---|---|---|---|
| **Thật: mã độc** | **TP = 1 237** | **FN = 19** | 1 256 |
| **Thật: lành tính** | **FP = 21** | **TN = 886** | 907 |

Bốn ô cộng lại đúng bằng 2.163 — **mỗi mẫu chỉ nằm ở một ô, không sót không trùng**.

Từ bốn con số đó suy ra mọi chỉ số ở slide 27, và bạn tính lại được ngay:

| Chỉ số | Công thức | Tính ra | Khớp với |
|---|---|---|---|
| Recall | $\dfrac{TP}{TP+FN} = \dfrac{1237}{1256}$ | **0,9849** | Bảng 4.4: 98,49% |
| FPR | $\dfrac{FP}{FP+TN} = \dfrac{21}{907}$ | **0,0232** | Bảng 4.4: 2,32% |
| Precision | $\dfrac{TP}{TP+FP} = \dfrac{1237}{1258}$ | **0,9833** | Bảng 4.16 |
| F1 | $2\cdot\dfrac{P\cdot R}{P+R}$ | **0,9841** | Bảng 4.16 |
| Accuracy | $\dfrac{TP+TN}{\text{tổng}} = \dfrac{2123}{2163}$ | **0,9815** | — |

### ⚠️ Vì sao TN hiếm khi xuất hiện trong công thức

Để ý: **Precision, Recall và F1 đều không dùng TN.** Chỉ Accuracy và FPR mới dùng.

Lý do: TN thường **rất đông và rất dễ**. Trong bài toán phát hiện, phần lớn file lành tính là file hệ thống Windows — mô hình nào cũng nhận ra. Nếu đưa TN vào, con số sẽ bị nhóm đó thổi phồng và che mất phần khó.

Ví dụ cực đoan: giả sử tập test có 10 mã độc và 9.990 file lành. Một mô hình **luôn trả lời "không phải mã độc"** sẽ đạt:

$$\text{Accuracy} = \frac{0 + 9990}{10000} = 99{,}9\% \qquad \text{nhưng} \qquad F1 = 0$$

Accuracy 99,9% mà **không bắt được mẫu mã độc nào**. Đó chính là lý do khóa luận chọn **F1 làm chỉ số chính** chứ không phải accuracy.

> **Nếu hội đồng hỏi "sao không báo cáo accuracy làm chỉ số chính":**
> *"Dạ vì tập test không cân bằng — 1.256 mã độc so với 907 lành tính. Accuracy đưa TN vào tính, mà TN là nhóm dễ nhất, nên nó dễ bị thổi phồng. F1 chỉ dùng TP, FP và FN — tức là chỉ nhìn vào phần mô hình thực sự phải quyết định. Nhóm vẫn báo cáo accuracy để tham khảo, nhưng chỉ số chính là F1."*

### Ba khái niệm này áp cho bài đa nhãn thế nào

Ở bài toán hành vi (6 nhãn), bốn ô trên được đếm **riêng cho từng nhãn**. Với nhãn `stealer`, câu hỏi là *"file này có phải stealer không?"* — và cả 1.444 file test đều được xếp vào một trong bốn ô của riêng nhãn đó. Làm vậy 6 lần, được 6 bộ bốn ô. Chi tiết cách gộp lại ở **mục 1.5**.

---

## 1.1 — Bốn chỉ số dựng từ bốn ô đó

Từ **TP · TN · FP · FN** ở mục 1.0, ta dựng được bốn chỉ số lặp lại ở slide 24, 25, 27, 34, 38. Nắm chắc bốn cái này là đọc được hầu hết bảng số trong bài.

### Precision — độ chính xác của cảnh báo

$$\text{Precision} = \frac{TP}{TP + FP}$$

*"Trong tất cả những file tôi **báo là mã độc**, bao nhiêu phần trăm đúng là mã độc?"*

Precision thấp = **làm phiền analyst bằng báo động giả**. Mẫu số là số ca **dự đoán** dương.

### Recall — độ bao phủ

$$\text{Recall} = \frac{TP}{TP + FN}$$

*"Trong tất cả mã độc **thực sự có**, tôi bắt được bao nhiêu phần trăm?"*

Recall thấp = **để lọt mã độc**. Mẫu số là số ca **thật sự** dương.

> 💡 Hai chỉ số này **đối kháng nhau**. Muốn recall cao thì hạ ngưỡng xuống, nhưng như vậy precision giảm. Đó là lý do phải có F1.

### F1 — dung hòa hai cái trên

$$F1 = 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$$

Đây là **trung bình điều hòa**, không phải trung bình cộng. Khác biệt rất quan trọng:

| Precision | Recall | Trung bình **cộng** | **F1** |
|---|---|---|---|
| 0,50 | 0,50 | 0,50 | **0,50** |
| 1,00 | 0,00 | 0,50 | **0,00** |
| 0,98 | 0,98 | 0,98 | **0,98** |

Trung bình điều hòa **trừng phạt sự mất cân đối**. Một mô hình gắn nhãn "malware" cho *mọi* file sẽ có Recall = 1,0 nhưng Precision thấp → F1 vẫn tệ. Đây là lý do F1 là chỉ số chính của khóa luận.

### ROC-AUC — chất lượng xếp hạng, độc lập ngưỡng

Mô hình không trả về nhãn mà trả về **một điểm số**. Phải chọn **ngưỡng** để biến điểm số thành phán quyết.

#### Hai trục của đường ROC

Đường ROC vẽ **TPR theo FPR**. Cả hai đều tính từ bốn ô ở [mục 1.0](#s10), và điểm mấu chốt là **chúng có mẫu số khác nhau**:

$$\text{TPR} = \frac{TP}{TP + FN} \qquad\qquad \text{FPR} = \frac{FP}{FP + TN}$$

| | **TPR** — True Positive Rate | **FPR** — False Positive Rate |
|---|---|---|
| Tên khác | **Recall**, độ nhạy (sensitivity) | Tỉ lệ báo động giả |
| Đọc là | *"Trong toàn bộ mã độc **thật sự có**, bắt được bao nhiêu %?"* | *"Trong toàn bộ file **lành tính thật sự**, báo nhầm bao nhiêu %?"* |
| Mẫu số | **Tất cả mẫu dương thật** ($TP+FN$) | **Tất cả mẫu âm thật** ($FP+TN$) |
| Chỉ nhìn vào | **hàng trên** của ma trận | **hàng dưới** của ma trận |
| Muốn nó | càng **cao** càng tốt ↑ | càng **thấp** càng tốt ↓ |

👉 **Mỗi tỉ lệ chỉ dùng một hàng của ma trận, không trộn lẫn.** TPR hoàn toàn không biết gì về file lành tính; FPR hoàn toàn không biết gì về mã độc. Nhờ vậy hai trục **độc lập với tỉ lệ trộn giữa hai lớp** — thêm hay bớt file lành tính không làm TPR nhúc nhích.

**Tính trên ma trận thật** (DenseNet121, ngưỡng 0,5):

$$\text{TPR} = \frac{1237}{1237+19} = \frac{1237}{1256} = 0{,}9849 \qquad \text{FPR} = \frac{21}{21+886} = \frac{21}{907} = 0{,}0232$$

Đọc thành câu: *"bắt được 98,49% mã độc, đổi lại báo nhầm 2,32% file lành tính."* Đây chính là hai con số ở dòng ngưỡng 0,50 trong Bảng 4.4.

> ⚠️ **Đừng nhầm FPR với 1 − Precision.** Cả hai đều liên quan tới FP nhưng **mẫu số khác nhau**:
> - **FPR** $= FP/(FP+TN) = 21/907 = 2{,}32\%$ — trong số file **lành tính thật**, bao nhiêu bị báo nhầm
> - **1 − Precision** $= FP/(TP+FP) = 21/1258 = 1{,}67\%$ — trong số file **bị báo là mã độc**, bao nhiêu là báo nhầm
>
> Hai câu hỏi khác nhau, hai con số khác nhau. FPR dùng cho trục ROC; Precision dùng cho F1.

#### Từ hai trục thành một con số

Quét ngưỡng từ 0 tới 1, mỗi ngưỡng cho **một cặp (FPR, TPR)** — tức một điểm trên mặt phẳng. Nối các điểm lại thành đường cong; **AUC là diện tích dưới đường đó**.

- Ngưỡng = 0 → nói "có" với mọi mẫu → TPR = 1 và FPR = 1 → góc **trên phải**
- Ngưỡng = 1 → nói "không" với mọi mẫu → TPR = 0 và FPR = 0 → góc **dưới trái**
- Ngưỡng ở giữa → điểm chạy dọc theo đường cong nối hai góc đó

Góc **trên trái** (FPR = 0, TPR = 1) là điểm lý tưởng: bắt hết mã độc mà không báo nhầm file nào. **Đường cong càng ép sát góc đó thì AUC càng gần 1.**

Cách đọc trực quan khác: *"lấy ngẫu nhiên một mẫu dương và một mẫu âm, xác suất mô hình chấm mẫu dương điểm cao hơn là bao nhiêu?"* — 0,995 nghĩa là 99,5%.

| AUC | Nghĩa |
|---|---|
| 0,5 | Đoán mò — đường cong bám đường chéo |
| 0,99 | Xếp hạng gần như hoàn hảo |
| 1,0 | Hoàn hảo |

> ⚠️ **Phân biệt quyết định, rất dễ bị hỏi:** **ROC-AUC đo khả năng XẾP HẠNG, độc lập ngưỡng. F1 đo hiệu năng TẠI MỘT ngưỡng cụ thể.**
> Đó là lý do ở slide 27, VGG16 có ROC-AUC cao nhất (0,9954) nhưng F1 thấp nhất (0,9742): nó **xếp hạng tốt nhưng đặt biên quyết định ở 0,5 không tối ưu bằng** DenseNet121. Chi tiết ở [B.5](#b5).

📈 Trang **"ROC-AUC và ngưỡng quyết định"** có thanh trượt kéo ngưỡng để thấy điểm chạy trên đường cong theo thời gian thực.

---

## 1.2 — SLIDE 24: Chọn chiều rộng gốc (native width)

| Đại lượng | Nghĩa | Nói gì nếu bị hỏi |
|---|---|---|
| **Native width** | Số byte xếp trên **mỗi hàng** khi cuộn chuỗi byte thành ảnh 2 chiều | Đây **không phải** kích thước ảnh đưa vào mạng. Xem [B.2](#b2) và slide 23 |
| **F1 (3 seeds)** | Trung bình F1 qua 3 seed cố định 42 / 123 / 2026 | Báo cáo dạng mean ± std để thấy dao động do khởi tạo ngẫu nhiên |
| **Time/epoch** | Giây cho một vòng huấn luyện toàn bộ tập train | Phụ thuộc phần cứng (RTX 4060 8 GB) |
| **GMACs** | Tỉ phép nhân-cộng cho **một lần forward một ảnh** | Thước đo chi phí **độc lập phần cứng** — xem [B.12](#b12) |

**Ba con số cần thuộc:** 224 → 0,9769 ± 0,0063 · **448 → 0,9834 ± 0,0018** · 512 → 0,9809 ± 0,0023

> 💡 Điểm tinh tế: 224 và 448 **không khác nhau có ý nghĩa thống kê** (p = 0,280), nhưng **độ lệch chuẩn của 224 gấp hơn ba lần** (0,0063 so với 0,0018). Chọn 448 vì nó vừa chính xác vừa **ổn định**, chứ không phải vì nó là tối ưu toàn cục đã chứng minh.

---

## 1.3 — SLIDE 25 & 26: Lưới kênh × độ phân giải

| Đại lượng | Nghĩa |
|---|---|
| **gray1** | Ảnh **1 kênh** grayscale |
| **gray×3** | Ảnh grayscale **nhân bản 3 lần** — cùng thông tin, chỉ để khớp shape đầu vào |
| **+entropy** | Kênh 1 grayscale + kênh 2 entropy |
| **+ascii** | Kênh 1 grayscale + kênh 3 tỉ lệ ASCII |
| **full** | Đủ 3 kênh: grayscale + entropy + ASCII |
| **224² / 336² / 448²** | Kích thước ảnh **sau khi resize**, đưa vào mạng (img_size) |

**Hai kết quả cần nhớ:**
1. **gray1 ≈ gray×3** ở cả ba độ phân giải (chênh −0,0012 / −0,0036 / +0,0004, không có hướng nhất quán) → **nhân bản kênh không thêm thông tin gì**.
2. Hai ô tốt nhất là **+entropy @ 448² = 0,9836** và **full @ 448² = 0,9834**, đều vượt ô grayscale tốt nhất (gray1 @ 336² = 0,9796).

---

## 1.4 — SLIDE 27 & 28: Kết quả detection

| Đại lượng | Nghĩa |
|---|---|
| **Accuracy** | Tỉ lệ dự đoán đúng trên toàn bộ 2.163 mẫu test |
| **F1** | Xem 1.1 — **chỉ số chính** của bài toán này |
| **ROC-AUC** | Xem 1.1 — chất lượng xếp hạng độc lập ngưỡng |
| **Params** | Số tham số học được của mạng (triệu) — quyết định dung lượng file mô hình |
| **T/run (min)** | Tổng thời gian một lần huấn luyện tới lúc early-stop |

> ⚠️ **Vì sao Accuracy không phải chỉ số chính?** Vì tập test có 1.256 malware / 907 benign — không cân bằng. Một mô hình đoán "malware" cho mọi mẫu đã đạt accuracy 58%. F1 không bị đánh lừa như vậy.

**Con số cần thuộc:** DenseNet121 F1 = **0,9815 ± 0,0018** · ROC-AUC 0,9952 · 6,96 M tham số · 12,9 phút.

---

## 1.5 — SLIDE 33: Năm chỉ số tổng thể của bài toán hành vi

Đây là slide nhiều đại lượng nhất trong cả bài. Phần dưới giải thích **từ đầu**, không giả định bạn đã biết gì.

### Trước hết: bài toán này khác các bài toán kia ở chỗ nào

Ở bài phát hiện (slide 27), mỗi file chỉ có **một** câu trả lời: mã độc hay lành tính.
Ở bài phân loại họ (slide 38), mỗi file cũng chỉ thuộc **một** họ.

Nhưng ở bài hành vi, **một file có thể mang nhiều hành vi cùng lúc**. Một mẫu vừa mở cửa hậu vừa ăn cắp mật khẩu thì mang cả `backdoor` lẫn `stealer`. Vì vậy mô hình phải trả lời **6 câu hỏi độc lập** cho mỗi file — "có phải backdoor không?", "có phải stealer không?", … — chứ không phải chọn một trong sáu.

👉 Đây gọi là bài toán **đa nhãn** (multi-label). Và chính vì có **hai chiều** — chiều mẫu và chiều nhãn — nên mới cần nhiều chỉ số: **tổng hợp theo chiều nào thì ra con số đó.**

---

### Ví dụ tí hon để tính bằng tay

Giả sử tập test chỉ có **4 mẫu** và **6 nhãn**. Bảng dưới: ✅ = đúng, ❌ = sai.

| Mẫu | Thật sự là | Mô hình đoán | Kết quả |
|---|---|---|---|
| M1 | backdoor, stealer | backdoor, stealer | ✅ đúng cả 6 ô |
| M2 | ransomware | ransomware, **loader** | ❌ thừa 1 nhãn (loader) |
| M3 | worm, loader | worm | ❌ thiếu 1 nhãn (loader) |
| M4 | banking, stealer | banking, stealer | ✅ đúng cả 6 ô |

Tổng cộng có $4 \times 6 = 24$ ô cần trả lời, và mô hình chỉ sai **2 ô** — cả hai đều ở nhãn `loader`.

### Đếm bốn ô cho từng nhãn

Bốn ô **TP · TN · FP · FN** đã định nghĩa đầy đủ ở [mục 1.0](#s10). Ở đây ta đếm chúng **riêng cho từng nhãn** — mỗi nhãn là một câu hỏi có/không riêng, nên mỗi nhãn có bộ bốn ô riêng.

Áp vào ví dụ 4 mẫu ở trên:

| Nhãn | TP | TN | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| backdoor | 1 | 3 | 0 | 0 | 1,00 | 1,00 | **1,00** |
| stealer | 2 | 2 | 0 | 0 | 1,00 | 1,00 | **1,00** |
| **loader** | **0** | **2** | **1** | **1** | **0,00** | **0,00** | **0,00** |
| ransomware | 1 | 3 | 0 | 0 | 1,00 | 1,00 | **1,00** |
| banking | 1 | 3 | 0 | 0 | 1,00 | 1,00 | **1,00** |
| worm | 1 | 3 | 0 | 0 | 1,00 | 1,00 | **1,00** |

Kiểm tra nhanh: **mỗi hàng cộng TP+TN+FP+FN đều bằng 4** — đúng bằng số mẫu, vì mỗi mẫu rơi vào đúng một ô.

Đọc hàng `loader` cho rõ: nhãn này thật sự có ở M3 nhưng mô hình không đoán → **FN = 1**. Mô hình lại đoán có ở M2 trong khi không có → **FP = 1**. Còn M1 và M4 thì cả thật lẫn đoán đều "không" → **TN = 2**. Không có ô TP nào, nên Precision = Recall = F1 = 0.

Nhắc lại ba công thức (chi tiết ở [B.5](#b5)) — để ý **không cái nào dùng TN**:

$$\text{Precision} = \frac{TP}{TP+FP} \qquad \text{Recall} = \frac{TP}{TP+FN} \qquad F1 = 2\cdot\frac{P \cdot R}{P + R}$$

Bây giờ ta có 6 con số F1 rời rạc. Câu hỏi là: **gộp chúng lại thành một con số duy nhất bằng cách nào?** Mỗi cách gộp cho ra một chỉ số khác nhau — và đó chính là 5 đại lượng ở slide 33.

---

### ① macro-F1 — trung bình cộng của 6 con số F1

$$\text{macro-F1} = \frac{1}{6}\sum_{\text{6 nhãn}} F1_{\text{nhãn}}$$

Cách gộp đơn giản nhất: cộng 6 giá trị F1 rồi chia 6.

$$\text{macro-F1} = \frac{1{,}00 + 1{,}00 + 0{,}00 + 1{,}00 + 1{,}00 + 1{,}00}{6} = \frac{5}{6} = 0{,}833$$

**Đặc điểm quan trọng:** mọi nhãn có **trọng số bằng nhau là $1/6$**, bất kể nhãn đó có 1 mẫu hay 500 mẫu.

**Vì sao dùng nó:** vì nó **không cho phép giấu nhãn yếu**. Ở ví dụ trên, `loader` hỏng hoàn toàn (F1 = 0) và macro-F1 tụt ngay từ 1,00 xuống 0,833. Trong khóa luận, `stealer` chỉ đạt 0,754 — macro-F1 đảm bảo con số đó được tính đủ 1/6 trọng số, không bị `worm` (0,967) che lấp.

> **Giá trị thật của khóa luận: macro-F1 = 0,838**, bằng đúng trung bình cộng 6 giá trị F1 ở slide 34.

---

### ② micro-F1 — dồn tất cả lại rồi tính một lần

Thay vì tính F1 cho từng nhãn rồi trung bình, ta **cộng dồn TP, FP, FN của cả 6 nhãn** vào một bảng chung, rồi mới tính F1 **một lần duy nhất**.

Áp vào ví dụ:

$$TP_{\text{tổng}} = 1+2+0+1+1+1 = 6 \qquad FP_{\text{tổng}} = 1 \qquad FN_{\text{tổng}} = 1$$

$$\text{Precision} = \frac{6}{6+1} = 0{,}857 \qquad \text{Recall} = \frac{6}{6+1} = 0{,}857 \qquad \text{micro-F1} = 0{,}857$$

**Đặc điểm quan trọng:** nhãn nào **nhiều mẫu thì đóng góp nhiều**, vì nó góp nhiều TP/FP/FN vào tổng. Không còn chuyện mỗi nhãn được 1/6.

**Vì sao dùng nó:** vì nó phản ánh **trải nghiệm thực tế trên toàn bộ dự đoán**. Nếu bạn chạy mô hình trên 1.000 file và đếm tổng số ô đúng/sai, con số bạn cảm nhận được gần với micro hơn macro.

> **So sánh trên ví dụ:** macro 0,833 < micro 0,857. Nhãn hỏng (`loader`) chỉ có 1 mẫu nên trong micro nó gần như bị nuốt chửng, còn trong macro nó chiếm đủ 1/6.
>
> **Trong khóa luận thì ngược lại:** macro 0,838 > micro 0,822. Lý do: ở đó **nhãn dễ nhất lại là nhãn ít mẫu nhất** — `worm` F1 0,967 nhưng chỉ 89 mẫu — còn hai nhãn đông nhất là `loader` (509 mẫu, F1 0,804) và `ransomware` (441 mẫu, 0,889). Macro cho `worm` đủ 1/6 trọng số; micro thì gần như bỏ qua nó.

---

### ③ subset-accuracy — cả 6 câu trả lời đều phải đúng

⚠️ **Đây là chỗ tên gọi dễ gây hiểu nhầm nhất.** "Đúng cả 6 nhãn" **KHÔNG** có nghĩa là mẫu đó phải mang đủ 6 hành vi. Nó có nghĩa là **cả 6 câu trả lời có/không đều phải đúng** — kể cả những câu trả lời "không".

**Nhớ lại cách mô hình làm việc.** Với **mỗi** file, mô hình phải trả lời **6 câu hỏi độc lập**:

> "Có phải backdoor không?" · "Có phải stealer không?" · "Có phải loader không?" · "Có phải ransomware không?" · "Có phải banking không?" · "Có phải worm không?"

Một file thật sự chỉ mang 2 hành vi thì **đáp án đúng là 2 câu "có" và 4 câu "không"**. Trả lời "không" mà đúng thì **vẫn tính là đúng**. Chỉ khi **cả 6 câu đều khớp đáp án** thì mẫu đó mới được subset-accuracy tính điểm.

**Xem cụ thể trên M1** — file này thật sự mang `backdoor` và `stealer`:

| Câu hỏi | Đáp án đúng | Mô hình đoán | |
|---|---|---|---|
| backdoor? | **có** | có | ✅ |
| stealer? | **có** | có | ✅ |
| loader? | không | không | ✅ |
| ransomware? | không | không | ✅ |
| banking? | không | không | ✅ |
| worm? | không | không | ✅ |

→ **6/6 câu đúng** → M1 **được tính**. Để ý: chỉ có 2 câu "có", còn lại 4 câu "không" — và 4 câu "không" đó cũng phải đúng.

**Bây giờ xem M2** — file này thật sự **chỉ** mang `ransomware`:

| Câu hỏi | Đáp án đúng | Mô hình đoán | |
|---|---|---|---|
| backdoor? | không | không | ✅ |
| stealer? | không | không | ✅ |
| **loader?** | **không** | **có** | ❌ |
| ransomware? | **có** | có | ✅ |
| banking? | không | không | ✅ |
| worm? | không | không | ✅ |

→ **5/6 câu đúng**, nhưng vẫn **KHÔNG được tính**. Mô hình nói thừa `loader` — một câu trả lời "có" cho thứ không hề có. Sai một câu là hỏng cả mẫu.

**Công thức:**

$$\text{subset-accuracy} = \frac{\text{số mẫu có CẢ 6 câu trả lời đều đúng}}{\text{tổng số mẫu}}$$

Áp vào cả bốn mẫu: M1 ✅ (6/6) · M2 ❌ (5/6) · M3 ❌ (5/6) · M4 ✅ (6/6)

$$\text{subset-accuracy} = \frac{2}{4} = 0{,}50$$

(Tên tiếng Anh khác của nó là *exact match ratio* — "tỉ lệ khớp hoàn toàn".)

⚠️ **Hãy để ý con số này.** Mô hình chỉ sai **2 trong 24 câu** — tức **91,7% số câu là đúng** — vậy mà subset-accuracy chỉ **50%**. Không có gì sai cả: hai câu sai đó rơi vào **hai mẫu khác nhau**, nên chúng phá hỏng **hai mẫu** chứ không phải một.

**Vì sao dùng nó:** vì bốn chỉ số kia đều tổng hợp **theo nhãn**, nên chúng có thể rất đẹp trong khi **chưa mẫu nào được mô tả đúng hoàn toàn**. Với một analyst muốn nhận đủ hồ sơ hành vi của một file — biết chính xác nó làm gì và **không làm gì** — subset-accuracy mới là con số họ quan tâm.

**Vì sao nó luôn thấp hơn hẳn:** nó **cộng dồn 6 cơ hội sai độc lập**. Nếu mỗi câu trả lời đúng với xác suất $p = 0{,}94$ thì xác suất cả sáu cùng đúng là

$$0{,}94^6 \approx 0{,}69$$

— khớp gần đúng với con số 0,679 quan sát được trong khóa luận. **Đây là hành vi bình thường của bài toán đa nhãn, không phải dấu hiệu mô hình kém.**

> 💡 **Nếu hội đồng hỏi "sao subset-accuracy thấp thế":**
> *"Dạ chỉ số này đòi hỏi cả sáu câu trả lời có/không của một mẫu đều phải đúng đồng thời, kể cả các câu trả lời 'không'. Nó cộng dồn sáu cơ hội sai độc lập, nên luôn thấp hơn hẳn các chỉ số tính theo từng nhãn. Macro-AUC 0,951 cho thấy khả năng xếp hạng theo từng nhãn vẫn rất tốt — chỉ là không phải lúc nào cả sáu cũng cùng đúng một lúc."*

---

### ④ và ⑤ — mAP và macro ROC-AUC: hai chỉ số không phụ thuộc ngưỡng

Ba chỉ số trên đều tính từ bảng ✅/❌, tức là **sau khi đã chốt câu trả lời có/không**. Nhưng mô hình thực ra **không trả lời có/không** — nó trả về **một điểm số**, rồi ta mới cắt ở ngưỡng 0,5 để biến thành có/không.

#### 📌 "Điểm số" là gì và lấy ở đâu trong hệ thống của nhóm

Đây là đường đi đầy đủ của một file, ứng với đúng pipeline ở **slide 45**:

```
file PE  →  ảnh 3 kênh 224×224  →  DenseNet121  →  lớp cuối cùng
                                                        ↓
                                          6 số thô (gọi là logit),
                                          giá trị bất kỳ, có thể âm
                                                        ↓
                                            áp hàm sigmoid cho TỪNG số
                                                        ↓
                              6 điểm số, mỗi điểm nằm trong khoảng (0; 1)
```

Hàm sigmoid chính là thứ ép con số thô về khoảng 0–1:

$$\sigma(z) = \frac{1}{1 + e^{-z}}$$

Áp **độc lập cho từng nhãn**, không ràng buộc tổng — vì một file có thể mang nhiều hành vi cùng lúc. (Đây là lý do slide 45 ghi *"6-label sigmoid for behavior"* thay vì softmax. Chi tiết ở [B.9](#b9).)

👉 **6 điểm số đó chính là "điểm số" mà mAP và AUC dùng.** Chúng có trước ngưỡng — ngưỡng chỉ là bước cắt phía sau.

#### Bạn đã nhìn thấy chúng rồi, ngay trên slide demo

Ở **slide 43**, phần *Behavior prediction* hiển thị đúng những con số này:

| Thứ slide hiện | Thực chất là | Ghi chú |
|---|---|---|
| `backdoor 98.5%` | điểm sigmoid của nhãn backdoor = 0,985 | trên ngưỡng → được bật |
| `banking 97.7%` | điểm sigmoid của nhãn banking = 0,977 | trên ngưỡng → được bật |
| `stealer 84.7%` | điểm sigmoid của nhãn stealer = 0,847 | trên ngưỡng → được bật |
| `Active threshold 50.0%` | **chính là ngưỡng 0,5** | ranh giới bật/tắt |
| `5 active behaviors` | số nhãn có điểm vượt 0,5 | kết quả sau khi cắt |

Ba nhãn còn lại vẫn **có điểm số**, chỉ là điểm dưới 0,5 nên không hiện trong danh sách "active". **mAP và AUC vẫn dùng cả 6 điểm đó**, kể cả các nhãn bị tắt.

Tương tự với hai nhiệm vụ kia:

| Nhiệm vụ | Hàm đầu ra | Mỗi file cho ra | Nhìn thấy ở đâu |
|---|---|---|---|
| Phát hiện (slide 27) | softmax 2 lớp | **1 điểm** — xác suất là mã độc | slide 42: `Screening score 1.000` |
| Phân loại họ (slide 38) | softmax 16 lớp | **16 điểm**, cộng lại bằng 1 | slide 43: `Trickbot 100.0%`, `Locker 0.0%`… |
| Hành vi (slide 33) | **sigmoid 6 nhãn** | **6 điểm độc lập**, không cộng thành 1 | slide 43: bảng behavior |

> ⚠️ Slide 42 có ghi rõ *"điểm số này là đầu ra chưa hiệu chỉnh của mô hình, không phải xác suất đã được calibrate"*. Nghĩa là điểm 0,9 **không** đồng nghĩa "xác suất 90%". Mô hình được huấn luyện để **xếp hạng đúng**, chứ không được huấn luyện để con số khớp tần suất thực tế. Nhưng để tính AUC và mAP thì **chỉ cần thứ tự đúng là đủ** — chính vì vậy hai chỉ số này vẫn dùng được bình thường trên điểm chưa calibrate.

#### Vì sao cần hai chỉ số không dùng ngưỡng

**Vấn đề:** ngưỡng 0,5 là **một lựa chọn, không phải quy luật**. Nếu nhóm chỉ báo cáo F1, người đọc có quyền nghi ngờ rằng nhóm đã chọn ngưỡng có lợi cho mình. Bảng 4.4 trong khóa luận cho thấy nghi ngờ đó không phải vô căn cứ: chuyển ngưỡng từ 0,5 sang 0,19 làm F1 đổi từ 0,9841 lên 0,9845.

**Giải pháp:** hai chỉ số dưới đây **không dùng ngưỡng nào cả** — chúng chỉ nhìn vào **thứ tự xếp hạng** của các mẫu theo điểm số. Đổi ngưỡng bao nhiêu cũng không làm chúng nhúc nhích.

#### "Thứ hạng" là gì — và xếp hạng cái gì

**"Thứ hạng" đơn giản là vị trí sau khi sắp xếp.** Không có gì hơn thế: xếp các con số từ cao xuống thấp, cái cao nhất là hạng 1, cái tiếp theo là hạng 2, v.v.

⚠️ **Nhưng xếp hạng CÁI GÌ? Đây mới là chỗ dễ nhầm.**

Trên **slide 43**, bạn thấy 6 hành vi của **một file** được xếp từ cao xuống thấp: `backdoor 98.5%` rồi `banking 97.7%` rồi `stealer 84.7%`… **Đó KHÔNG phải cái dùng để tính AUC.**

Để tính AUC, ta làm **ngược lại**: cố định **một nhãn**, rồi xếp hạng **tất cả các file** theo điểm số của riêng nhãn đó.

| | Slide 43 xếp hạng | AUC xếp hạng |
|---|---|---|
| Cố định | **một file** | **một nhãn** |
| Sắp xếp | 6 nhãn của file đó | **1.444 file** của tập test |
| Mục đích | cho người dùng xem hành vi nào nổi bật nhất | đánh giá mô hình |

Nói cách khác: muốn tính AUC cho nhãn `stealer`, ta lấy **điểm stealer của cả 1.444 file** trong tập test, đổ vào một danh sách, rồi sắp xếp từ cao xuống thấp. Làm y như vậy cho 5 nhãn còn lại, được 6 giá trị AUC, rồi trung bình lại thành **macro ROC-AUC**.

**Ví dụ với 6 file.** Giả sử tập test chỉ có 6 file. Đây là **điểm stealer** của từng file, theo thứ tự file gốc — chưa sắp xếp gì:

| File | Điểm `stealer` | Thật sự là stealer? |
|---|---|---|
| F1 | 0,20 | ❌ không |
| F2 | 0,95 | ✅ có |
| F3 | 0,45 | ✅ có |
| F4 | 0,05 | ❌ không |
| F5 | 0,80 | ✅ có |
| F6 | 0,60 | ❌ không |

Giờ **sắp xếp theo điểm số giảm dần** — cột "Thứ hạng" chính là vị trí sau khi sắp:

| Thứ hạng | File | Điểm số | Thật sự là stealer? |
|---|---|---|---|
| **1** | F2 | 0,95 | ✅ có |
| **2** | F5 | 0,80 | ✅ có |
| **3** | F6 | 0,60 | ❌ không |
| **4** | F3 | 0,45 | ✅ có |
| **5** | F1 | 0,20 | ❌ không |
| **6** | F4 | 0,05 | ❌ không |

👉 **Một mô hình hoàn hảo sẽ đẩy toàn bộ dấu ✅ lên trên cùng.** Ở đây gần được vậy, chỉ có F6 (❌) chen vào hạng 3, đứng trên F3 (✅) — đó chính là chỗ mô hình xếp sai thứ tự, và cũng là chỗ AUC bị trừ điểm.

**ROC-AUC** trả lời: *"Bốc ngẫu nhiên một mẫu **có** nhãn và một mẫu **không có** nhãn — xác suất mô hình chấm mẫu **có** điểm cao hơn là bao nhiêu?"*

Ở đây có 3 mẫu có × 3 mẫu không = **9 cặp**. Đếm số cặp xếp đúng thứ tự:

- 0,95 thắng cả 0,60 · 0,20 · 0,05 → **3 đúng**
- 0,80 thắng cả 0,60 · 0,20 · 0,05 → **3 đúng**
- 0,45 **thua** 0,60, nhưng thắng 0,20 · 0,05 → **2 đúng**

$$\text{AUC} = \frac{8}{9} = 0{,}889$$

**AP (Average Precision)** trả lời câu khác: *"Đi từ trên xuống, mỗi lần gặp một mẫu đúng thì tới thời điểm đó độ chính xác là bao nhiêu? Lấy trung bình các giá trị đó."*

- Hạng 1 gặp mẫu đúng → đã lấy 1 mẫu, đúng 1 → precision $= 1/1 = 1{,}00$
- Hạng 2 gặp mẫu đúng → đã lấy 2, đúng 2 → precision $= 2/2 = 1{,}00$
- Hạng 3 là mẫu sai → không tính
- Hạng 4 gặp mẫu đúng → đã lấy 4, đúng 3 → precision $= 3/4 = 0{,}75$

$$\text{AP} = \frac{1{,}00 + 1{,}00 + 0{,}75}{3} = 0{,}917$$

#### Bước cuối: gộp 6 nhãn thành một con số

**Đúng vậy** — cách tính đúng như bạn nói: **tính riêng cho từng nhãn, rồi cộng lại chia 6.**

$$\text{mAP} = \frac{AP_{\text{backdoor}} + AP_{\text{stealer}} + AP_{\text{loader}} + AP_{\text{ransomware}} + AP_{\text{banking}} + AP_{\text{worm}}}{6}$$

$$\text{macro ROC-AUC} = \frac{AUC_{\text{backdoor}} + AUC_{\text{stealer}} + \dots + AUC_{\text{worm}}}{6}$$

Chữ **m** trong mAP chính là *mean* — trung bình. Chữ **macro** trong macro-AUC cũng mang đúng nghĩa đó: **mỗi nhãn một phiếu bằng nhau**, y hệt macro-F1 ở mục ①.

**Toàn bộ quy trình, cho một nhãn:**

```
1. Lấy điểm số của nhãn đó trên CẢ 1.444 file test
2. Sắp xếp 1.444 file từ điểm cao xuống thấp
3. Đối chiếu với đáp án đúng → tính ra AP và AUC cho nhãn này
```

Lặp 3 bước đó **6 lần**, mỗi lần cho một nhãn → được 6 giá trị AP và 6 giá trị AUC. Cộng lại chia 6 là xong.

**Kiểm chứng ngay trên slide 34.** Cột ROC-AUC của slide đó chính là 6 giá trị AUC nói trên:

| Hành vi | ROC-AUC |
|---|---|
| worm | 0,995 |
| ransomware | 0,968 |
| banking | 0,948 |
| backdoor | 0,947 |
| loader | 0,929 |
| stealer | 0,919 |
| | |

$$\text{macro ROC-AUC} = \frac{0{,}995 + 0{,}968 + 0{,}948 + 0{,}947 + 0{,}929 + 0{,}919}{6} = \frac{5{,}706}{6} = \mathbf{0{,}951}$$

👉 Đúng bằng con số ở **slide 33**. Đây là phép tính bạn có thể làm ngay trước hội đồng nếu bị hỏi con số 0,951 ở đâu ra — y như cách macro-F1 = 0,838 ra từ cột F1.

⚠️ **Với mAP thì không kiểm chứng được như vậy**, vì slide 34 **không có cột AP**. Cách tính hoàn toàn giống — tính AP cho từng nhãn rồi chia 6 — nhưng 6 giá trị AP trung gian không được in ra slide, chỉ có kết quả cuối là **0,904**. Nếu hội đồng hỏi, cứ nói rõ như vậy.

> **Vì sao cần cả hai, không chỉ một?** Vì chúng **khác nhau ở cách đối xử với lớp thiểu số**. ROC-AUC **lạc quan hơn** khi nhãn dương hiếm: mẫu số của FPR là *toàn bộ* mẫu âm (rất đông) nên vài chục báo nhầm cũng chỉ làm FPR nhích nhẹ. Precision thì có mẫu số là số ca *được dự đoán* dương, nên phản ứng mạnh hơn nhiều.
>
> Đó chính là lý do trong khóa luận **mAP (0,904) thấp hơn macro-AUC (0,951)** — mAP là thước đo khắt khe hơn. Báo cáo cả hai cho thấy nhóm **không chọn con số đẹp hơn để trưng ra**.

📈 Muốn hiểu sâu ROC-AUC bằng hình ảnh tương tác, xem trang **"ROC-AUC và ngưỡng quyết định"**.

---

### Bảng tổng kết

| Đại lượng | Giá trị | Gộp theo chiều nào | Dùng ngưỡng? | Nó chống lại điều gì |
|---|---|---|---|---|
| **macro-F1** | 0,838 | Theo nhãn, mỗi nhãn $1/6$ | Có (0,5) | Chống **giấu nhãn yếu** |
| **micro-F1** | 0,822 | Theo nhãn, nhãn đông chi phối | Có (0,5) | Chống **macro thổi phồng nhờ nhãn ít mẫu** |
| **mAP** | 0,904 | Theo nhãn, dựa trên xếp hạng | **Không** | Chống **phụ thuộc ngưỡng 0,5** |
| **macro ROC-AUC** | 0,951 | Theo nhãn, dựa trên xếp hạng | **Không** | Chống **kết luận sai vì chọn sai điểm vận hành** |
| **subset-accuracy** | 0,679 | **Theo mẫu** — cả 6 câu trả lời phải đúng | Có (0,5) | Chống **báo cáo theo nhãn che giấu lỗi theo mẫu** |

### Nói gọn: bốn cặp đối lập

Bốn câu hỏi trên, gói lại thành bốn cặp để dễ nhớ:

| Cặp | Câu hỏi phân biệt |
|---|---|
| macro **vs** micro | Mỗi nhãn một phiếu, hay nhãn đông nhiều phiếu? |
| F1 **vs** mAP/AUC | Tại một ngưỡng, hay trên mọi ngưỡng? |
| mAP **vs** ROC-AUC | Khắt khe hay lạc quan với nhãn hiếm? |
| Bốn cái đầu **vs** subset-accuracy | Đúng từng nhãn, hay đúng cả mẫu? |

> **Câu chốt nếu bị hỏi "sao cần tận 5 chỉ số":**
> *"Dạ năm chỉ số này không phải để cho nhiều. Bốn cái đầu đo theo nhãn nên có thể đẹp trong khi không mẫu nào đúng trọn vẹn — subset-accuracy bịt lỗ đó. Macro có thể đẹp nhờ nhãn ít mẫu — micro bịt lỗ đó. F1 có thể đẹp nhờ chọn ngưỡng may mắn — mAP và AUC bịt lỗ đó. Và AUC lạc quan với lớp thiểu số — mAP bịt lỗ đó. Bỏ bất kỳ cái nào cũng để lại một cách đọc sai."*

💡 **Cách nói gọn nếu bị thúc giờ:** *"Hai chỉ số F1 đo tại ngưỡng vận hành, mAP và AUC đo độc lập ngưỡng, subset-accuracy đo theo mẫu thay vì theo nhãn."*

Chi tiết công thức: [B.6](#b6) macro/micro · [B.7](#b7) subset-accuracy · [B.8](#b8) mAP.

---

## 1.6 — SLIDE 34: Bảng theo từng hành vi, và cột Support

| Cột | Nghĩa |
|---|---|
| Precision · Recall · F1 · ROC-AUC | Như 1.1, nhưng tính **riêng cho từng nhãn** |
| **Support** | **Số mẫu trong tập test thực sự mang nhãn đó** (ground truth), **không phải** số ca mô hình dự đoán |

Đọc dòng `ransomware · support 441` là: *trong 1.444 mẫu test, có 441 mẫu thật sự là ransomware.* Precision, Recall và F1 của dòng đó được tính trên chính 441 mẫu này.

| Hành vi | F1 | Support |
|---|---|---|
| worm | 0,967 | 89 |
| ransomware | 0,889 | 441 |
| backdoor | 0,817 | 415 |
| loader | 0,804 | 509 |
| banking | 0,799 | 147 |
| stealer | 0,754 | 379 |
| | | **Tổng 1.980** |

**Vì sao cần cột Support:** nó cho biết **mức tin cậy của từng dòng**. F1 tính trên 509 mẫu (loader) đáng tin hơn hẳn F1 tính trên 89 mẫu (worm) — với 89 mẫu, chỉ vài ca đổi kết quả là con số nhảy đáng kể. Khi phát biểu "worm dễ nhất", cột support tự động kèm cảnh báo rằng kết luận đó dựa trên ít dữ liệu nhất.

⚠️ **Câu bẫy rất dễ bị hỏi:** *"Cộng cột support được 1.980, mà tập test chỉ có 1.444 mẫu — sai ở đâu?"*

> "Dạ không sai ạ. Đây là bài toán **đa nhãn**, một mẫu có thể mang nhiều hành vi cùng lúc — một mẫu vừa là backdoor vừa là stealer thì được đếm ở cả hai dòng. Trung bình mỗi mẫu mang 1.980 chia 1.444, tức khoảng **1,37 nhãn**. Nếu là bài toán đơn nhãn thì tổng support bắt buộc phải bằng đúng 1.444."

**Liên kết slide 33 ↔ 34** — nếu bị hỏi macro-F1 ở slide trước từ đâu ra, tính ngay tại chỗ:

$$\text{macro-F1} = \frac{0{,}967 + 0{,}889 + 0{,}817 + 0{,}804 + 0{,}799 + 0{,}754}{6} = \frac{5{,}030}{6} = 0{,}838$$

Đúng bằng con số ở slide 33. Cột support **không tham gia** phép tính này — đó chính là điều làm nó là *macro* chứ không phải *weighted*.

---

## 1.7 — SLIDE 38: Kết quả phân loại 16 họ

| Đại lượng | Nghĩa |
|---|---|
| **Macro-F1** | Trung bình F1 của 16 lớp, **mỗi lớp trọng số $1/16$** — chỉ số chính |
| **Accuracy** | Tỉ lệ dự đoán đúng trên 1.166 mẫu test |
| **Top-3 Accuracy** | Tỉ lệ mẫu có **lớp đúng nằm trong 3 lớp điểm cao nhất** — xem giải thích kỹ bên dưới |
| **Params** | Số tham số của mạng |

⚠️ **Câu rất dễ bị hỏi:** *"Sao macro-F1 chỉ 0,89 mà accuracy tới 0,93?"*

> "Dạ vì hai chỉ số cân trọng số khác nhau. **Macro-F1 cho mọi lớp trọng số bằng nhau** nên các lớp nhỏ và khó — Emotet F1 chỉ 0,6494, RedLineStealer 0,7347 — kéo tụt chỉ số này xuống. Còn **accuracy bị các lớp lớn và dễ chi phối**: Mediyes, Winwebsec, Zeroaccess đều trên 0,99 và chiếm phần lớn tập test. Nhóm chọn macro-F1 làm chỉ số chính chính vì nó **không cho phép giấu các lớp yếu**." Chi tiết ở [B.6](#b6).

**Vì sao Top-3 có ý nghĩa thực tế:** khoảng 0,97 ở cả ba mô hình. Ngay cả khi đoán sai họ chính xác, họ đúng gần như luôn nằm trong ba ứng viên hàng đầu — một **danh sách rút gọn hữu ích cho analyst** khi điều tra thủ công.

### 📌 Top-3 Accuracy — giải thích kỹ

**Nhắc lại mô hình họ trả về cái gì.** Không phải một cái tên. Nó dùng **softmax 16 lớp**, tức là trả về **16 điểm số**, mỗi lớp một điểm, và **16 điểm đó cộng lại bằng đúng 1**.

Từ 16 điểm ấy, có hai cách chấm điểm mô hình:

| Cách chấm | Quy tắc | Tên gọi |
|---|---|---|
| Nghiêm ngặt | Lớp có **điểm cao nhất** phải đúng | **Accuracy** (còn gọi là top-1) |
| Nới lỏng | Lớp đúng chỉ cần nằm trong **3 lớp điểm cao nhất** | **Top-3 Accuracy** |

**Ví dụ cụ thể.** Một file thật sự thuộc họ **Emotet**. Mô hình chấm điểm 16 lớp, sắp từ cao xuống thấp:

| Hạng | Lớp | Điểm |
|---|---|---|
| 1 | NjRat | 0,42 |
| **2** | **Emotet** ← đáp án đúng | **0,31** |
| 3 | Trickbot | 0,12 |
| 4 | RedLineStealer | 0,06 |
| 5 | Zbot | 0,04 |
| 6–16 | 11 lớp còn lại | tổng 0,05 |

- **Accuracy (top-1):** ❌ **sai** — lớp cao nhất là NjRat, không phải Emotet.
- **Top-3 Accuracy:** ✅ **đúng** — Emotet đứng hạng 2, nằm trong 3 hạng đầu.

👉 Đây là **cùng một dự đoán**, chỉ khác cách chấm. Nên **Top-3 luôn lớn hơn hoặc bằng Accuracy**, không bao giờ nhỏ hơn.

**Đọc con số của khóa luận:**

$$\text{Accuracy} = 0{,}9322 \qquad \text{Top-3} = 0{,}9714$$

Khoảng cách **3,9 điểm** chính là tỉ lệ mẫu rơi vào đúng tình huống trên: mô hình **đoán trượt hạng 1, nhưng lớp đúng vẫn nằm ở hạng 2 hoặc 3**. Nói cách khác, trong số ~6,8% mẫu bị đoán sai, có tới hơn **một nửa** mà đáp án đúng chỉ trượt xuống hạng 2–3 chứ không văng đi đâu xa.

**Vì sao chỉ số này đáng báo cáo — không phải để làm đẹp số liệu.** Trong thực tế, phân loại họ mã độc **không phải là quyết định tự động cuối cùng**. Nó là bước hỗ trợ điều tra: analyst nhận kết quả rồi tự xác minh. Với họ, sự khác biệt giữa

> *"hệ thống nói Emotet, mà sai"*

và

> *"hệ thống đưa ra 3 khả năng, trong đó có Emotet"*

là **rất lớn**. Trường hợp thứ hai vẫn thu hẹp không gian tìm kiếm từ 16 họ xuống 3 — tiết kiệm phần lớn công sức. Top-3 = 0,97 nghĩa là **97% thời gian, danh sách rút gọn đó chứa đáp án đúng**.

📱 **Bạn đã thấy nó trên slide 43.** Phần *Malware family ranking* của demo hiển thị đúng **3 dòng đầu** — `Trickbot`, `Locker`, `Liberumrat` — kèm nút **"Show all 16 classes"**. Đó chính là danh sách top-3 đang nói tới.

⚠️ **Một lưu ý để không bị bắt bẻ:** top-3 dễ hơn top-1 nên **luôn cao hơn**, và con số cao không tự động là thành tích. Mốc so sánh: nếu đoán bừa trên 16 lớp thì top-1 chỉ được $1/16 = 6{,}25\%$ và top-3 được $3/16 = 18{,}75\%$. Con số 0,971 vẫn vượt rất xa mốc đó, nên nó là kết quả thật — chỉ cần trình bày **kèm** accuracy chứ đừng trình bày **thay** accuracy.


---

## 1.8 — SLIDE 39: Sáu chỉ số chi phí

| Đại lượng | Nghĩa | Phụ thuộc phần cứng? |
|---|---|---|
| **Time / epoch** | Giây cho một vòng qua toàn tập train | **Có** |
| **Total training time** | Tổng thời gian tới lúc early-stop = time/epoch × số epoch | **Có** |
| **Number of epochs** | Số vòng huấn luyện trước khi early stopping dừng lại (patience 6) | Không |
| **Peak GPU memory** | Bộ nhớ GPU cao nhất chiếm dụng lúc train (MB) | **Có** |
| **Params** | Số tham số học được (triệu) | Không |
| **GMACs** | Tỉ phép nhân-cộng cho một lần forward một ảnh | Không |

⚠️ **Nghịch lý cần giải thích được:** DenseNet121 có **ít tham số nhất** (6,96 M so với 23,5 M của ResNet50) nhưng lại **tốn bộ nhớ GPU nhiều hơn** (2.169 MB so với 1.722 MB).

> "Dạ vì **tham số** và **bộ nhớ lúc train** là hai thứ khác nhau. Dense connectivity hoạt động bằng cách **nối chồng feature map**, nên số **activation** phải giữ trong bộ nhớ để lan truyền ngược **tăng theo độ sâu**, dù **trọng số** thì không tăng. Tham số nằm ở trọng số; bộ nhớ lúc train chủ yếu nằm ở activation. Đây chính là lý do nhóm dùng **ResNet50**, chứ không phải DenseNet, làm backbone cho lưới ablation ở 448² — nơi bộ nhớ là ràng buộc cứng vì GPU chỉ có 8 GB."

Chi tiết ở [B.12](#b12).

---

## 1.9 — Đại lượng thống kê xuất hiện rải rác

| Ký hiệu | Nghĩa | Xuất hiện ở |
|---|---|---|
| **mean ± std** | Trung bình ± độ lệch chuẩn qua 3 seed | Slide 24, 25, 27, 38 |
| **3 seeds** | Ba giá trị khởi tạo ngẫu nhiên cố định: **42, 123, 2026** | Toàn bộ kết quả |
| **p-value** | Xác suất quan sát được chênh lệch lớn như vậy **nếu thực tế hai cấu hình không khác gì nhau**. Quy ước p < 0,05 là "có ý nghĩa thống kê" | Slide 24 |
| **t** | Thống kê kiểm định t-test bắt cặp | Slide 24 |

**Vì sao phải chạy 3 seed:** mạng nơ-ron khởi tạo trọng số ngẫu nhiên, nên hai lần chạy cùng cấu hình vẫn ra kết quả khác nhau. Nếu chỉ chạy một lần, ta **không phân biệt được** "cấu hình A tốt hơn B" với "lần chạy này may hơn lần kia". Ba seed cho phép ước lượng độ dao động và chạy kiểm định thống kê.

⚠️ **Hạn chế nhóm chủ động thừa nhận:** ba seed là **rất ít** về mặt power thống kê. Vì vậy nhóm **cố ý không** chạy kiểm định trên trục kênh, và chỉ tuyên bố Finding 1 là *"xu hướng được dữ liệu ủng hộ"* chứ không phải kết luận đã kiểm định. Chi tiết ở [B.10](#b10).

---

## 1.10 — SLIDE 42: Đại lượng trên giao diện demo

| Đại lượng | Nghĩa |
|---|---|
| **Screening score** | Đầu ra thô của mô hình detection, khoảng [0, 1] |
| **Configured threshold** | Ngưỡng đang cấu hình, mặc định 0,500 |
| **Suspicion level** | Nhãn diễn giải cho người dùng (Very high / High / …) |

⚠️ Giao diện ghi rõ hai câu, và **nên đọc nguyên văn khi demo**: *"đây không phải bằng chứng file là mã độc"* và *"điểm số này là đầu ra chưa hiệu chỉnh của mô hình, không phải xác suất đã được calibrate"*.

> Nếu bị hỏi *"chưa calibrate nghĩa là sao?"*: "Dạ nghĩa là điểm 0,9 **không** đồng nghĩa với 'xác suất 90% là mã độc'. Mô hình được huấn luyện để **xếp hạng đúng**, chứ không được huấn luyện để con số đầu ra khớp với tần suất thực tế. Muốn diễn giải nó như xác suất thì cần một bước hiệu chỉnh riêng — ví dụ Platt scaling hoặc isotonic regression — mà nhóm chưa làm."

---
---

# PHẦN 2 — GIẢI THÍCH CHI TIẾT CÁC CÔNG THỨC

> Phần này để **hiểu và trả lời câu hỏi**, không đọc trên sân khấu.
> Mỗi mục có: công thức → nghĩa từng ký hiệu → cách hoạt động → tại sao lại thiết kế như vậy → cách nói ra miệng trong 30 giây.

---

<a id="b1"></a>

## B.1 — Công thức (3.1): Cấu trúc ảnh composite 3 kênh

$$\mathbf{X} \in \mathbb{R}^{3 \times H \times W}$$

### 📌 Trước hết: "tensor" là gì?

**Tensor chỉ là cái tên chung cho một mảng số nhiều chiều.** Không có gì huyền bí — nó là sự tổng quát hóa của những khái niệm bạn đã quen:

| Số chiều | Tên quen thuộc | Ví dụ | Cách viết |
|---|---|---|---|
| 0 chiều | **Số vô hướng** (scalar) | `7` | một con số |
| 1 chiều | **Vector** | `[3, 8, 1, 9]` | một dãy số |
| 2 chiều | **Ma trận** (matrix) | bảng 448 cột × 224 hàng | một bảng số |
| **3 chiều** | **Tensor bậc 3** | 3 bảng số xếp chồng | **← trường hợp của nhóm** |
| 4 chiều trở lên | Tensor bậc 4, 5… | một *batch* gồm 32 ảnh 3 chiều | — |

Nói cách khác: vector là tensor 1 chiều, ma trận là tensor 2 chiều. Khi vượt quá 2 chiều thì tiếng Việt không còn từ riêng nữa, nên người ta gọi chung là **tensor**.

**Áp vào bài toán này.** Ký hiệu $\mathbb{R}^{3 \times H \times W}$ đọc là *"một mảng số thực có kích thước 3 × H × W"*, tức là **3 bảng số, mỗi bảng có H hàng và W cột, xếp chồng lên nhau**:

```
              W = 448 cột
        ┌─────────────────────┐
       ┌┴────────────────────┐│  ← Bảng 3: ASCII ratio
      ┌┴────────────────────┐││  ← Bảng 2: entropy
      │                     │││  ← Bảng 1: grayscale
H hàng│   mỗi ô = 1 số      │├┘
      │                     ├┘
      └─────────────────────┘
```

Muốn lấy ra một con số cụ thể, ta cần **ba chỉ số**: $\mathbf{X}[c, i, j]$ — kênh $c$, hàng $i$, cột $j$. Ví dụ $\mathbf{X}[2, 100, 50]$ là giá trị entropy tại pixel ở hàng 100, cột 50.

**Vì sao dùng đúng từ "tensor" chứ không nói "ảnh":**

1. Đây là **định dạng dữ liệu bắt buộc** của PyTorch/TensorFlow. Mọi thứ chạy qua mạng nơ-ron đều phải ở dạng tensor, vì GPU được thiết kế để nhân các mảng nhiều chiều rất nhanh.
2. Trong lúc huấn luyện, thứ thực sự đưa vào mạng còn thêm một chiều nữa: **batch**. Tức là $32 \times 3 \times 224 \times 224$ — tensor **4 chiều**, gồm 32 ảnh xử lý cùng một lúc. Đến đây thì gọi là "ảnh" không còn chính xác nữa.
3. Từ "ảnh" gợi ý thứ để nhìn bằng mắt; từ "tensor" nhấn mạnh rằng đây là **cấu trúc số liệu** — và bản chất pipeline của nhóm chỉ là biến đổi số, hoàn toàn không cần con người nhìn vào.

💡 **Nếu hội đồng hỏi "tensor là gì" — trả lời 15 giây:**
> "Dạ tensor là mảng số nhiều chiều ạ. Vector là tensor 1 chiều, ma trận là tensor 2 chiều; khi lên 3 chiều trở lên thì gọi chung là tensor. Ở đây $\mathbb{R}^{3 \times H \times W}$ nghĩa là ba bảng số cùng kích thước xếp chồng lên nhau — bảng grayscale, bảng entropy và bảng ASCII — và đây cũng chính là định dạng đầu vào mà PyTorch yêu cầu."

### Nghĩa từng ký hiệu

| Ký hiệu | Nghĩa |
|---|---|
| $\mathbf{X}$ | Tensor ảnh đầu ra của một file PE (mảng số 3 chiều — xem giải thích ở trên) |
| $3$ | Số kênh: kênh 1 grayscale, kênh 2 entropy, kênh 3 ASCII ratio |
| $H$ | Chiều cao ảnh (số hàng) — được tính động theo kích thước file |
| $W$ | Chiều rộng ảnh — **cố định = 448** |
| $\mathbb{R}$ | Giá trị thực; sau chuẩn hóa nằm trong khoảng [0, 255] rồi được scale |

**Cách hoạt động**

Đây không phải một phép tính mà là **khai báo cấu trúc dữ liệu**. Nó nói rằng: mỗi file PE được biến thành đúng một tensor 3 chiều, trong đó cả 3 lát cắt (slice) theo chiều kênh đều có **cùng kích thước H×W** và **cùng chỉ số pixel tương ứng cùng một vị trí byte**.

Đây chính là điều kiện **pixel-aligned** (căn chỉnh theo pixel). Pixel ở tọa độ (i, j):
- Kênh 1 cho biết **giá trị byte** tại vị trí đó
- Kênh 2 cho biết **entropy của khối 256 byte chứa vị trí đó**
- Kênh 3 cho biết **tỉ lệ ASCII của cùng khối đó**

**Vì sao thiết kế như vậy**

CNN học bằng filter tích chập trượt trên không gian. Nếu ba kênh không căn chỉnh, filter sẽ ghép nhầm entropy của vùng A với byte của vùng B → vô nghĩa. Nhờ căn chỉnh, một filter 3×3×3 có thể học được luật kiểu: *"vùng có entropy cao NHƯNG ASCII thấp VÀ texture nhiễu → payload đã bị mã hóa"*. Đó là mối liên hệ mà ảnh xám đơn kênh không thể biểu diễn được.

**Nói 30 giây:**
> "Công thức 3.1 khai báo rằng mỗi file trở thành một tensor 3×H×W, ba kênh cùng kích thước và căn chỉnh theo từng pixel. Nhờ vậy một filter tích chập có thể nhìn đồng thời giá trị byte, entropy và mật độ text tại cùng một vị trí trong file — đây là điều ảnh xám đơn kênh không làm được."

---

<a id="b2"></a>

## B.2 — Công thức (3.2): Kênh 1 — Grayscale & chiều cao ảnh

$$P_i = B_i, \quad B_i \in [0, 255]$$
$$H = \left\lceil \frac{\text{Length(Byte Stream)}}{448} \right\rceil$$

### 📌 Trước hết: $B_i$ và $P_i$ là gì?

Chữ $i$ chỉ là **số thứ tự** — byte thứ nhất, byte thứ hai, byte thứ ba…

- $B_i$ = **B**yte thứ $i$ trong file (B = Byte)
- $P_i$ = **P**ixel thứ $i$ trong ảnh (P = Pixel)

**Vì sao byte lại là một con số từ 0 đến 255?** Một byte gồm 8 bit, mỗi bit là 0 hoặc 1 → có $2^8 = 256$ tổ hợp, đánh số từ 0 đến 255. Máy tính lưu **mọi thứ** dưới dạng byte, kể cả file `.exe`.

**Vì sao pixel xám cũng là một con số từ 0 đến 255?** Vì ảnh xám 8-bit quy ước: 0 = đen tuyệt đối, 255 = trắng tuyệt đối, các số ở giữa là các mức xám.

👉 **Hai thứ này trùng khoảng giá trị với nhau — đó chính là toàn bộ ý tưởng.** Công thức $P_i = B_i$ nói rằng: **lấy nguyên con số của byte làm luôn độ sáng của pixel**, không cộng trừ nhân chia gì cả.

**Ví dụ cụ thể.** Giả sử 6 byte đầu của một file `.exe` là:

| $i$ (vị trí) | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Byte trong file (hex) | `4D` | `5A` | `90` | `00` | `03` | `FF` |
| $B_i$ (thập phân) | 77 | 90 | 144 | 0 | 3 | 255 |
| $P_i$ (độ sáng pixel) | **77** | **90** | **144** | **0** | **3** | **255** |
| Nhìn thấy | xám tối | xám tối | xám vừa | **đen** | gần đen | **trắng** |

Dòng $B_i$ và dòng $P_i$ **giống hệt nhau** — vì $P_i = B_i$. Vậy thôi.

💡 Hai byte đầu `4D 5A` chính là chữ `MZ` trong bảng ASCII — chữ ký bắt buộc mở đầu mọi file PE của Windows. Nên **hai pixel đầu tiên của mọi ảnh trong dataset đều có giá trị 77 và 90**. Đây là một ví dụ đẹp cho thấy cấu trúc file biến thành hoa văn cố định trong ảnh — và đúng là loại tín hiệu mà CNN học được.

**Ý nghĩa của việc "không biến đổi gì":**

| | Có biến đổi | Không biến đổi (cách của nhóm) |
|---|---|---|
| Ví dụ | chuẩn hóa, log, nén màu | $P_i = B_i$ |
| Mất thông tin? | **Có** — hai byte khác nhau có thể ra cùng một pixel | **Không** — ánh xạ 1-1 |
| Đảo ngược được? | Không chắc | **Được** — từ ảnh suy ngược ra file gốc |

Nghĩa là ảnh grayscale **không phải một bản tóm tắt của file — nó chính là file**, chỉ được sắp xếp lại thành hình chữ nhật. Đây là lý do phương pháp này không đánh mất thông tin nào ở bước đầu vào.

### Nghĩa từng ký hiệu

| Ký hiệu | Nghĩa |
|---|---|
| $i$ | Số thứ tự, chạy từ 1 đến độ dài file |
| $B_i$ | Giá trị của byte thứ $i$ trong file, là số nguyên không dấu 8-bit → nằm trong [0, 255] |
| $P_i$ | Giá trị pixel thứ $i$ trong ảnh — **ánh xạ đồng nhất, không biến đổi gì** |
| $\lceil \cdot \rceil$ | Hàm làm tròn lên (ceiling) — ví dụ $\lceil 223{,}2 \rceil = 224$ |
| $448$ | Chiều rộng gốc cố định |

**Cách hoạt động — 3 bước**

1. **Đọc file thành chuỗi 1 chiều.** Một file PE ở mức thấp nhất chỉ là một dãy số từ 0 đến 255. File 100.000 byte → dãy 100.000 số.
2. **Ánh xạ trực tiếp byte → pixel.** Byte giá trị 0 thành pixel đen, byte 255 thành pixel trắng, 128 thành xám giữa. **Không có phép biến đổi nào** — đây là điểm quan trọng: không mất mát thông tin, không nội suy.
3. **Cuộn thành hình chữ nhật.** Cắt dãy mỗi 448 phần tử, mỗi đoạn thành một hàng. Chiều cao $H$ = số hàng cần thiết = làm tròn lên của (độ dài / 448).

**Ví dụ số cụ thể:** file 100.000 byte → $H = \lceil 100000/448 \rceil = \lceil 223,2 \rceil = 224$ hàng. Hàng cuối chỉ có $100000 - 223 \times 448 = 96$ byte thật, 352 vị trí còn lại được **zero-padding**. Padding **chỉ áp dụng cho hàng cuối cùng**.

**Vì sao dùng chiều rộng CỐ ĐỊNH mà không tỉ lệ theo kích thước file**

Theo phương pháp của Chaganti et al. (2022). Nếu chiều rộng thay đổi theo file, thì một cấu trúc nhị phân giống hệt nhau (ví dụ bảng import, alignment padding, ranh giới section) sẽ bị **kéo giãn khác nhau** ở các file khác nhau → CNN không thể học được nó như một mẫu chung. Chiều rộng cố định đảm bảo **translation invariance**: cùng một khối code luôn tạo ra cùng một texture, bất kể file to hay nhỏ.

**Hai ngưỡng lọc kích thước**
- File **< 4 KB** (~44 file): loại bỏ — chuỗi byte quá ngắn, không tạo được texture có ý nghĩa
- File **> 30 MB** (~185 file): cắt lấy 30 MB đầu — cắt từ đuôi để **giữ nguyên PE header, bảng section và phần .text đầu tiên**, là nơi tập trung tín hiệu tĩnh dày đặc nhất

**Nói 30 giây:**
> "Kênh 1 là ánh xạ trực tiếp: byte giá trị bao nhiêu thì pixel sáng bấy nhiêu, không biến đổi gì. Chiều rộng cố định 448 nên chiều cao bằng độ dài file chia 448 làm tròn lên, chỉ hàng cuối được zero-pad. Cố định chiều rộng là để cùng một cấu trúc nhị phân luôn tạo ra cùng một texture ở mọi file, giữ được tính bất biến tịnh tiến cho CNN."

---

<a id="b3"></a>

## B.3 — Công thức (3.3): Kênh 2 — Entropy Shannon cục bộ

$$H_e = -\sum_{k=0}^{255} p(k) \log_2 p(k)$$

**Nghĩa từng ký hiệu**

| Ký hiệu | Nghĩa |
|---|---|
| $H_e$ | Entropy cục bộ của cửa sổ đang xét, đơn vị **bit/byte** |
| $k$ | Một **giá trị byte** cụ thể (không phải vị trí!) — tổng chạy qua cả 256 giá trị có thể có, từ 0 đến 255. Xem giải thích ngay dưới |
| $p(k)$ | Tần suất thực nghiệm của giá trị byte $k$ trong cửa sổ = (số lần $k$ xuất hiện) / $L_w$ |
| $L_w$ | Kích thước cửa sổ = **256 byte** |
| $\log_2$ | Logarit cơ số 2 → kết quả tính bằng bit |
| Dấu $-$ | Vì $\log_2 p \le 0$ khi $p \le 1$, nên dấu trừ làm $H_e \ge 0$ |

### 📌 Trước hết: $k$ là gì? (đừng nhầm với $i$ ở mục B.2)

Đây là chỗ dễ nhầm nhất, vì hai mục dùng hai chỉ số **hoàn toàn khác nhau**:

| | $i$ ở mục B.2 | $k$ ở mục B.3 |
|---|---|---|
| Là gì | **Vị trí** — byte thứ mấy trong file | **Một trong 256 con số có thể có** (0, 1, 2, … 255) |
| Gắn với | một byte cụ thể | **không gắn với byte nào cả** |
| Chạy từ | 1 → độ dài file (hàng trăm nghìn) | 0 → 255 (**luôn luôn đúng 256 giá trị**) |
| Câu hỏi | *"Byte ở chỗ này là số mấy?"* | *"Có bao nhiêu byte mang con số này?"* |
| Ví dụ | $B_5 = 200$ → byte **thứ 5** mang giá trị 200 | $k = 77$ → đang hỏi "có mấy byte mang giá trị 77?" |

**Bạn hiểu đúng: "con số mà byte mang" chính là giá trị của byte đó.** Mình viết ô đó tối nghĩa. Nói lại cho dễ:

$k$ giống như **kiểm phiếu bầu cử**. Trên phiếu có sẵn danh sách 256 ứng cử viên, đánh số từ 0 đến 255. Có 256 cử tri đi bầu (256 byte trong cửa sổ). Khi kiểm phiếu, ta **đọc lần lượt từng ứng cử viên trong danh sách** và đếm xem người đó được mấy phiếu:

- $k$ = **số thứ tự ứng cử viên trong danh sách** — ta phải đọc hết cả 256 người
- $c(k)$ = **số phiếu** người đó nhận được
- Rất nhiều người sẽ được **0 phiếu**, nhưng tên họ **vẫn nằm trong danh sách** và vẫn phải đọc qua

**Ví dụ nhỏ để nhìn cho hết.** Giả sử byte chỉ có 8 giá trị (0→7) thay vì 256, và cửa sổ chỉ có 8 byte:

$$[\ 7,\ 7,\ 3,\ 7,\ 0,\ 3,\ 7,\ 7\ ]$$

Duyệt lần lượt qua **từng giá trị có thể có**:

| Hỏi $k$ = | Câu hỏi | $c(k)$ |
|---|---|---|
| 0 | có mấy byte mang giá trị 0? | **1** |
| 1 | có mấy byte mang giá trị 1? | 0 |
| 2 | có mấy byte mang giá trị 2? | 0 |
| 3 | có mấy byte mang giá trị 3? | **2** |
| 4 | có mấy byte mang giá trị 4? | 0 |
| 5 | có mấy byte mang giá trị 5? | 0 |
| 6 | có mấy byte mang giá trị 6? | 0 |
| 7 | có mấy byte mang giá trị 7? | **5** |
| | **Tổng** | **8** ✓ |

Để ý ba điều:

1. **Ta hỏi đủ 8 câu**, dù cửa sổ chỉ chứa 3 giá trị khác nhau (0, 3, 7). Năm câu kia trả lời 0 — nhưng vẫn phải hỏi, vì lúc bắt đầu ta chưa biết cửa sổ chứa gì.
2. **$k$ là câu hỏi, không phải câu trả lời.** $k = 3$ không có nghĩa "có một byte bằng 3"; nó có nghĩa "giờ tới lượt hỏi về giá trị 3".
3. **Tổng luôn bằng số byte** (8), vì mỗi byte trả lời đúng một câu hỏi.

Thay 8 bằng 256 là ra đúng công thức thật: hỏi đủ 256 câu, tổng luôn bằng 256.

> **Câu chốt:** giá trị là thứ byte **có**; $k$ là thứ ta **hỏi tới**.

⚠️ **Hai ô ví dụ trên là hai chuyện độc lập, không phải một đẳng thức.** Số 200 và số 77 chỉ là hai con số mình bịa ra để minh họa hai vai trò khác nhau — chúng không liên quan gì đến nhau.

**Vậy $i$ và $k$ nối với nhau ở đâu?** Ở chỗ này: nếu byte ở vị trí $i$ mang giá trị $v$, thì byte đó **được đếm vào ô $k = v$**. Tức là:

$$B_5 = 200 \quad\Longrightarrow\quad \text{byte thứ 5 góp thêm 1 vào } c(200)$$

Một byte có **một vị trí $i$** và **một giá trị**, và giá trị đó quyết định nó được đếm vào ô $k$ nào. Nhưng $i$ và $k$ **không bao giờ bằng nhau về mặt ý nghĩa** — một cái là "chỗ nào", một cái là "số mấy".

**Cách hình dung dễ nhất: bỏ bi vào hộp.**

- Cửa sổ có **256 viên bi** = 256 byte. Chỉ số $i$ đánh số các *viên bi*.
- Có **256 cái hộp**, dán nhãn từ `0` đến `255`. Chỉ số $k$ đánh số các *cái hộp*.
- Mỗi viên bi mang đúng một giá trị → nó rơi vào đúng một hộp.
- $c(k)$ = số bi trong hộp $k$. $p(k) = c(k)/256$ = tỉ lệ bi trong hộp $k$.

```
 256 viên bi (byte)                   256 cái hộp (giá trị)
 ┌───┬───┬───┬─── ⋯ ───┐              ┌────┐┌────┐┌────┐    ┌──────┐
 │ B₁│ B₂│ B₃│         │  ──rơi vào─► │ k=0││ k=1││ k=2│ ⋯  │k=255 │
 └───┴───┴───┴─── ⋯ ───┘              └────┘└────┘└────┘    └──────┘
    i đánh số bi                          k đánh số hộp
```

**Điểm mấu chốt:** ⚠️ Số hộp **luôn là 256** dù cửa sổ chứa gì đi nữa — kể cả khi 255 hộp trong đó rỗng. Đó là lý do tổng trong công thức luôn chạy từ $k=0$ tới $k=255$, không bao giờ khác.

**Kiểm chứng bằng ba cửa sổ ví dụ:**

| Cửa sổ | Bi rơi vào đâu | Hộp có bi | $c(k)$ | $p(k)$ |
|---|---|---|---|---|
| **A** — 256 byte `0x00` | **cả 256 viên dồn vào 1 hộp** | chỉ hộp `0` | $c(0)=256$ | $p(0)=1$, còn lại $=0$ |
| **B** — 128 `0x41` + 128 `0x42` | **256 viên chia vào 2 hộp** | hộp `65`, `66` | $c(65)=c(66)=128$ | $p=0{,}5$ và $0{,}5$ |
| **C** — mỗi giá trị 1 lần | 256 viên rải đều 256 hộp | tất cả 256 hộp | $c(k)=1$ | $p(k)=1/256$ |

👉 **Lưu ý cửa sổ A:** ở đó chỉ có **duy nhất một giá trị** xuất hiện, và nó xuất hiện tới 256 lần — hoàn toàn không phải "mỗi giá trị một lần". Vậy mà $\sum p(k) = 1$ vẫn đúng, vì $256/256 = 1$.

Nói cách khác: **điều luôn đúng là "mỗi *viên bi* được đếm đúng một lần", chứ không phải "mỗi *hộp* có đúng một viên".** Đây chính là lý do $\sum p(k) = 1$ đúng với mọi cửa sổ, bất kể phân bố lệch méo tới đâu.

### 📌 Vì sao phải nhân thêm $\log_2 p(k)$?

Câu hỏi hợp lý, vì thoạt nhìn chỉ cần $p(k)$ là đủ để mô tả phân bố. Nhưng $\sum p(k)$ **luôn luôn bằng 1** với mọi cửa sổ — nó không phân biệt được gì cả. Ta cần một đại lượng biết **phân bố có đều hay không**, và $\log_2$ chính là thứ tạo ra điều đó.

<details>
<summary><b>Vì sao <span>$\sum p(k)$</span> luôn bằng 1?</b> (bấm để mở)</summary>

Nhớ lại định nghĩa: $p(k) = \dfrac{\text{số lần giá trị } k \text{ xuất hiện}}{256}$.

Bây giờ cộng tất cả 256 giá trị $k$ lại:

$$\sum_{k=0}^{255} p(k) = \frac{c_0 + c_1 + c_2 + \dots + c_{255}}{256}$$

trong đó $c_k$ là số lần giá trị $k$ xuất hiện trong cửa sổ.

**Tử số $c_0 + c_1 + \dots + c_{255}$ chính là tổng số byte trong cửa sổ = 256.** Lý do: mỗi byte trong cửa sổ mang đúng một giá trị, nên khi ta đếm qua tất cả 256 giá trị có thể có thì **mỗi byte được đếm đúng một lần, không sót và không trùng**.

$$\Rightarrow \sum_{k=0}^{255} p(k) = \frac{256}{256} = 1$$

**Kiểm chứng bằng 3 cửa sổ ví dụ:**

| Cửa sổ | Histogram | Tổng $c_k$ | $\sum p(k)$ |
|---|---|---|---|
| A — toàn `00` | $c_0 = 256$, còn lại đều 0 | $256$ | $256/256 = 1$ ✅ |
| B — 128 `41` + 128 `42` | $c_{65}=128,\ c_{66}=128$ | $128+128 = 256$ | $256/256 = 1$ ✅ |
| C — mỗi giá trị 1 lần | $c_k = 1$ với mọi $k$ | $1 \times 256 = 256$ | $256/256 = 1$ ✅ |

Ba cửa sổ hoàn toàn khác nhau về bản chất — padding, text đơn điệu, dữ liệu ngẫu nhiên — nhưng $\sum p(k)$ đều ra **đúng 1**.

👉 **Đó chính là vấn đề.** Tổng xác suất chỉ nói lên rằng "ta đã đếm hết mọi khả năng", chứ **không nói gì về việc các khả năng đó phân bố ra sao**. Muốn phân biệt ba cửa sổ trên thì phải nhân thêm một hệ số **phụ thuộc vào chính $p(k)$** — và $-\log_2 p(k)$ đóng đúng vai trò đó: nó gán trọng số nhỏ cho giá trị phổ biến, trọng số lớn cho giá trị hiếm.

*(Đây là tính chất chung của mọi phân bố xác suất, không riêng gì bài toán này: tổng xác suất của toàn bộ các khả năng luôn bằng 1 — giống như tung xúc xắc, $\frac16 \times 6 = 1$.)*

</details>

**Ý 1 — $-\log_2 p$ là "lượng thông tin" của một sự kiện.**

Trong lý thuyết thông tin, đại lượng $-\log_2 p(k)$ được gọi là **lượng tin** (self-information) — nó đo *"quan sát thấy byte $k$ thì bất ngờ đến mức nào"*:

| $p(k)$ | $-\log_2 p(k)$ | Diễn giải |
|---|---|---|
| 1 (chắc chắn xảy ra) | **0 bit** | Không bất ngờ gì cả, không mang thông tin |
| 1/2 | 1 bit | Hơi bất ngờ |
| 1/16 | 4 bit | Khá bất ngờ |
| 1/256 (hiếm) | **8 bit** | Rất bất ngờ, mang nhiều thông tin |

Quy luật: **càng hiếm thì càng nhiều thông tin.** Đây là trực giác đúng — câu "hôm nay mặt trời mọc" gần như không mang thông tin gì; câu "hôm nay có nhật thực" thì mang rất nhiều.

**Ý 2 — Vì sao dùng logarit chứ không phải $1/p$ hay $1-p$?**

Vì logarit là hàm **duy nhất** biến phép **nhân** thành phép **cộng**:
$$\log_2(p_1 \times p_2) = \log_2 p_1 + \log_2 p_2$$

Ta muốn thông tin có tính **cộng dồn**: đọc 2 byte độc lập thì phải nhận được gấp đôi thông tin so với đọc 1 byte. Nhưng xác suất của 2 byte độc lập lại **nhân** với nhau ($p_1 \times p_2$). Chỉ có logarit mới chuyển được phép nhân của xác suất thành phép cộng của thông tin. Nếu dùng $1/p$ hay $1-p$ thì tính chất này mất, và đơn vị "bit" cũng không còn ý nghĩa.

**Ý 3 — Vì sao cơ số 2?**

Vì ta muốn đơn vị là **bit**. Cơ số 2 trả lời câu hỏi: *"cần bao nhiêu bit để mã hóa sự kiện này?"* Với 256 khả năng đồng đều, $\log_2 256 = 8$ → cần đúng 8 bit, tức 1 byte. Rất khớp với bài toán. (Nếu dùng $\ln$ thì đơn vị là *nat*, dùng $\log_{10}$ thì là *hartley* — chỉ khác nhau một hằng số nhân, không đổi bản chất.)

**Ý 4 — Toàn bộ công thức là một phép trung bình có trọng số.**

$$H_e = \sum_{k=0}^{255} \underbrace{p(k)}_{\text{trọng số}} \times \underbrace{\big(-\log_2 p(k)\big)}_{\text{lượng tin}}$$

Đọc là: *"trung bình mỗi byte trong cửa sổ này mang bao nhiêu bit thông tin"*. Nhân với $p(k)$ để **giá trị nào xuất hiện nhiều thì đóng góp nhiều**, giá trị hiếm thì đóng góp ít — đúng nghĩa trung bình.

**Ý 5 — Xem nó hoạt động trên 3 cửa sổ 256 byte cụ thể**

| Cửa sổ | Nội dung | $p(k)$ | Tính $H_e$ | Kết quả |
|---|---|---|---|---|
| **A** | 256 byte đều là `00` (padding) | $p(0)=1$, còn lại 0 | $1 \times (-\log_2 1) = 1 \times 0$ | **0 bit** |
| **B** | 128 byte `41`, 128 byte `42` | $p=\tfrac12$ cho 2 giá trị | $2 \times \tfrac12 \times 1$ | **1 bit** |
| **C** | 256 giá trị 0–255, mỗi cái đúng 1 lần | $p=\tfrac{1}{256}$ cho cả 256 | $256 \times \tfrac{1}{256} \times 8$ | **8 bit** |

👉 Nếu **bỏ $\log_2$ đi** và chỉ tính $\sum p(k)$ thì cả ba cửa sổ A, B, C **đều cho ra đúng 1** — không phân biệt được padding với dữ liệu mã hóa. Chính $\log_2$ là thứ kéo giãn chúng ra thành 0, 1 và 8.

💡 **Trả lời hội đồng trong 25 giây:**
> "Dạ $-\log_2 p(k)$ là lượng thông tin của một giá trị byte: càng hiếm thì càng nhiều bit. Nhân với $p(k)$ rồi cộng lại chính là **trung bình có trọng số** — trung bình mỗi byte trong cửa sổ mang bao nhiêu bit. Dùng logarit vì nó biến phép nhân xác suất thành phép cộng thông tin, và cơ số 2 để đơn vị là bit. Nếu bỏ logarit đi thì tổng luôn bằng 1 và không phân biệt được vùng padding với vùng đã mã hóa."

**Cách hoạt động — từng bước**

1. Lấy một cửa sổ **256 byte liên tiếp, không chồng lấn**
2. Đếm histogram: mỗi giá trị 0–255 xuất hiện bao nhiêu lần
3. Chia cho 256 → được xác suất $p(k)$
4. Áp công thức → được một số $H_e$
5. Gán giá trị đó cho **pixel giữa của cửa sổ**, rồi chuẩn hóa tuyến tính về [0, 255]

**Khoảng giá trị và cách đọc**

| $H_e$ | Ý nghĩa | Loại dữ liệu điển hình |
|---|---|---|
| **0 bit** | Tất cả 256 byte giống hệt nhau | Vùng padding toàn số 0 |
| **~2–4 bit** | Rất có quy luật | Text tiếng Anh, chuỗi ASCII |
| **~5–6 bit** | Có quy luật vừa phải | Code máy thông thường |
| **> 7 bit** | Gần như ngẫu nhiên | **Đã nén hoặc đã mã hóa** |
| **8 bit** (cực đại) | Cả 256 giá trị xuất hiện đúng 1 lần mỗi giá trị | Ngẫu nhiên hoàn hảo |

**Tại sao cực đại đúng bằng 8:** khi phân bố đều hoàn toàn, $p(k) = 1/256$ với mọi $k$, thay vào:
$$H_e = -\sum_{k=0}^{255} \frac{1}{256}\log_2\frac{1}{256} = -256 \times \frac{1}{256} \times (-8) = 8 \text{ bit}$$
Hợp lý về trực giác: cần đúng 8 bit để mã hóa một byte nếu không có quy luật nào để nén.

**Vì sao kênh này quan trọng cho phát hiện mã độc**

Packing và mã hóa là hai kỹ thuật né tránh phổ biến nhất. Cả hai đều làm chuỗi byte **trở nên ngẫu nhiên hơn**. Kênh entropy biến điều đó thành **tín hiệu thị giác trực tiếp** — vùng sáng chói trong ảnh chính là vùng bị pack.

Số liệu thực nghiệm của nhóm (Bảng 4.19) chứng minh giá trị này:

| Tập mẫu | Entropy trung bình | % vượt 7 bit |
|---|---|---|
| Benign, tập huấn luyện | 5,42 | **1%** |
| Malware, tập huấn luyện | 6,16 | **25%** |
| URLhaus (tập ngoài) | 6,69 | **67%** |
| URLhaus, mẫu mô hình BẮT ĐƯỢC | 6,90 | **77%** |
| URLhaus, mẫu mô hình BỎ SÓT | 5,56 | **8%** |

💡 **Nhóm chủ động thừa nhận:** entropy > 7 bit xuất hiện ở 25% malware nhưng chỉ 1% benign — tương quan rất mạnh. Mô hình **có thể đã học đây như một shortcut**, kéo theo rủi ro báo động giả trên phần mềm hợp pháp có pack (installer, phần mềm thương mại được bảo vệ). Vì tập ngoài không có file lành tính nên rủi ro này chưa đo được. Nhóm nêu rõ hai thí nghiệm cần làm tiếp: chạy tập ngoài với cấu hình gray1 (không có kênh entropy), và đo tỉ lệ báo động giả trên một tập benign đã cố tình pack.

**Nói 30 giây:**
> "Công thức 3.3 là entropy Shannon tính trên cửa sổ 256 byte. Nó đo mức độ ngẫu nhiên: 0 bit là toàn byte giống nhau, 8 bit là ngẫu nhiên hoàn toàn. Vùng nào vượt 7 bit thì gần như chắc chắn đã bị nén hoặc mã hóa. Trong dữ liệu của nhóm, 25% malware vượt ngưỡng đó nhưng chỉ 1% benign — nên đây là tín hiệu phân biệt rất mạnh, đồng thời cũng là rủi ro shortcut mà nhóm đã ghi nhận trong phần hạn chế."

---

<a id="b4"></a>

## B.4 — Công thức (3.4): Kênh 3 — Mật độ ASCII in được

$$\text{Ratio}_{\text{ASCII}} = \frac{1}{L_w}\sum_{j \in \text{window}} \mathbb{I}(\text{0x20} \le B_j \le \text{0x7E})$$

**Nghĩa từng ký hiệu**

| Ký hiệu | Nghĩa |
|---|---|
| $\mathbb{I}(\cdot)$ | **Hàm chỉ thị**: trả về 1 nếu điều kiện đúng, 0 nếu sai |
| $B_j$ | Byte thứ $j$ trong cửa sổ |
| $L_w$ | Kích thước cửa sổ = 256 byte (**đồng bộ với kênh entropy**) |
| 0x20 | Ký tự space (thập phân 32) — ký tự in được đầu tiên |
| 0x7E | Ký tự `~` (thập phân 126) — ký tự in được cuối cùng |

**Cách hoạt động**

Công thức này thực chất chỉ là **đếm và chia**:
1. Trong cửa sổ 256 byte, đếm xem có bao nhiêu byte rơi vào khoảng 32–126 (tức là ký tự đọc được: chữ cái, chữ số, dấu câu, space)
2. Chia cho 256 → được tỉ lệ trong đoạn [0, 1]
3. Nhân 255 → đưa về thang pixel [0, 255]

**Ví dụ:** cửa sổ có 200 byte in được → Ratio = 200/256 = 0,781 → pixel = 199 (khá sáng).

**Cách đọc kết quả**

| Ratio | Ý nghĩa |
|---|---|
| Gần 1 (sáng) | Vùng chứa chuỗi ký tự: đường dẫn, URL, thông báo lỗi, tên hàm, cấu hình, resource text |
| Trung bình | Code máy có xen kẽ chuỗi |
| Gần 0 (tối) | Code máy thuần, dữ liệu nhị phân, hoặc vùng đã mã hóa |

**Vì sao cần kênh này BÊN CẠNH entropy — điểm mấu chốt**

Đây là câu hỏi hội đồng rất dễ hỏi: *"Entropy đã đủ rồi, thêm ASCII làm gì?"*

Trả lời: hai kênh này **không thay thế được nhau** vì chúng tách được các trường hợp mà kênh kia gộp chung:

| Loại vùng | Entropy | ASCII ratio | Chỉ có entropy thì sao? |
|---|---|---|---|
| Text tiếng Anh | Thấp (~4) | **Cao** | Bị lẫn với code có quy luật |
| Code máy | Trung bình (~5–6) | **Thấp** | Bị lẫn với text |
| Payload mã hóa | Cao (>7) | Thấp | Phân biệt được |
| Resource nén | Cao (>7) | Thấp | **Vẫn không tách được khỏi payload mã hóa** |

Nói cách khác: **entropy trả lời "vùng này ngẫu nhiên tới mức nào", ASCII trả lời "vùng này có phải chữ đọc được không"** — hai câu hỏi khác nhau, và kết hợp lại thì phân giải được nhiều trường hợp hơn từng cái riêng lẻ.

Về mặt điều tra: chuỗi ký tự trong file thường tiết lộ dấu chân compiler, URL C2 server, khóa registry, và cấu hình plaintext. Đây là thông tin mà analyst thực sự đọc khi phân tích thủ công.

**Nói 30 giây:**
> "Công thức 3.4 chỉ đơn giản là đếm xem trong cửa sổ 256 byte có bao nhiêu byte nằm trong khoảng ký tự in được từ 0x20 đến 0x7E, rồi chia cho 256. Vùng sáng là vùng chứa chuỗi — đường dẫn, URL, thông báo. Kênh này không thừa so với entropy vì entropy trả lời câu hỏi 'vùng này ngẫu nhiên bao nhiêu', còn ASCII trả lời 'vùng này có phải chữ đọc được không' — hai câu hỏi khác nhau."

---

<a id="b5"></a>

## B.5 — Các chỉ số đánh giá: Precision, Recall, F1, ROC-AUC

### Nền tảng — ma trận nhầm lẫn

|  | Dự đoán MALWARE | Dự đoán BENIGN |
|---|---|---|
| **Thực tế MALWARE** | TP (đúng, bắt được) | **FN (bỏ sót mã độc)** |
| **Thực tế BENIGN** | **FP (báo động giả)** | TN (đúng) |

### Precision (Độ chính xác dương)
$$\text{Precision} = \frac{TP}{TP + FP}$$
"Trong tất cả những file mà tôi **báo là mã độc**, bao nhiêu phần trăm đúng là mã độc?"
→ Precision thấp = **làm phiền analyst bằng báo động giả**.

### Recall (Độ bao phủ)
$$\text{Recall} = \frac{TP}{TP + FN}$$
"Trong tất cả mã độc **thực sự có**, tôi bắt được bao nhiêu phần trăm?"
→ Recall thấp = **để lọt mã độc vào hệ thống**.

### F1-score
$$F1 = 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$$

Đây là **trung bình điều hòa** (harmonic mean), không phải trung bình cộng. Khác biệt rất quan trọng:

| Precision | Recall | Trung bình **cộng** | **F1** (điều hòa) |
|---|---|---|---|
| 0,50 | 0,50 | 0,50 | **0,50** |
| 1,00 | 0,00 | 0,50 | **0,00** |
| 0,98 | 0,98 | 0,98 | **0,98** |

Trung bình điều hòa **trừng phạt sự mất cân đối**. Một mô hình gắn nhãn "malware" cho mọi file sẽ có Recall = 1,0 nhưng Precision thấp → F1 vẫn tệ. Đây là lý do F1 là chỉ số chính của bài toán này.

### ROC-AUC
Mô hình không trả về nhãn mà trả về **một điểm số xác suất**. Ta phải chọn một **ngưỡng** để chuyển điểm số đó thành phán quyết. Đường ROC vẽ True Positive Rate theo False Positive Rate **khi ngưỡng quét từ 0 tới 1**. AUC là diện tích dưới đường đó.

- AUC = 0,5 → đoán mò
- AUC = 1,0 → hoàn hảo
- AUC = 0,995 (kết quả của nhóm) → khả năng **xếp hạng** gần như hoàn hảo

**Điểm mấu chốt để trả lời câu hỏi hóc:**
> **ROC-AUC đo khả năng XẾP HẠNG, độc lập với ngưỡng. F1 đo hiệu năng TẠI MỘT ngưỡng cụ thể.**

Đó chính là lý do VGG16 có ROC-AUC cao nhất (0,9954) nhưng F1 thấp nhất (0,9742): nó **xếp hạng tốt nhưng đặt biên quyết định ở 0,5 không tối ưu bằng** DenseNet121.

### Phân tích ngưỡng — Bảng 4.4 (DenseNet121, seed 42, 2.163 mẫu test)

| Ngưỡng | Recall | FPR | Bỏ sót mã độc | Báo động giả | F1 |
|---|---|---|---|---|---|
| 0,04 | 98,96% | 4,96% | 13 | 45 | 0,9772 |
| **0,19** | 98,89% | 2,76% | 14 | 25 | **0,9845 (tối ưu)** |
| **0,50 (mặc định)** | 98,49% | 2,32% | 19 | 21 | 0,9841 |
| 0,75 | 97,77% | 1,98% | 28 | 18 | 0,9816 |

**Hai kết luận:**
1. Ngưỡng tối ưu là 0,19 chứ không phải 0,5, nhưng chênh lệch chỉ 0,9845 so với 0,9841 — **quá nhỏ**, nên nhóm giữ mặc định 0,5 cho mọi kết quả chính để đảm bảo tính có thể tái lập.
2. Đường cong **gần như phẳng từ 1% tới 90%** → điểm số của mô hình **phân cực mạnh về 0 và 1**, rất hiếm khi đưa ra dự đoán thực sự lưỡng lự. Đây là tính chất tốt về mặt vận hành: đội bảo mật có thể dịch ngưỡng theo ưu tiên của họ mà gần như không mất gì.

---

<a id="b6"></a>

## B.6 — Macro-F1 vs Weighted-F1 vs Micro-F1

Đây là chỗ dễ bị hỏi nhất ở bài toán 16 lớp và bài toán 6 nhãn.

$$\text{Macro-F1} = \frac{1}{C}\sum_{c=1}^{C} F1_c \qquad\qquad \text{Weighted-F1} = \sum_{c=1}^{C} \frac{n_c}{N} F1_c$$

trong đó $C$ = số lớp, $n_c$ = số mẫu của lớp $c$, $N$ = tổng số mẫu.

**Khác biệt:** macro cho **mọi lớp trọng số bằng nhau**; weighted cho **lớp lớn trọng số lớn**.

**Bằng chứng cụ thể từ Bảng 4.11** (DenseNet121, seed 2026): macro-F1 = 0,8954 nhưng weighted-F1 = 0,9357 — chênh 4 điểm trên **cùng một mô hình, cùng một lần chạy**.

| Họ | F1 | Số mẫu test | Trọng số trong macro | Trọng số trong weighted |
|---|---|---|---|---|
| Zeroaccess | 0,9953 | 105 | 1/16 = 6,25% | 9,0% |
| Mediyes | 0,9933 | 150 | 1/16 = 6,25% | 12,9% |
| Winwebsec | 0,9901 | 150 | 1/16 = 6,25% | 12,9% |
| LimeRat | 1,0000 | 24 | 1/16 = 6,25% | 2,1% |
| **Emotet** | **0,6494** | 38 | **1/16 = 6,25%** | **3,3%** |
| **RedLineStealer** | **0,7347** | 24 | **1/16 = 6,25%** | **2,1%** |

**Cách diễn giải:** dưới weighted-F1, hai họ yếu nhất chỉ đóng góp tổng cộng 5,4% → thất bại của chúng bị **các lớp lớn và dễ hấp thụ gần hết**. Dưới macro-F1, chúng mang đúng 1/16 trọng số như mọi lớp khác.

> **Nếu chỉ báo cáo weighted-F1, nhóm đã có thể trưng ra con số 0,93 trong khi mô hình chỉ nhận đúng khoảng hai phần ba số mẫu Emotet.** Đó là lý do nhóm chọn macro-F1 làm chỉ số chính.

💡 Đây là lập luận thể hiện sự trung thực trong đánh giá — nên chủ động nói ra nếu có cơ hội.

**Micro-F1** (dùng ở bài toán đa nhãn): gộp toàn bộ TP, FP, FN của mọi nhãn lại rồi mới tính F1 một lần. Nó bị chi phối bởi các nhãn xuất hiện nhiều.

---

<a id="b7"></a>

## B.7 — Subset accuracy (bài toán đa nhãn)

$$\text{Subset Accuracy} = \frac{1}{N}\sum_{i=1}^{N}\mathbb{I}\left(\hat{y}_i = y_i \text{ trên toàn bộ } 6 \text{ nhãn}\right)$$

Một mẫu chỉ được tính là đúng khi **cả 6 nhãn đều dự đoán đúng đồng thời**.

**Vì sao 0,679 thấp hơn nhiều so với macro-F1 0,838 mà vẫn bình thường:**

Giả sử mỗi nhãn độc lập và đúng với xác suất $p = 0,94$. Xác suất cả 6 cùng đúng là $0,94^6 \approx 0,69$ — khớp gần đúng với con số quan sát được. Subset accuracy **cộng dồn 6 cơ hội sai độc lập**, nên nó luôn thấp hơn F1 trung bình theo nhãn. Macro-AUC 0,951 xác nhận khả năng xếp hạng theo từng nhãn vẫn rất tốt.

---

<a id="b8"></a>

## B.8 — mAP (mean Average Precision)

$$\text{AP} = \sum_n (R_n - R_{n-1}) P_n \qquad \text{mAP} = \frac{1}{C}\sum_{c=1}^{C}\text{AP}_c$$

AP là diện tích dưới đường cong Precision–Recall của một nhãn; mAP là trung bình trên tất cả nhãn.

**Vì sao dùng mAP bên cạnh F1:** F1 phụ thuộc vào ngưỡng 0,5 đã chọn; mAP **không phụ thuộc ngưỡng** và **nhạy hơn với lớp hiếm** so với ROC-AUC (vì Precision phản ứng mạnh với FP khi lớp dương ít). Kết quả mAP = 0,904 của nhóm cho thấy chất lượng xếp hạng tốt trên toàn dải ngưỡng.

---

<a id="b9"></a>

## B.9 — Softmax vs Sigmoid: vì sao ba nhiệm vụ dùng hàm đầu ra khác nhau

### Softmax (detection 2 lớp, family 16 lớp)
$$\sigma(z)_i = \frac{e^{z_i}}{\sum_{j=1}^{C} e^{z_j}}$$

**Tính chất then chốt:** $\sum_i \sigma(z)_i = 1$ — các xác suất **buộc phải cộng lại bằng 1**. Softmax mô hình hóa quan hệ **loại trừ lẫn nhau**: một file thuộc đúng một họ.

### Sigmoid (behavior 6 nhãn)
$$\sigma(z) = \frac{1}{1 + e^{-z}}$$

Áp dụng **độc lập cho từng nhãn**, không ràng buộc tổng. Một mẫu có thể vừa là backdoor (0,985), vừa banking (0,977), vừa stealer (0,847) — vì một mã độc thật sự **có thể mang nhiều hành vi cùng lúc**. Nếu dùng softmax ở đây thì sẽ sai về mặt bản chất bài toán: việc tăng điểm cho backdoor sẽ **ép giảm** điểm của stealer, dù thực tế chúng không loại trừ nhau.

💡 Slide 43 có dòng cảnh báo "Multi-Label Sigmoid" chính là để nói điều này.

---

<a id="b10"></a>

## B.10 — Kiểm định t-test bắt cặp (Paired t-test)

$$t = \frac{\bar{d}}{s_d / \sqrt{n}}$$

trong đó $\bar{d}$ = chênh lệch trung bình giữa hai cấu hình **trên cùng các seed**, $s_d$ = độ lệch chuẩn của chênh lệch, $n$ = số seed (ở đây $n = 3$).

**Vì sao "bắt cặp" (paired):** hai cấu hình được so sánh trên **cùng một seed, cùng một split dữ liệu**, nên phần biến thiên do ngẫu nhiên bị triệt tiêu. So sánh này nhạy hơn nhiều so với t-test độc lập.

**Cách đọc p-value:** p là xác suất quan sát được chênh lệch lớn như vậy (hoặc lớn hơn) **nếu thực tế hai cấu hình không khác gì nhau**. Quy ước p < 0,05 là "có ý nghĩa thống kê".

**Kết quả của nhóm:**
- Trên trục độ phân giải: **13/15 cặp p > 0,05** → phần lớn cấu hình không phân biệt được giữa 224² và 448²
- Hai ngoại lệ: +entropy (p = 0,015) và full (p = 0,016), cả hai đều nghiêng về 448²
- Trên chiều rộng gốc: 448 vs 512 có p = 0,0387 (**có ý nghĩa**, 512 tệ hơn); 224 vs 448 có p = 0,280 (không có ý nghĩa)

⚠️ **Hạn chế nhóm chủ động thừa nhận:** với chỉ 3 seed mỗi ô, power thống kê rất thấp. Vì vậy nhóm **không chạy kiểm định trên trục kênh** và chỉ tuyên bố Finding 1 (về kênh) là **"xu hướng được dữ liệu ủng hộ"** chứ không phải "kết luận đã được kiểm định". Đây là sự phân biệt quan trọng cần giữ đúng khi trả lời.

---

<a id="b11"></a>

## B.11 — Open-set recognition: Mahalanobis vs Softmax (MSP)

### Vấn đề
Mô hình họ dùng softmax trên 16 lớp. Softmax **buộc tổng xác suất bằng 1**, nên khi gặp một họ mã độc **hoàn toàn mới**, nó **không có cách nào nói "không thuộc lớp nào cả"** — nó sẽ tự tin gán vào lớp gần nhất.

### Bốn phương pháp đã thử

**1. MSP (Maximum Softmax Probability)** — baseline: dùng $1 - \max_i \sigma(z)_i$ làm điểm "lạ".

**2–3. kNN (cosine và L2)** — đo khoảng cách tới các embedding huấn luyện gần nhất.

**4. Mahalanobis** — phương pháp thắng cuộc:
$$d_M(x, c) = \sqrt{(f(x) - \mu_c)^\top \Sigma^{-1} (f(x) - \mu_c)}$$

| Ký hiệu | Nghĩa |
|---|---|
| $f(x)$ | Vector embedding của mẫu, lấy từ lớp áp chót của mô hình **đã huấn luyện sẵn** |
| $\mu_c$ | Vector trung bình của embedding lớp $c$ trên tập huấn luyện |
| $\Sigma^{-1}$ | Nghịch đảo ma trận hiệp phương sai gộp |

**Trực giác:** khoảng cách Euclid coi mọi hướng trong không gian đặc trưng là như nhau. Mahalanobis **chuẩn hóa theo độ phân tán thực tế của dữ liệu** — nếu một chiều vốn dĩ đã biến thiên mạnh thì lệch nhiều theo chiều đó không đáng ngạc nhiên; còn lệch theo chiều vốn dĩ rất chặt thì đó mới là dấu hiệu bất thường. Điểm "lạ" = khoảng cách tới **tâm lớp gần nhất**.

⚡ **Điểm rất quan trọng: KHÔNG cần huấn luyện lại gì cả.** Phương pháp này chỉ dùng embedding của mô hình đã có, tính $\mu_c$ và $\Sigma$ một lần từ tập huấn luyện.

### Kết quả (Bảng 4.14 — 1.166 mẫu đã biết / 293 mẫu họ lạ)

| Phương pháp | AUROC | **FPR@95TPR** |
|---|---|---|
| msp (softmax baseline) | 0,8586 | **0,6870** |
| knn_cos | 0,8573 | 0,3165 |
| knn_l2 | 0,8871 | 0,2281 |
| **maha (Mahalanobis)** | **0,8941** | **0,2033** |

**FPR@95TPR nghĩa là:** đặt ngưỡng sao cho bắt được 95% mẫu họ lạ, thì bao nhiêu % mẫu họ đã biết bị gắn nhầm là "lạ".

**Đây là kết quả đáng chú ý nhất:**
> Xét theo AUROC, Mahalanobis chỉ hơn baseline **3,5 điểm** — trông có vẻ không đáng kể. Nhưng tại **điểm vận hành thực tế**, baseline gắn nhầm **68,7%** mẫu đã biết thành "lạ" — hoàn toàn vô dụng — trong khi Mahalanobis chỉ gắn nhầm **20,3%**. Đó là **giảm 3,4 lần báo động giả ở cùng tỉ lệ phát hiện**.
>
> Kết luận rút ra: **AUROC một mình là chỉ số không đủ để đánh giá phương pháp open-set.** Điều này tái hiện đúng hiện tượng over-confidence mà Bendale & Boult (2016) đã chỉ ra, trên chính dữ liệu của nhóm.

### Tỉ lệ phát hiện theo từng họ lạ (Bảng 4.15)

| Họ chưa từng thấy | Phát hiện | Tỉ lệ |
|---|---|---|
| RemcosRAT | 36/36 | **100,0%** |
| Formbook | 110/113 | 97,3% |
| AgentTesla | 59/62 | 95,2% |
| SnakeKeylogger | 73/82 | 89,0% |

Mẫu hình rất dễ diễn giải: **SnakeKeylogger khó nhất vì nó là stealer, mà tập đã biết đã có RedLineStealer nên ảnh của chúng chồng lấn.** Ngược lại RemcosRAT bị bắt trọn vẹn dù tập đã biết có tới 8 nhánh RAT — chứng tỏ Remcos thực sự khác biệt về cấu trúc chứ không chỉ là "một công cụ remote access khác".

⚠️ **Nhóm định vị đúng mức:** AUROC ~0,89 nghĩa là phân tách tốt nhưng **chưa sạch**; ở tỉ lệ phát hiện 95% thì khoảng **1 trong 5** mẫu họ đã biết bị gắn cờ nhầm. Vì vậy cơ chế này phù hợp làm **tín hiệu tư vấn** ("mẫu này trông lạ, nên cho người xem lại") chứ **không phải cổng từ chối tự động**.

---

<a id="b12"></a>

## B.12 — GMACs và các chỉ số chi phí

**GMACs** = Giga Multiply–Accumulate operations = số tỉ phép nhân-cộng cho **một lần forward pass trên một ảnh**. (Lưu ý: 1 MAC ≈ 2 FLOPs.)

Đây là thước đo chi phí **độc lập với phần cứng**, khác với "thời gian mỗi epoch" vốn phụ thuộc GPU, driver, batch size.

| Model | GMACs | Params | Peak GPU | Time/epoch |
|---|---|---|---|---|
| VGG16 | 15,47 | 134,3 M | 3.563 MB | 91,3 s |
| ResNet50 | 4,13 | 23,5 M | 1.722 MB | 43,3 s |
| **DenseNet121** | **2,90** | **6,96 M** | 2.169 MB | 47,3 s |

**Nghịch lý bộ nhớ cần giải thích rõ:** DenseNet121 có **ít tham số nhất** nhưng **tốn bộ nhớ nhiều hơn** ResNet50. Lý do: dense connectivity hoạt động bằng cách **nối chồng (concatenate)** feature map, nên số **activation** phải giữ trong bộ nhớ để backward tăng theo độ sâu, dù **trọng số** thì không tăng. Tham số nằm trong trọng số; bộ nhớ lúc train chủ yếu nằm ở activation. Đây chính là lý do nhóm chọn **ResNet50** làm backbone cho lưới ablation ở 448² — nơi bộ nhớ là ràng buộc cứng (GPU RTX 4060 chỉ 8 GB).

---

<a id="b13"></a>

## B.13 — Grad-CAM (dùng ở slide 44)

$$\alpha_k^c = \frac{1}{Z}\sum_i\sum_j \frac{\partial y^c}{\partial A_{ij}^k} \qquad\qquad L^c_{\text{Grad-CAM}} = \text{ReLU}\left(\sum_k \alpha_k^c A^k\right)$$

| Ký hiệu | Nghĩa |
|---|---|
| $y^c$ | Điểm số (logit) của lớp $c$ trước softmax |
| $A^k$ | Feature map thứ $k$ của lớp convolution cuối |
| $\alpha_k^c$ | Trọng số quan trọng của feature map $k$ với lớp $c$, = gradient trung bình toàn cục |
| ReLU | Chỉ giữ phần **ủng hộ** lớp $c$, bỏ phần chống lại |

**Cách hoạt động:** lấy gradient của điểm số lớp dự đoán theo từng feature map cuối → trung bình hóa thành một trọng số cho mỗi map → cộng có trọng số các map lại → ReLU → phóng to về kích thước ảnh gốc → được heatmap.

**Vì sao có ý nghĩa trong bài toán này:** vì ảnh được sinh **có thứ tự tuyến tính theo offset byte**, nên một vùng nóng trên heatmap **ánh xạ ngược trực tiếp về một khoảng offset cụ thể trong file thật**. Analyst có thể mở file ở đúng offset đó và xem thứ mà mô hình đã phản ứng. Đây là điều mà XAI trên ảnh tự nhiên không có được.

---

*Tài liệu đi kèm `SCRIPT_BAO_VE.md` — trích từ Thesis_Report.pdf, chương 3 và chương 4.*
