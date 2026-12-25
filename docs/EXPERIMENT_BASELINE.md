# So sánh với phương pháp khác & Kiểm chứng ngoài (2026-08-18)

> Trả lời câu hỏi của giảng viên: *"Có benchmark để so sánh không? Phương pháp ảnh xám tốt
> hơn hay xấu hơn cách khác, hơn/kém ở chỗ nào?"*
>
> Script: `baseline_clamav.py` · `baseline_ember_features.py` · `baseline_lightgbm.py`
> `baseline_lightgbm_ablation.py` · `collect_urlhaus.py` · `eval_external.py`
> Kết quả: `results/baseline/` · `results/external/`

---

## 0. Vì sao không dùng benchmark công khai

"EMBER" là tên gọi chung cho **ba thứ khác nhau**: (1) bộ dữ liệu 1,1 triệu mẫu, (2) bộ trích
đặc trưng PE, (3) model baseline LightGBM. Thầy hỏi "benchmark" là hỏi (1) — nhưng **EMBER
không phát hành file PE thô** (chỉ vector đặc trưng + hash, vì lý do pháp lý). Pipeline của
đồ án cần **byte thô** để dựng ảnh → **không chạy được** trên EMBER.

Nên hướng đi phải đảo lại: thay vì mang dữ liệu sang benchmark, ta **mang phương pháp của
benchmark sang dữ liệu của mình**, và cho mọi phương pháp chạy trên **cùng một tập test**
(`split_clean_test.csv`, 2.163 mẫu = 1.256 malware + 907 benign).

---

## 0b. Hai tập đánh giá: "NỘI BỘ" và "NGOÀI" khác nhau thế nào

Báo cáo dùng hai tập kiểm tra khác nhau. **Đây là chỗ dễ nhầm nhất**, nên định nghĩa rõ:

| | **Tập NỘI BỘ** | **Tập NGOÀI** |
|---|---|---|
| Tên file | `split_clean_test.csv` | `external_urlhaus.csv` |
| Số mẫu | 2.163 (1.256 malware + 907 benign) | 84 (toàn malware) |
| Lấy từ đâu | **Cùng 3 kho đã dùng để train**: figshare, MalwareBazaar, Ultimate-RAT-Collection | **Kho khác: URLhaus** — chưa từng dùng ở bất kỳ khâu nào |
| Thu thập khi nào | Cùng đợt với dữ liệu train (2026-06) | Sau khi train xong (17–18/08/2026) |
| Model đã thấy chưa | **Chưa** — tách ra từ đầu, không dùng để học | **Chưa**, và cũng chưa từng tồn tại trong dự án |
| Đo được gì | Accuracy, Precision, Recall, F1, ROC-AUC | **Chỉ Recall** (không có benign để tính Precision) |

**Điểm mấu chốt — cả hai đều là mẫu model chưa từng thấy, khác nhau ở chỗ khác:**

- **Nội bộ**: mẫu mới, nhưng **cùng "họ hàng"** với dữ liệu train — cùng kho, cùng thời điểm
  thu thập, cùng kiểu mã độc, cùng tỉ lệ đóng gói.
- **Ngoài**: mẫu mới **và khác họ hàng** — kho khác, thu sau, mã độc đang phát tán thật ngoài
  đời, tỉ lệ đóng gói cao hơn hẳn (67% so với 25%).

**Vì sao cần cả hai:**

| Tập | Trả lời câu hỏi |
|---|---|
| Nội bộ | Model có **học được quy luật** không, hay chỉ thuộc lòng dữ liệu train? |
| Ngoài | Quy luật đó có **còn đúng ngoài đời thật** không? |

Điểm ở tập ngoài **luôn thấp hơn** tập nội bộ — điều này bình thường và đúng với mọi phương
pháp. Cái đáng quan tâm không phải "sụt hay không" mà là **sụt bao nhiêu**: sụt ít nghĩa là
quy luật học được bền, sụt nhiều nghĩa là model phụ thuộc vào đặc điểm riêng của dữ liệu train.

> ⚠️ **Không so trực tiếp con số giữa hai bảng.** Bảng §1 (nội bộ) báo **F1**, bảng §4 (ngoài)
> báo **Recall** — hai chỉ số khác nhau. Muốn so thì phải so **Recall với Recall**, đúng như
> bảng ở §4 đã làm.

---

## 1. Bảng so sánh chính — TẬP NỘI BỘ (2.163 mẫu)

| Phương pháp | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|
| ClamAV (chữ ký) | **1,0000** | 0,7150 | 0,8338 | — |
| **EMBER-style + LightGBM** | 0,9921 | **0,9936** | **0,9928** | **0,9996** |
| **Ảnh 3 kênh — DenseNet121 s42 (model đã bàn giao)** | 0,9833 | 0,9849 | 0,9841 | 0,9947 |

> **Vì sao dùng đúng checkpoint s42, không dùng trung bình 3 seed:** toàn bộ phần kiểm chứng
> ngoài (§4) chạy trên **chính checkpoint đã bàn giao cho thành viên làm dashboard**
> (`detect_densenet121_224_clean_s42_1785176224`). Để so nội bộ với ngoài là so cùng một
> model, hàng nội bộ ở đây phải là số của **đúng checkpoint đó**, chứ không phải trung bình
> nhiều seed.
>
> Để tham chiếu, trung bình 3 seed trên cùng tập test (khớp Bảng 4.2 của báo cáo và slide 27):
> DenseNet121 F1 0,9815 ± 0,0018 · ResNet50 0,9779 ± 0,0012 · VGG16 0,9742 ± 0,0013 ·
> ConvNeXt-Tiny 0,9800 ± 0,0002.

> **Nguồn số:** `results/metrics/detect_clean_per_run.csv` (theo từng run) và
> `detect_clean_by_model.csv` (trung bình) — cả hai là chỉ số trên **tập test**
> `split_clean_test.csv` (2.163 mẫu). **Đừng lấy nhầm từ `best_metrics.json`** trong thư mục
> mỗi run: file đó là chỉ số trên tập **validation** (2.166 mẫu, dùng để early-stopping và
> chọn checkpoint) nên thấp hơn khoảng 0,3 điểm F1.

*(ClamAV không cho điểm xác suất → không có ROC-AUC)*

### Đọc bảng

1. **LightGBM thắng về độ chính xác** — F1 0,9928 so với 0,9841 của model ảnh đã bàn giao.
   Chênh **0,87 điểm**, **vượt dao động seed** (±0,0018) → khác biệt thật.
   Kết quả này khớp văn liệu: đặc trưng PE thủ công + gradient boosting rất mạnh cho bài
   toán này (EMBER gốc đạt ROC-AUC 0,99911).

2. **ClamAV bỏ lọt 28,5% mã độc** (FN = 358/1.256) — đây là con số mạnh nhất của báo cáo.
   Nó chứng minh trực tiếp giới hạn của phương pháp chữ ký: chỉ bắt được cái đã biết. Cả hai
   phương pháp học máy đều vượt xa.

3. **ClamAV precision = 1,000 tuyệt đối (FP = 0).** Cần ghi rõ đây là **đặc điểm tập dữ liệu**
   (benign gồm file hệ thống Windows và phần mềm phổ biến — không AV nào báo nhầm), không
   phải ưu thế thật. Với tập benign như vậy, **mọi phương pháp đều có specificity rất cao**;
   khác biệt giữa các phương pháp thể hiện chủ yếu ở **Recall**.

4. **Giả thuyết "ảnh thắng vì không cần parse PE" KHÔNG có bằng chứng.** Chỉ **3/2.163 mẫu**
   (0,14%) không parse được PE. Lập luận này **không nên dùng** trong báo cáo.

---

## 2. Ablation: LightGBM mạnh nhờ đâu?

Bộ đặc trưng 1.273 chiều chia 9 nhóm. Đóng góp theo % gain: `datadirs` 44,87% + `header`
18,93% = **63,8% từ metadata header**, trong khi `imports` chỉ 0,72%. Đặt nghi vấn: model có
đang học "file này do compiler nào tạo" thay vì "file này có độc không"?

| Biến thể | #chiều | F1 | ΔF1 | ROC-AUC |
|---|---:|---:|---:|---:|
| full | 1.273 | 0,9928 | — | 0,9996 |
| no_header | 1.211 | 0,9917 | −0,0012 | 0,9995 |
| no_datadirs | 1.243 | 0,9917 | −0,0012 | 0,9996 |
| no_meta (bỏ cả hai) | 1.181 | 0,9877 | −0,0051 | 0,9993 |
| content_only (chỉ byte) | 532 | 0,9849 | −0,0079 | 0,9988 |
| **meta_only (chỉ 92 chiều)** | **92** | **0,9924** | **−0,0004** | 0,9994 |

**Kết quả bác bỏ giả thuyết ban đầu**: bỏ header + datadirs, F1 chỉ tụt 0,005 → baseline
**không** phụ thuộc chúng.

Nhưng con số đáng chú ý là `meta_only`: **92 chiều (7% số đặc trưng) đạt F1 0,9924**, gần
bằng bộ đầy đủ. Kết hợp với `content_only` = 0,9849, ta thấy **cả hai nhóm đều gần như tự
đủ** — tín hiệu phân biệt benign/malware **lặp lại ở nhiều nơi độc lập** trong dữ liệu.

---

## 3. Dataset có bị "shortcut theo nguồn" không? — KHÔNG

Một phản biện thường gặp: *"model chỉ học được file đến từ kho nào, chứ không học tính độc
hại."* Kiểm tra trực tiếp trên dữ liệu cho thấy **phản biện này không đứng vững**:

- **77,6% mẫu nằm trong nguồn HỖN HỢP** (một kho chứa cả benign lẫn malware): RAT có 2.447 benign + 7.968 malware;
  figshare có 968 benign + 8.970 malware. Nhãn **không** suy được từ nguồn.
- **"Oracle nguồn"** — giả sử biết chính xác kho xuất xứ và đoán theo nhãn đa số của kho đó —
  chỉ đạt **86,99%** trên toàn bộ / **92,28%** trên tập test. Thấp hơn nhiều so với LightGBM
  99,17% và CNN ~98%. Khoảng cách ~7 điểm đó **không thể giải thích bằng xuất xứ**; model
  buộc phải học đặc trưng thật để phân biệt malware với benign *trong cùng một kho*.

*(Ghi chú: đây là phân tích tính chất dữ liệu, không train lại model. Thí nghiệm chéo nguồn —
giữ một kho ra khỏi train — đã chạy nhưng KHÔNG đưa vào báo cáo, vì nó tạo ra model bị cắt
dữ liệu, không còn là model triển khai thật. Kết quả lưu ở `results/baseline/cross_source.json`
nếu cần tham khảo.)*

---

## 4. Kiểm chứng NGOÀI: URLhaus (kho khác, thu sau khi train xong)

**Nguồn:** URLhaus (abuse.ch) — **84 mẫu PE** gom qua 2 ngày (17–18/08/2026), **0 mẫu trùng**
với 26.243 hash đã có.

> **Trung thực về nguồn:** URLhaus **cùng tổ chức** với MalwareBazaar → không phải nguồn độc
> lập hoàn toàn. Nhưng **cơ chế thu thập khác hẳn**: MalwareBazaar là mẫu do nhà nghiên cứu
> submit, URLhaus là payload thu tự động từ URL đang phát tán. Mô tả đúng: *"nguồn khác cơ
> chế thu thập, không trùng mẫu huấn luyện"*.
> *(Đã thử MalShare trước nhưng kho gần như ngừng hoạt động: ~13 mẫu/24h, chỉ 2 PE.)*

**Model:** DenseNet121 **nguyên vẹn** — đúng checkpoint đã bàn giao cho dashboard, huấn luyện
trên toàn bộ dữ liệu, KHÔNG cắt bớt nguồn nào. Ngưỡng 0,5. Đây là phép thử phản ánh đúng
tình huống triển khai thật: model thật gặp mã độc thật đang phát tán ngoài đời.

**Recall tổng: 0,8452** (71/84) — thấp hơn chính model đó trên test nội bộ **14,0 điểm**.

### Phân bố độ tự tin — chi tiết quan trọng nhất

| Khoảng P(malware) | Số mẫu |
|---|---:|
| 0,0 – 0,1 | **13** (toàn bộ mẫu bỏ lọt) |
| 0,1 – 0,5 | **0** |
| 0,5 – 0,9 | 2 |
| 0,9 – 1,0 | 69 |

**Nhị cực tuyệt đối.** Model không hề lưỡng lự — 13 mẫu bỏ lọt đều ở P < 0,1, tức **tự tin
sai**. Hệ quả thực tiễn: **hạ ngưỡng KHÔNG cứu được** (không có mẫu nào ở vùng 0,1–0,5 để
"vớt"). Đây đúng là hiện tượng *softmax quá tự tin với đầu vào lạ* mà nhánh open-set đã ghi nhận.

> Tính chất này **giữ nguyên khi tăng từ 70 lên 84 mẫu**: 14 mẫu bổ sung đều rơi vào vùng
> P > 0,9 và vùng 0,1–0,5 vẫn trống trơn. Đây là kết luận vững, không phải hiện tượng ngẫu nhiên.

### Chạy CẢ BA phương pháp trên đúng 84 mẫu này

Đây là phép so sánh có giá trị nhất của toàn bộ nghiên cứu: **cùng mẫu, cùng thời điểm, cùng
điều kiện** — và kết quả **đảo ngược thứ hạng của bảng test nội bộ**.

| Họ | ClamAV | EMBER+LightGBM | **Ảnh 3 kênh** | Ghi chú |
|---|---:|---:|---:|---|
| (không rõ) | 2/41 | 36/41 | **37/41** | |
| **CoinMiner** | 16/23 | **23/23** | **23/23** | Loại hoàn toàn mới, vắng mặt trong train |
| **ConnectWise** | 0/15 | 0/15 | **6/15** | RMM hợp pháp bị vũ khí hóa |
| Tofsee / Vidar / SnappyClient | 0/3 | 3/3 | 3/3 | |
| Formbook / OverlordRAT | 0/2 | 2/2 | 2/2 | |
| **Recall tổng** | **0,214** (18/84) | 0,762 (64/84) | **0,845** (71/84) | |
| *Trên test nội bộ* | *0,715* | *0,994* | *0,985* | *để đối chiếu* |
| **Mức sụt** | **−50,1 điểm** | **−23,2 điểm** | **−14,0 điểm** | |
| **Loại trừ ConnectWise** | 0,261 (18/69) | 0,928 (64/69) | 0,942 (65/69) | |

### Vì sao cả hai phương pháp học máy đều tụt? — Mẫu ngoài BỊ ĐÓNG GÓI nhiều hơn hẳn

Đo entropy trung bình (kênh 2 của ảnh, quy về bit):

| Tập | Entropy TB | Tỉ lệ mẫu > 7 bit *(dấu hiệu đóng gói/mã hoá)* |
|---|---:|---:|
| Benign (train) | 5,42 | **1%** |
| Malware (train) | 6,16 | 25% |
| **URLhaus (ngoài)** | **6,69** | **67%** |

> Entropy > 7 bit nghĩa là chuỗi byte gần như ngẫu nhiên — đặc trưng của file bị **nén/mã hoá
> bằng packer**. Mẫu URLhaus bị đóng gói **gấp ~2,5 lần** so với malware trong tập train.

**Đây là lời giải thích cho cả hai mức sụt, và nó khác nhau ở mỗi phương pháp:**

**LightGBM sụt 28 điểm vì packer XOÁ đúng thứ nó dựa vào.** Ablation ở §2 đã cho thấy chỉ
92 chiều metadata cấu trúc PE (header + data directory) cũng đạt F1 0,9924 — tức model chủ
yếu đọc **phần khai báo của file**: bảng import gọi hàm gì, có mấy section, tên section, kích
thước khai báo. Packer nén toàn bộ chương trình thật thành một khối dữ liệu và dựng lại một
vỏ PE tối giản: bảng import chỉ còn 2–3 hàm, section đổi tên, tỉ lệ kích thước lệch hẳn. Các
đặc trưng đó **không sai — chúng biến mất**. Cây quyết định gặp vùng giá trị chưa từng thấy
lúc train thì không suy diễn được, chỉ rơi vào lá gần nhất.

**Phương pháp ảnh sụt ít hơn (16 điểm) vì nó đọc byte thô** — khối dữ liệu bị nén vẫn là byte,
vẫn tạo ra texture, và kênh entropy mã hoá trực tiếp "vùng này bị đóng gói". Thông tin không
biến mất, chỉ đổi dạng.

**⚠️ Nhưng ưu thế đó có cái giá — xem mục (b).**

**Ba điều rút ra:**

**(1) ClamAV sụp đổ trên mã độc đang phát tán: 0,715 → 0,214.** Nguyên nhân là **độ trễ chữ
ký**: test nội bộ gồm mẫu đã lưu hành lâu nên chữ ký đã kịp cập nhật; URLhaus là payload thu
tự động từ URL *đang sống*, phần lớn còn quá mới. Đây là lập luận **mạnh nhất** cho sự cần
thiết của học máy — mạnh hơn nhiều so với con số 28,5% bỏ lọt ở test nội bộ.

**(2) Cả hai phương pháp học máy đều tụt mạnh — số liệu test nội bộ ước lượng LẠC QUAN QUÁ
MỨC cho mọi phương pháp.** Phải nêu rõ điều này trong báo cáo: F1 ~0,98–0,99 không phải là
hiệu năng kỳ vọng ngoài đời.

**(3) Chênh lệch giữa ảnh và LightGBM nằm TRỌN ở nhóm ConnectWise.** Bỏ nhóm này ra:
**65/69 vs 64/69 — hòa**. Vậy nên **không được** viết "phương pháp ảnh khái quát hóa tốt hơn
LightGBM" như một kết luận chung. Phát biểu đúng: *"chênh lệch đến từ đúng một nhóm mẫu, và
trong nhóm đó model chỉ tách được theo mức đóng gói"* (xem (b) — đây **không** phải điểm cộng).
Kết luận này **giữ nguyên** khi tăng từ 70 lên 84 mẫu (trước là 51/55 vs 50/55).

**Hai kết luận trái chiều, cả hai đều quan trọng:**

**(a) Model bắt được loại mã độc mới — nhưng ĐÂY KHÔNG PHẢI ưu thế riêng, và bằng chứng
yếu hơn con số 23/23 gợi ý.** CoinMiner là **cryptominer, chưa từng có trong tập train**
(train chỉ có ransomware/banking/stealer/RAT), và model bắt 23/23. Hai điều phải nói kèm:

1. **LightGBM cũng bắt 23/23.** Vậy "khái quát sang loại mã độc mới" là điểm mạnh chung của
   cả hai phương pháp học máy, **không phải lợi thế của phương pháp ảnh**. (ClamAV 16/23.)
2. Gom cụm gần-trùng-lặp (§4.3) cho thấy **23 mẫu này chỉ là 3 chương trình phân biệt**
   (cụm 16 mẫu + cụm 6 mẫu + 1 mẫu đơn lẻ).

Phát biểu đúng: *"cả hai phương pháp học máy bắt được 3/3 chương trình cryptominer gặp phải"* —
tín hiệu tích cực nhưng **chưa đủ để kết luận về khả năng khái quát hóa**. Muốn kết luận thì
cần vài chục cryptominer **khác nhau thật sự**.

**(b) Thất bại tập trung ở ConnectWise — nhưng KHÔNG phải vì "nhãn sai".**
ConnectWise ScreenConnect là **phần mềm quản trị từ xa (RMM) thương mại hợp pháp**, do
ConnectWise LLC phát hành, có chữ ký số hợp lệ. Cần phân biệt rõ hai khả năng:

- ❌ *"Kẻ tấn công cài bản chính hãng rồi lạm dụng, file không đổi"* — **không đúng** với các
  mẫu này.
- ✅ **Kẻ tấn công CÓ sửa file.** Kỹ thuật gọi là **Authenticode stuffing**: chèn cấu hình
  (địa chỉ máy chủ relay của kẻ tấn công) vào **bảng chứng thư** của chữ ký — vùng dữ liệu mà
  khi sửa **chữ ký số vẫn còn hợp lệ**. File vẫn "ký bởi ConnectWise" nhưng đã bị vũ khí hóa.

→ **Nhãn "malware" là hợp lý, không nên loại nhóm này vì lý do nhãn sai.** Nhưng điểm khác
biệt chỉ là **vài trăm byte cấu hình** trong file 312 KB–5,6 MB. Ở ảnh 224×224, lượng byte đó
**nhỏ hơn một dòng pixel** — tức tín hiệu phân biệt nằm **dưới độ phân giải của phương pháp**.
Đây mới là cách mô tả chính xác: không phải "nhãn sai", mà là **"tín hiệu quá nhỏ để nhìn thấy"**.

*(Ghi chú: các biến thể mới nhất đã bỏ cấu hình nhúng, khiến việc phát hiện tĩnh còn khó hơn.)*

Số liệu mới xác nhận đây là giới hạn chung: **ClamAV 0/15 và LightGBM 0/15 — bỏ lọt sạch.**
Phương pháp ảnh bắt 6/15 là phương pháp duy nhất bắt được mẫu nào trong nhóm này.

> ⚠️ **KHÔNG được coi 6/15 là điểm cộng — đã kiểm tra và có bằng chứng ngược lại.**
> Ghép cặp trên cùng 15 mẫu, LightGBM đúng 0 nên khác biệt *có* ý nghĩa thống kê
> (McNemar chính xác, p = 2·(1/2)⁶ = 0,031). Nhưng khi soi entropy từng mẫu thì lộ ra
> **model chỉ đang tách theo mức đóng gói**:
>
> | Entropy | Số mẫu | Số **chương trình** | Model dự đoán |
> |---|---:|---:|---|
> | 5,00 – 5,32 | 9 | **1** | **benign** (bỏ lọt cả 9) |
> | 7,06 – 7,12 | 6 | **3** | **malware** (bắt cả 6) |
>
> **Phân tách hoàn hảo tại mốc 7 bit, không sót một mẫu nào.** Model không "hiểu" ConnectWise
> bị vũ khí hóa — nó chỉ gắn cờ các bản **bị đóng gói lại** và bỏ qua bản chưa đóng gói.
> Quy luật này đúng trên toàn tập 84 mẫu: mẫu bắt được có **77%** entropy > 7 bit, mẫu bỏ lọt
> chỉ **8%** (tỉ lệ y hệt khi còn 70 mẫu — quy luật ổn định, không phải trùng hợp).
> *(Lưu ý: quy về chương trình phân biệt thì đây là 1 cụm bỏ lọt vs 3 cụm bắt được — vẫn nhất
> quán với giả thuyết entropy, nhưng bằng chứng mỏng hơn con số 9 vs 6 gợi ý.)*

### 4.3 Biến thể gần-trùng-lặp: model ỔN ĐỊNH trước thay đổi nhỏ

Gom cụm gần-trùng-lặp (cosine giữa hai ảnh > 0,999 **và** chênh lệch kích thước < 5%):

| Cụm | Họ¹ | Kích thước | Model bắt |
|---:|---|---:|---|
| 16 mẫu | CoinMiner | ~1,58 MB | 16/16 |
| **8 mẫu** | **ConnectWise** | ~312 KB | **0/8** |
| 6 mẫu | CoinMiner | ~5,22 MB | 6/6 |
| 3 + 3 + 2 mẫu | ConnectWise | ~5,64–5,68 MB | 8/8 |
| 2 + 2 mẫu | (không rõ) | ~2,9–3,0 MB | 4/4 |
| 42 mẫu đơn lẻ | — | — | — |

¹ *Nhãn họ lấy theo mẫu đầu cụm; một vài cụm có lẫn mẫu mang nhãn khác nhưng cùng kích thước.*

**→ 84 mẫu = 50 chương trình phân biệt.** Các mẫu trong cùng cụm chênh nhau rất ít — 9 mẫu
ConnectWise chỉ khác **8–56 byte** (cấu hình relay nhúng khác nhau), đủ để SHA-256 khác hoàn
toàn nên dedup theo hash không gộp chúng lại.

**Kết quả đáng chú ý: model quyết định NHẤT QUÁN trong mọi cụm** — 12/12, 5/5, 8/8, 0/8, 2/2…
không có cụm nào bị chia đôi. Đây là **bằng chứng cho tính ổn định**: thay đổi vài chục byte
(đổi địa chỉ C2, đổi cấu hình) **không** làm model đảo kết luận. Với mã độc thực tế — nơi kẻ
tấn công liên tục sinh biến thể nhỏ để né chữ ký — đây đúng là tính chất mong muốn, và là điểm
mà ClamAV thua rõ (chữ ký hash-based gãy ngay khi đổi 1 byte).

> **Lưu ý khi trích dẫn con số:** vì lỗi cũng nhất quán theo cụm (cả cụm 8 mẫu ConnectWise cùng
> bị bỏ lọt), **khoảng tin cậy** nên tính trên 50 chương trình chứ không phải 84 mẫu — 84 quan
> sát không độc lập với nhau. Riêng câu "CoinMiner 23/23 chứng minh khả năng khái quát hóa"
> thì không dùng được, vì 23 mẫu đó chỉ là 3 chương trình (đã sửa ở mục (a)).

| Cách tính | Recall |
|---|---|
| Theo **mẫu** | 71/84 = **0,845** |
| Theo **chương trình phân biệt** | 44/50 = **0,880** |

**Ghi chú thu thập:** cả 15 mẫu ConnectWise được thu trong **một buổi chiều 17/08/2026**, nhiều
cặp cách nhau 2 giây — cùng một chiến dịch phát tán. Đợt bổ sung ngày 18/08 thêm 14 mẫu, nâng
số chương trình phân biệt từ 41 lên 50. Tốc độ thực tế của URLhaus là **~14 mẫu PE mới/ngày**
(cửa sổ `payloads/recent` khá tĩnh), nên muốn đạt 200–300 mẫu phân biệt cần gom liên tục
nhiều tuần hoặc bổ sung nguồn khác.

---

## 5. Kết luận — tốt hơn / xấu hơn ở chỗ nào

| Tiêu chí | Ảnh 3 kênh + CNN | EMBER + LightGBM | ClamAV |
|---|---|---|---|
| **NỘI BỘ** — F1 (2.163 mẫu, cùng kho với train) | 0,984 | **0,993** | 0,834 |
| **NỘI BỘ** — Recall | 0,985 | **0,994** | 0,715 |
| **NGOÀI** — Recall (84 mẫu, kho URLhaus) | **0,845** | 0,762 | 0,214 |
| Mức sụt Recall: nội bộ → ngoài | **−14,0 điểm** | −23,2 điểm | −50,1 điểm |
| Nguồn ngoài, trừ ConnectWise | 0,942 | 0,928 | 0,261 |
| Khái quát sang loại mới (CoinMiner)¹ | **23/23** | **23/23** | 16/23 |
| RMM abuse (ConnectWise)¹ | 6/15 | 0/15 | 0/15 |
| Cần thiết kế đặc trưng | **không** | có (chuyên gia) | có (chữ ký thủ công) |
| Cần parse PE | **không** | có | — |

> ¹ **Đếm theo mẫu, không phải theo chương trình phân biệt.** 23 mẫu CoinMiner chỉ là **3**
> chương trình, 15 mẫu ConnectWise chỉ là **4** (§4.3). Hai hàng này minh hoạ xu hướng, **không
> dùng làm bằng chứng định lượng**.
>
> **Đọc bảng cho đúng:** hai hàng đầu **mâu thuẫn nhau** và đó chính là phát hiện đáng giá
> nhất. Trên test nội bộ LightGBM thắng; trên nguồn ngoài thứ hạng đảo lại. Nhưng toàn bộ
> chênh lệch ngoài đời nằm ở nhóm ConnectWise, và **trong nhóm đó model chỉ tách theo entropy**
> (bắt đúng 6 bản bị đóng gói, bỏ lọt cả 9 bản gốc). Bỏ nhóm đó ra: **65/69 vs 64/69, hòa**.
> Phát biểu an toàn: *"hai phương pháp học máy tương đương trên nguồn ngoài, và cả hai đều
> tụt sâu so với test nội bộ"* — **không** phải "phương pháp ảnh khái quát hóa tốt hơn".

**Câu kết luận đề xuất cho báo cáo:**

> *"Trên cùng tập test nội bộ, phương pháp đặc trưng tĩnh + LightGBM đạt F1 cao hơn phương
> pháp ảnh 0,87 điểm (0,993 vs 0,984) — khác biệt vượt độ lệch giữa các seed. Đổi lại, phương
> pháp ảnh không cần thiết kế đặc trưng thủ công và không cần parse cấu trúc PE. Cả hai vượt
> xa ClamAV (F1 0,834).*
>
> *Kiểm chứng trên nguồn ngoài (URLhaus, 84 mẫu PE đang phát tán thu qua 2 ngày, không trùng
> dữ liệu huấn luyện) cho kết quả khác hẳn: ClamAV chỉ đạt recall 0,214 — sụt 50,1 điểm so với
> test nội bộ, phản ánh độ trễ chữ ký trước mã độc mới; LightGBM 0,762 và phương pháp ảnh
> 0,845, tức **cả hai phương pháp học máy đều sụt sâu**, cho thấy chỉ số trên tập test nội bộ
> ước lượng lạc quan quá mức so với điều kiện triển khai thật. Nguyên nhân chính là dịch chuyển
> phân bố về mức đóng gói: 67% mẫu ngoài có entropy > 7 bit so với 25% ở malware trong tập huấn
> luyện — packer xoá phần lớn metadata cấu trúc PE mà LightGBM dựa vào, trong khi phương pháp
> ảnh đọc byte thô nên chịu ảnh hưởng nhẹ hơn. Chênh lệch còn lại giữa hai phương pháp tập
> trung hoàn toàn ở nhóm ConnectWise ScreenConnect (phần mềm quản trị từ xa hợp pháp bị vũ khí
> hóa qua Authenticode stuffing); loại nhóm này ra thì hai phương pháp tương đương
> (65/69 vs 64/69). Điểm chung tích cực: cả hai bắt 23/23 mẫu CoinMiner — loại mã độc hoàn
> toàn vắng mặt trong tập huấn luyện.*
>
> *Phân tích sâu cũng cho thấy một **hạn chế cần nêu thẳng**: trên tập ngoài, quyết định của
> mô hình ảnh tương quan rất chặt với entropy (mẫu bắt được 77% có entropy > 7 bit, mẫu bỏ lọt
> chỉ 8%), gợi ý mô hình có thể đang dựa nhiều vào dấu hiệu đóng gói — một đặc trưng chỉ xuất
> hiện ở 1% mẫu benign trong tập huấn luyện. Điều này hàm ý rủi ro báo nhầm với phần mềm hợp
> pháp được đóng gói, và cần được kiểm chứng bằng tập benign đã đóng gói ở nghiên cứu tiếp theo.*
>
> *Cần lưu ý quy mô: 84 mẫu tương ứng chỉ **50 chương trình phân biệt** sau khi gom biến thể
> gần trùng lặp, nên các kết luận trên mang tính chỉ báo, chưa phải kết luận thống kê chắc chắn."*

---

## 6. Hạn chế phải nêu

- **n hiệu dụng là 50 chương trình, không phải 84 mẫu** (§4.3) — dùng con số này khi tính
  khoảng tin cậy, vì các mẫu trong cùng cụm không độc lập. **Đây là hạn chế nặng nhất**: kết
  luận "thứ hạng đảo ngược" dựa trên 50 chương trình, khác biệt dồn vào 4 chương trình
  ConnectWise. Mở rộng bằng cách gom URLhaus liên tục (~14 mẫu/ngày) hoặc bổ sung nguồn khác
  (VirusSign, VX-Underground — xem `ingest_external_folder.py`).
- **Kiểm chứng ngoài mới chạy 1 seed** (DenseNet121 s42), trong khi bảng test nội bộ báo
  mean±std qua 3 seed → hai cột chưa đồng nhất. Chạy nốt s123/s2026 (mỗi lần chỉ 84 ảnh).
- **Tập ngoài chỉ có malware** → chỉ đo được Recall, không có Precision/ROC-AUC. Hệ quả nặng:
  **không đo được đánh đổi false-positive** của việc model dựa vào entropy (xem dưới).
- **⚠️ Nghi vấn model dựa nhiều vào entropy — hạn chế đáng lo nhất, cần kiểm chứng thêm.**
  Trên tập ngoài, entropy gần như quyết định đầu ra: mẫu bắt được 77% có entropy > 7 bit, mẫu
  bỏ lọt chỉ 8%; riêng nhóm ConnectWise phân tách **hoàn hảo** tại mốc 7 bit. Trong tập train,
  entropy > 7 bit xuất hiện ở 25% malware nhưng chỉ **1% benign** — tức đây là một mối tương
  quan rất mạnh mà model có thể đã học như lối tắt. **Rủi ro thực tiễn:** phần mềm hợp pháp
  bị đóng gói (installer, ứng dụng thương mại có bảo vệ bản quyền) sẽ bị báo nhầm.
  *Đây là tương quan, chưa phải quan hệ nhân quả.* Hai phép kiểm chứng nên làm:
  (1) chạy tập ngoài qua cấu hình **`gray1`** (không có kênh entropy) trong lưới 5×3 — nếu
  recall giữ nguyên thì entropy không phải nguyên nhân chính;
  (2) thu thập **benign bị đóng gói** (UPX-pack vài chục file sạch) và đo tỉ lệ báo nhầm.
- **Cả ba phương pháp cùng bỏ lọt nhóm ConnectWise gần như hoàn toàn** → nhóm này kéo recall
  tổng xuống và không nên coi là thước đo chất lượng model.
- **Kiểm chứng ngoài chỉ chạy trên DenseNet121**, chưa chạy 3 model còn lại — nên chưa có
  mean±std cho recall ngoài như bảng test nội bộ.
- **EMBER-style là bản tái hiện rút gọn** (1.273 chiều bằng `pefile`), không phải EMBER gốc
  (2.381 chiều, dùng LIEF).
- **Chưa đo tốc độ theo cách so sánh được.** ClamAV và LightGBM có số đo nhưng chạy trên máy
  và điều kiện khác nhau; model ảnh chưa đo end-to-end (sinh ảnh + suy luận). Muốn đưa cột
  tốc độ vào báo cáo thì phải đo lại cả ba trên cùng phần cứng, cùng cách tính all-in.
- **URLhaus cùng tổ chức abuse.ch** với MalwareBazaar — khác cơ chế thu thập, không khác tổ chức.
- Tập benign gồm phần mềm hệ thống/phổ biến nên **mọi phương pháp đều có specificity rất cao**.

## Nguồn
- [EMBER: An Open Dataset for Training Static PE Malware ML Models — arXiv:1804.04637](https://arxiv.org/abs/1804.04637)
- [URLhaus API (abuse.ch)](https://urlhaus.abuse.ch/api/)
- [MalShare API](https://malshare.com/doc.php)
- Nội bộ: `docs/LABEL_VERIFICATION.md`, `docs/EXPERIMENT_OPENSET.md`, `docs/MODEL_HANDOFF.md`
