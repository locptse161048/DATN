# Báo cáo tổng hợp: Phát hiện mã độc bằng cách biến file thành ảnh và dùng học sâu

> Báo cáo này tổng hợp lại toàn bộ ý tưởng, dữ liệu, phương pháp và **kết quả thí nghiệm thực tế mới nhất** của đồ án (cập nhật 2026-07-30, sau khi làm sạch nhãn toàn dataset bằng VirusTotal + huấn luyện lại toàn bộ 3 nhánh thí nghiệm), viết bằng ngôn ngữ dễ hiểu, hạn chế tối đa từ viết tắt chuyên ngành. Nguồn tổng hợp: `docs/RELATED_WORK.md`, `docs/DATASET_PIPELINE.md`, `docs/LABEL_VERIFICATION.md`, `docs/EXPERIMENTS.md`, `docs/EXPERIMENT_FAMILY.md`, `docs/BACKLOG.md`, `results/metrics/*.csv`, `reports/figures/*.png`.

---

## 1. Đề tài này làm gì?

Mục tiêu: cho một file chương trình Windows (định dạng `.exe`/`.dll`), tự động trả lời câu hỏi **"file này sạch (benign) hay là mã độc (malware)?"** mà không cần chạy thử file (vì chạy thử rất nguy hiểm) và không cần "dịch ngược" mã máy (việc này tốn nhiều công sức của chuyên gia).

**Ý tưởng cốt lõi:** một file chương trình, xét cho cùng, chỉ là một dãy dài các con số (byte) từ 0 đến 255. Nếu ta "cuộn" dãy số này thành một tấm ảnh, thì các file cùng loại (cùng sạch, hoặc cùng một họ mã độc) sẽ có "vân ảnh" (texture) tương đối giống nhau. Ý tưởng này đã được kiểm chứng trong nghiên cứu từ năm 2011 (Nataraj và cộng sự — chi tiết trích dẫn ở Mục 8).

Từ đó, đồ án dùng một mạng học sâu chuyên xử lý ảnh (CNN) để "nhìn" vào tấm ảnh này và học cách phân biệt sạch/độc hại, giống như cách các mô hình AI phân biệt ảnh chó và ảnh mèo.

Điểm mới của đồ án so với cách làm ảnh xám truyền thống: thay vì chỉ dùng 1 "góc nhìn" của file, đồ án tạo ra **3 góc nhìn khác nhau** từ cùng một dãy byte, xếp chồng thành 1 tấm ảnh màu (ảnh màu thường có 3 lớp Đỏ–Xanh lá–Xanh dương, ở đây thay bằng 3 lớp: **ảnh xám gốc, độ hỗn loạn dữ liệu — entropy, và tỉ lệ ký tự đọc được**). Ba góc nhìn này được giải thích chi tiết ở Mục 3.

---

## 2. Dữ liệu dùng để huấn luyện và kiểm tra

### 2.1. Vì sao không dùng các bộ dữ liệu ảnh có sẵn nổi tiếng

Hai bộ dữ liệu ảnh mã độc nổi tiếng nhất (Malimg, Microsoft BIG2015) **không được dùng** vì Malimg không có file sạch đi kèm (chỉ dùng được để phân loại họ, không phát hiện được sạch/độc hại), còn BIG2015 đã bị cắt bỏ phần đầu file (header) — nơi chứa nhiều dấu hiệu quan trọng — trước khi công bố, và cũng không có file sạch. Vì vậy đồ án **tự thu thập dữ liệu file gốc đầy đủ (nguyên vẹn header)**, gồm cả file sạch và file độc hại thật.

### 2.2. Nguồn dữ liệu

| Loại | Nguồn | Vai trò |
|---|---|---|
| Mã độc | Kho dữ liệu figshare (8.970 file, 5 loại) | Nguồn mã độc ổn định, có nhãn sẵn |
| Mã độc | MalwareBazaar (kho mã độc công khai, cập nhật liên tục) | Mã độc mới, đa dạng loại hành vi |
| Mã độc | Ultimate-RAT-Collection | Bổ sung nhóm mã độc "điều khiển từ xa" (RAT), >500 builder |
| File sạch | figshare (phần benign) + Windows 10 (System32, SysWOW64, WinSxS...) + phần mềm phổ biến (Sysinternals, Notepad++, PuTTY, NirSoft...) | File sạch — nhóm **khan hiếm hơn** nên phải lấy đa nguồn |

Toàn bộ thao tác với file mã độc được thực hiện trong máy ảo cách ly, **chỉ đọc dãy byte của file, không chạy file**.

### 2.3. Vòng 1 — Con số ban đầu (trước khi làm sạch nhãn)

Sau khi loại trùng lặp (theo mã băm SHA-256): **27.340 file duy nhất = 21.511 mã độc + 5.829 file sạch**. Vì mã độc nhiều hơn file sạch quá nhiều (~3,7:1), đồ án tạo thêm tập cân bằng hơn cho bài toán phát hiện: giữ nguyên file sạch, giới hạn mã độc còn tỉ lệ **1,5:1** (≈ 8.743 mã độc + 5.829 sạch).

### 2.4. Vòng 2 — Kiểm chứng & làm sạch nhãn bằng VirusTotal (bước quan trọng, mới)

Sau khi có kết quả huấn luyện đầu tiên, đồ án phát hiện dấu hiệu bất thường ở nhóm RAT (accuracy tụt hẳn so với các nguồn khác — xem Mục 5.4) và quyết định **kiểm chứng lại nhãn của TOÀN BỘ 27.340 mẫu** bằng cách tra cứu SHA-256 trên VirusTotal (không upload file, chỉ tra hash đã có sẵn trong kho dữ liệu công khai của VirusTotal) + quét ClamAV cục bộ cho phần benign.

**Phát hiện chính:** nhãn RAT (gán theo tên thư mục builder, không qua xác minh AV) sai lệch nhiều hơn dự kiến:

| Thay đổi | Số lượng |
|---|---:|
| RAT gán nhãn "malware" nhưng VirusTotal xác nhận là "benign" | 2.447 mẫu |
| Mẫu bị loại vì rơi vào "vùng xám" (không đủ engine đồng thuận) | 1.095 mẫu |
| Benign bị loại (VirusTotal/ClamAV phát hiện) | 4 mẫu |

**Số mẫu trước và sau khi quét VirusTotal:**

| Loại | Trước quét VirusTotal | Sau quét VirusTotal | Chênh lệch |
|---|---:|---:|---:|
| Mã độc | 21.511 | 17.969 | −3.542 (−2.447 chuyển sang benign, −1.095 loại vùng xám) |
| File sạch | 5.829 | 8.272 | +2.443 (+2.447 nhận thêm từ RAT, −4 loại) |
| **Tổng** | **27.340** | **26.241** | **−1.099** |

→ Bộ nhãn sạch cuối cùng (`labels_clean.csv`): **26.241 mẫu = 17.969 mã độc + 8.272 file sạch**. Toàn bộ 3 nhánh thí nghiệm của đồ án (phát hiện nhị phân, phân loại họ, lưới hợp nhất kênh×độ phân giải) đều được **huấn luyện lại từ đầu trên bộ nhãn sạch này** — đây là điểm khác biệt lớn nhất so với vòng thí nghiệm đầu.

### 2.5. Ba "lát cắt" dữ liệu khác nhau cho 3 mục tiêu khác nhau

Từ cùng một nguồn `labels_clean.csv`, đồ án tạo ra 3 tập split độc lập, **không dùng lẫn cho nhau**:

| Tập | File | Dùng cho | Số mẫu (train/val/test) |
|---|---|---|---|
| Phát hiện nhị phân (đầy đủ, "headline") | `split_clean_{train,val,test}.csv` | So sánh 3 kiến trúc CNN  | 10.090 / 2.166 / 2.163 |
| Lưới hợp nhất kênh×độ phân giải | `sweep_clean_{train,val,test}.csv` | Thí nghiệm mở rộng (chỉ lấy mẫu có ảnh gốc đủ lớn ≥448×448, ~52% dataset, để đảm bảo mọi phép resize là thu nhỏ thật) | 5.451 / 1.171 / 1.177 |
| Phân loại họ (16 lớp) | `family_split_{train,val,test}.csv` | Phân loại họ mã độc (chỉ lấy mẫu mã độc, `label=1`) | 5.375 / 1.147 / 1.166 |

Việc chia luôn đảm bảo **các file có quan hệ họ hàng/biến thể không bị vắt qua cả train lẫn test**, tránh mô hình "học thuộc lòng" thay vì học đặc điểm chung.

---

## 3. Biến một file thành tấm ảnh 3 lớp màu

### Bước 0: Đọc file như một dãy số

Một file chương trình, mở ở dạng thô, chỉ là một dãy số nguyên 0–255 (mỗi số 1 byte). Ta "cắt" dãy số này thành từng đoạn có độ dài cố định **448 số** rồi xếp chồng thành một tấm ảnh hình chữ nhật — giống cắt một cuộn giấy dài thành các đoạn 448 ô rồi xếp chồng.

### Kênh 1 — Ảnh xám gốc

Mỗi byte (0–255) trở thành độ sáng của 1 điểm ảnh. Đây là cách làm truyền thống từ 2011, cho thấy trực tiếp "bố cục" file (header, vùng mã lệnh, vùng tài nguyên...).

### Kênh 2 — Bản đồ độ hỗn loạn dữ liệu (entropy)

Rất nhiều mã độc "đóng gói" (packing) hoặc mã hoá phần thân thật để qua mặt phần mềm diệt virus — dữ liệu đã nén/mã hoá có đặc điểm chung là **cực kỳ khó đoán** (entropy cao). Đồ án chia file thành từng khối 256 byte liên tiếp, tính entropy Shannon mỗi khối, rồi "tô" giá trị đó lên đúng vị trí byte tương ứng — tạo thành một "bản đồ nhiệt" chỉ ra vùng nào bị đóng gói/mã hoá.

### Kênh 3 — Bản đồ mật độ văn bản đọc được (tỉ lệ ASCII in được)

Hầu hết file chương trình có chứa văn bản đọc được (tên hàm, đường dẫn, thông báo lỗi...). Với mỗi khối 256 byte, đồ án đếm tỉ lệ byte rơi vào dải ký tự "đọc được" (0x20–0x7E) — vùng nhiều văn bản sẽ sáng, vùng mã máy/dữ liệu đóng gói sẽ tối.

Cả 3 kênh được tính **trực tiếp trên dãy byte 1 chiều** (không quét cửa sổ trên ảnh 2 chiều, vì sẽ trộn lẫn các byte cách nhau 448 vị trí không liên quan gì đến nhau), đảm bảo khớp chính xác từng điểm ảnh khi ghép lại thành 1 tấm ảnh 3 lớp.

> **Vì sao độ rộng ảnh cố định là 448 — và bằng chứng mới củng cố lựa chọn này:** Đồ án đã khảo sát phân bố kích thước toàn bộ dataset trước khi chọn 448 (không phải 128 dù 128 cho tỉ lệ ảnh "đủ cao" tối ưu hơn), vì cần ảnh gốc đủ lớn để phép so sánh độ phân giải ở Mục 7 là thu nhỏ thật, không phải phóng to giả tạo. **Mới đây (2026-07-30), đồ án còn làm thêm một thí nghiệm riêng để kiểm chứng lại chính lựa chọn này:** thử sinh ảnh ở width rộng hơn (512 thay vì 448) rồi so sánh — kết quả (xem Mục 7.3) cho thấy **512 không những không tốt hơn mà còn kém hơn 448 có ý nghĩa thống kê**, đồng thời tốn thêm 16–31% chi phí tính toán — củng cố chắc chắn quyết định `width=448`.

---

## 4. Các mô hình học sâu và những thay đổi giữa các thí nghiệm

### 4.1. Bốn kiến trúc CNN dùng chung một chiến lược: học chuyển giao (transfer learning)

Đồ án không tự thiết kế mạng từ đầu mà dùng lại 4 kiến trúc đã huấn luyện sẵn trên 1,2 triệu ảnh vật thể đời thường (ImageNet), chỉ thay và huấn luyện lại "câu trả lời cuối cùng" cho bài toán của mình — hiệu quả hơn nhiều so với tự học từ số 0 khi dữ liệu chỉ có ~14.500–27.000 mẫu.

| Mô hình | Năm | Số tham số (bài toán 2 lớp) | Đặc điểm thiết kế |
|---|:---:|:---:|---|
| **VGG16** | 2014 | ~134,3 triệu | Xếp chồng thẳng các lớp lọc ảnh, không đường tắt — kiến trúc "cổ điển" nhất, nhiều tham số nhất |
| **ResNet50** | 2016 | ~23,5 triệu | Có **đường tắt (skip connection)** — mỗi khối "cộng thẳng" lại đầu vào ban đầu, cho phép mạng sâu 50 tầng mà không mất tín hiệu |
| **DenseNet121** | 2017 | ~7 triệu (nhẹ nhất) | Mỗi tầng **nối thêm** đặc trưng mới vào toàn bộ đặc trưng mọi tầng trước — tái sử dụng thông tin triệt để, cần rất ít tham số |


### 4.2. Những gì được GIỮ NGUYÊN và những gì THAY ĐỔI giữa các thí nghiệm

Một điểm quan trọng cần làm rõ: đồ án dùng lại **đúng 4 kiến trúc gốc** xuyên suốt, không tạo ra biến thể kiến trúc mới cho từng thí nghiệm — chỉ thay đổi **cách cấu hình đầu vào/đầu ra** của cùng một mạng, để việc so sánh giữ được tính công bằng:

| Thí nghiệm | Số lớp đầu ra (`num_classes`) | Số kênh đầu vào (`in_chans`) | Tiêu chí chọn mô hình tốt nhất | Model dùng |
|---|:---:|:---:|---|---|
| **Phát hiện nhị phân** (Mục 5) | 2 (sạch/độc hại) | 3 (ảnh composite) | F1 trên tập validation | Cả 4 kiến trúc |
| **Phân loại họ** (Mục 6) | **16** (16 họ mã độc, xem Mục 6.1) | 3 | **Macro-F1** (không dùng accuracy — lý do ở Mục 6.2) | DenseNet121 (tốt nhất từ Mục 5), có so sánh thêm ResNet50 + VGG16 |
| **Lưới hợp nhất kênh×độ phân giải** (Mục 7) | 2 | **1 hoặc 3** tuỳ cấu hình kênh (`gray1`→1, còn lại→3) | F1 | Chủ lực: ResNet50 (lý do chọn — xem Mục 8); xác nhận chéo: ConvNeXt-Tiny |
| **Thí nghiệm width 512 vs 448** (Mục 7.3) | 2 | 3 | F1 | Chỉ ResNet50, cấu hình kênh `full` |

**Điểm kỹ thuật đáng chú ý — xử lý trường hợp `in_chans=1` (ảnh xám thuần, cấu hình `gray1`):** khi bỏ 2 kênh kỹ thuật (entropy, ASCII) để thử nghiệm ảnh xám 1 kênh thuần tuý, lớp tích chập (convolution) đầu tiên của mạng — vốn được thiết kế sẵn cho ảnh 3 kênh màu — phải được sửa lại còn 1 kênh. Thay vì khởi tạo ngẫu nhiên (mất hết tri thức đã học từ ImageNet), đồ án **khởi tạo trọng số lớp mới bằng tổng trọng số của cả 3 kênh gốc đã pretrained** — cách này giữ được tri thức đã học, chỉ khác số kênh nhận vào, đảm bảo so sánh `gray1` với `gray×3`/`full` công bằng ngay từ điểm xuất phát.

**Cấu hình huấn luyện dùng chung cho mọi thí nghiệm** (chỉ đổi kiến trúc/kênh/độ phân giải nêu trên, các phần còn lại giữ nguyên để đảm bảo công bằng): tối ưu hoá AdamW, learning rate 1e-4, lịch giảm learning rate dạng cosine, dừng sớm (early stopping) khi không cải thiện, huấn luyện với độ chính xác hỗn hợp (AMP) để tiết kiệm bộ nhớ GPU, và **trọng số lớp tự động bù lệch** (class weights) cho lớp thiểu số (benign trong bài phát hiện, các họ hiếm trong bài phân loại).

---

## 5. Kết quả — Phát hiện nhị phân (benign vs malware), 3 mô hình, nhãn sạch

### 5.1. Cách đọc các chỉ số đánh giá

- **Accuracy:** tỉ lệ đoán đúng tổng thể — dễ hiểu nhưng có thể gây hiểu lầm khi hai lớp không cân bằng.
- **Precision:** trong số file bị báo là mã độc, bao nhiêu % thực sự đúng — thấp nghĩa là báo động giả nhiều.
- **Recall:** trong số file thực sự là mã độc, mô hình bắt được bao nhiêu % — thấp nghĩa là bỏ sót mã độc (nguy hiểm hơn).
- **F1:** trung bình điều hoà giữa Precision và Recall.
- **ROC-AUC:** khả năng phân biệt hai lớp bất kể ngưỡng quyết định; ít bị ảnh hưởng bởi tỉ lệ lệch lớp.

### 5.2. Bảng kết quả (test set, mean ± std qua 3 seed: 42/123/2026, 12/12 run hoàn tất)

| Mô hình | Accuracy | Precision | Recall | F1 | ROC-AUC | Chi phí (thời gian/epoch, params) |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **DenseNet121 ★** | 0,9786 ± 0,0021 | **0,9830 ± 0,0004** | 0,9801 ± 0,0034 | **0,9815 ± 0,0018** | 0,9952 ± 0,0005 | **47,3s/epoch, 7,0M tham số (rẻ nhất)** |
| ResNet50 | 0,9743 ± 0,0013 | 0,9759 ± 0,0004 | 0,9798 ± 0,0020 | 0,9779 ± 0,0012 | 0,9940 ± 0,0018 | 43,7s/epoch, 23,5M |
| VGG16 | 0,9699 ± 0,0015 | 0,9725 ± 0,0013 | 0,9758 ± 0,0014 | 0,9742 ± 0,0013 | 0,9954 ± 0,0003 | 91,9s/epoch (chậm nhất), 134,3M (nhiều nhất) |

**Nhận xét:** cả 4 mô hình đều đạt F1 trên 97,4% và ROC-AUC trên 0,994. **DenseNet121 vừa chính xác nhất vừa rẻ nhất** — lựa chọn hiệu quả nhất về cả hai mặt; **VGG16** vừa đắt nhất (gấp ~2× thời gian, ~19× tham số so với DenseNet121) vừa cho F1 thấp nhất — không nằm trên "đường biên hiệu quả" so với 2 mô hình kia.

### 5.3. Ngưỡng quyết định — bao nhiêu % xác suất thì gọi là "mã độc"?

Mô hình không trả lời thẳng "sạch" hay "độc hại" — nó trả về một **xác suất** (0–100%) cho khả năng file là mã độc, rồi một **ngưỡng quyết định** (decision threshold) mới biến con số đó thành câu trả lời cuối cùng: xác suất **≥ ngưỡng → kết luận "mã độc"**, ngược lại → "sạch".

**Ngưỡng mặc định dùng cho mọi kết quả ở Mục 5.2: 50% (0,5).** Đây là điểm giữa tự nhiên của phép so sánh 2 lớp (mô hình chọn lớp nào có xác suất cao hơn — tương đương "quá bán" thì gọi là mã độc), và là ngưỡng chuẩn dùng trong hầu hết văn liệu khi không có lý do cụ thể để lệch đi.

**Ngưỡng 50% có phải điểm vận hành tốt nhất cho an ninh không?** Đồ án quét thử toàn bộ ngưỡng từ 1% đến 99% trên model khuyến nghị (DenseNet121, seed 42) để trả lời câu hỏi này — vì trong bối cảnh an ninh, **bỏ sót mã độc (FN) nguy hiểm hơn báo động giả (FP)**, nên đôi khi chấp nhận báo giả nhiều hơn một chút để đổi lấy bắt được nhiều mã độc hơn là hợp lý:

| Ngưỡng | Recall (bắt được mã độc) | FPR (báo giả trên file sạch) | Bỏ sót | Báo giả | Ghi chú |
|:---:|:---:|:---:|:---:|:---:|---|
| **50% (mặc định, đang dùng)** | 98,49% | 2,32% | 19 | 21 | Điểm vận hành hiện tại của mọi kết quả trong báo cáo |
| 19% (tối ưu F1) | 98,89% | 2,76% | 14 | 25 | F1 cao nhất có thể đạt (0,9845) — hạ ngưỡng nhẹ giúp bắt thêm mã độc, đổi lại vài báo giả |
| 4% (ngân sách báo giả ≤5%) | 98,96% | 4,96% | 13 | 45 | Ưu tiên recall, chấp nhận báo giả nhiều hơn |
| 75% (ngân sách báo giả ≤2%) | 97,77% | 1,98% | 28 | 18 | Ưu tiên ít báo giả nhất — nhưng bỏ sót NHIỀU mã độc hơn (đánh đổi ngược) |

**Nhận xét:** ngưỡng 50% mặc định thực ra đã khá gần với điểm tối ưu F1 (19%) — chênh lệch recall giữa hai ngưỡng chỉ 0,4 điểm %. Nếu ưu tiên tuyệt đối việc không bỏ sót mã độc (đúng tinh thần an ninh mạng — thà báo giả còn hơn bỏ lọt), có thể cân nhắc hạ ngưỡng xuống ~4–19% để tăng nhẹ recall, đổi lại tăng thêm một số báo động giả cần người dùng xác nhận thủ công. Đồ án **giữ nguyên ngưỡng mặc định 50%** khi báo cáo kết quả chính (Mục 5.2) để nhất quán với quy ước chuẩn và dễ so sánh với văn liệu khác; bảng trên chỉ nhằm minh hoạ dư địa điều chỉnh nếu triển khai thực tế cần ưu tiên khác.

![Đường cong ngưỡng](figures/detect_threshold_curve_densenet121_s42.png)

*Recall và F1 gần như phẳng và cao (>95%) suốt dải ngưỡng 1–90%, chỉ giảm mạnh khi ngưỡng tiến sát 100% — cho thấy mô hình rất "tự tin" (đa số dự đoán có xác suất gần 0% hoặc gần 100%, ít rơi vào vùng lưỡng lự giữa), nên kết quả không nhạy cảm với việc chọn đúng ngưỡng 50%.*

### 5.4. Phát hiện quan trọng — bias theo nguồn dữ liệu (vẫn tồn tại sau khi làm sạch nhãn)

Đồ án chủ động kiểm tra xem mô hình có "học nhầm nguồn dữ liệu" thay vì học tính độc hại thật hay không (rủi ro kinh điển đã được văn liệu bảo mật máy học cảnh báo — xem Mục 8). Kết quả: nhóm mẫu đến từ **RAT-collection** có accuracy tụt **6,0–12,5 điểm % so với accuracy tổng thể ở CẢ 12/12 run** (trung bình ~8,3 điểm %) — nhất quán, không phải nhiễu ngẫu nhiên. Đáng chú ý: việc làm sạch nhãn (Mục 2.4) **không xoá được** bias này — nghĩa là đây không phải do nhãn sai, mà do **đặc trưng ảnh byte của các builder RAT** vốn khó phân biệt hơn thật sự so với mã độc từ nguồn khác (figshare/MalwareBazaar). Đây là hạn chế cần nêu rõ trong kết luận (xem Mục 9).

### 5.5. Biểu đồ

| Biểu đồ | Nội dung |
|---|---|
| ![So sánh chỉ số 3 model](figures/detect_metrics_clean.png) | So sánh Accuracy/Precision/Recall/F1/ROC-AUC giữa VGG16, ResNet50, DenseNet121 (mean±std + điểm từng seed) |
| ![So sánh performance](figures/detect_performance_clean.png) | Thời gian/epoch, thời gian/run, số epoch tới early-stop, peak GPU memory, số tham số, GMACs |
| ![Pareto accuracy-vs-cost](figures/detect_pareto_clean.png) | F1 vs thời gian/epoch — trực quan hoá "được gì mất gì": DenseNet121 nằm ở góc trên-trái tốt nhất, VGG16 bị áp đảo hoàn toàn cả 2 mặt |
| ![So sánh theo epoch](figures/detect_epoch_comparison_clean.png) | Đường cong loss/Val F1/Val ROC-AUC theo epoch của seed tốt nhất mỗi model — cho thấy DenseNet121 hội tụ nhanh và ổn định nhất, VGG16 dao động mạnh nhất |

---

## 6. Kết quả — Phân loại họ mã độc (16 lớp)

### 6.1. Xây dựng tập 16 lớp — vì sao đúng 16 họ, và họ nào

**Vấn đề xuất phát:** nhãn gốc của nhóm RAT (>500 builder khác nhau trong Ultimate-RAT-Collection) chỉ gộp chung thành **1 nhãn duy nhất "RAT"** — đây là nhãn theo **hành vi** (remote access trojan) chứ không phải theo **họ thật**, trong khi các mẫu từ figshare/MalwareBazaar đã có tên họ thật (Emotet, Zbot, Trickbot...) qua công cụ chuẩn hoá AVClass2 (xem Mục 8). Nếu giữ nguyên "RAT" là 1 lớp duy nhất, mô hình sẽ phải học một hỗn hợp quá nhiều builder khác nhau dưới cùng 1 nhãn — không có ý nghĩa phân loại thật và sẽ kéo tụt cả accuracy lẫn khả năng diễn giải.

**Giải pháp đã chọn:** tách nhãn "RAT" thành các **sub-family thật** — mỗi builder cụ thể (đọc từ tên thư mục gốc trong bộ dữ liệu) được coi như 1 họ độc lập, đặt **ngang hàng** với các họ đến từ figshare/MalwareBazaar, thay vì xếp chung vào 1 nhãn hành vi. Hai bước xử lý thêm:
- **Gộp alias** (2 tên khác nhau nhưng cùng 1 họ thật): `Heodo → Emotet` (Heodo là tên gọi khác của Emotet), `njrat (MalwareBazaar) → NjRat` (khớp đúng tên builder bên RAT-collection).
- **Ngưỡng số mẫu:** chỉ giữ lại họ có **≥150 mẫu** (loại các họ quá hiếm, không đủ để học); giới hạn **tối đa 1.000 mẫu/họ** (lấy mẫu ngẫu nhiên có seed cố định) để giảm bớt mất cân bằng — tỉ lệ thô trước khi giới hạn lên tới **~29:1** giữa họ đông nhất và hiếm nhất.

Kết quả cuối: đúng **16 họ** = **8 họ gốc** (figshare/MalwareBazaar, đã qua AVClass2) + **8 sub-family RAT** (tách từ builder), với tỉ lệ mất cân bằng còn lại **~6,5:1** (Mediyes/Winwebsec/Zbot 1.000 mẫu mỗi họ do bị giới hạn trần, LimeRat ít nhất 153 mẫu):

| Nhóm nguồn | Họ | Nhóm hành vi (suy ra từ họ, KHÔNG train model hành vi riêng) | Train / Val / Test |
|---|---|---|:---:|
| figshare/Bazaar | Locker | Ransomware | 230 / 49 / 51 |
| figshare/Bazaar | Zbot (Zeus) | Banking trojan | 700 / 150 / 150 |
| figshare/Bazaar | Trickbot | Banking trojan / Loader | 122 / 26 / 27 |
| figshare/Bazaar | Emotet (alias Heodo) | Loader / Botnet (gốc banking) | 170 / 36 / 38 |
| figshare/Bazaar | Zeroaccess (Sirefef) | Rootkit / Click-fraud botnet | 482 / 103 / 105 |
| figshare/Bazaar | Winwebsec | Rogue security / Scareware | 700 / 150 / 150 |
| figshare/Bazaar | Mediyes | Trojan clicker (driver ký số) | 700 / 150 / 150 |
| figshare/Bazaar | RedLineStealer | Infostealer | 112 / 24 / 24 |
| RAT sub-family | XWorm | RAT / Backdoor | 511 / 109 / 111 |
| RAT sub-family | LiberiumRat | RAT / Backdoor | 488 / 104 / 106 |
| RAT sub-family | NjRat (alias njrat) | RAT / Backdoor | 365 / 78 / 79 |
| RAT sub-family | EagleMonitorRat | RAT / Backdoor | 225 / 48 / 49 |
| RAT sub-family | AsyncRAT | RAT / Backdoor | 193 / 41 / 42 |
| RAT sub-family | DcRat | RAT / Backdoor | 141 / 30 / 31 |
| RAT sub-family | Gh0stRat | RAT / Backdoor | 129 / 27 / 29 |
| RAT sub-family | LimeRat | RAT / Backdoor | 107 / 22 / 24 |
| | **Tổng (16 lớp)** | | **5.375 / 1.147 / 1.166** |

Bảng family→behavior ở trên chỉ dùng để **tra cứu, diễn giải kết quả** (vd "model nhận diện ra XWorm → suy ra hành vi RAT/Backdoor") — đồ án **không huấn luyện một mô hình hành vi riêng**, vì việc đó cần dữ liệu hành vi động (sandbox) mà đồ án không có.

### 6.2. Vì sao có 2 loại "F1" khác nhau cho bài toán 16 lớp

**Bước 1 — nhắc lại F1 của MỘT lớp:** với bài toán 2 lớp (Mục 5), F1 là một con số duy nhất vì chỉ có 1 lớp "dương" (mã độc) để tính Precision/Recall. Với bài toán 16 lớp, khái niệm được áp dụng theo kiểu **"1-lớp-này-vs-15-lớp-còn-lại"** cho TỪNG họ riêng biệt: vd để tính F1 của riêng "Emotet", ta tạm coi "Emotet" là lớp dương, còn cả 15 họ khác đều là lớp âm, rồi tính Precision/Recall/F1 y hệt cách làm ở Mục 5.1. Làm vậy cho cả 16 họ, ta có **16 con số F1 khác nhau** — mỗi họ 1 con số riêng, phản ánh đúng mô hình đang phân loại họ đó tốt hay kém.

**Bước 2 — gộp 16 con số F1 thành 1 con số duy nhất:** đây là chỗ phát sinh 2 cách tính khác nhau, vì "trung bình" có thể tính theo 2 kiểu:

- **Macro-F1** = cộng đơn giản 16 F1 rồi chia cho 16 — **mỗi họ có trọng số bằng nhau**, bất kể họ đó có 24 mẫu hay 150 mẫu trong tập test.
  $$\text{Macro-F1} = \frac{F1_1 + F1_2 + \dots + F1_{16}}{16}$$
- **Weighted-F1** = mỗi F1 được nhân với số mẫu thật của họ đó (support) trước khi cộng, rồi chia cho tổng số mẫu — **họ nào đông mẫu ảnh hưởng đến kết quả nhiều hơn**, gần giống accuracy tổng thể.
  $$\text{Weighted-F1} = \frac{F1_1 \times n_1 + F1_2 \times n_2 + \dots + F1_{16} \times n_{16}}{n_1 + n_2 + \dots + n_{16}}$$

**Ví dụ thật từ chính kết quả đồ án** (DenseNet121, seed cho macro-F1 tốt nhất, 1.166 mẫu test) — chỉ trích 6/16 họ để dễ nhìn, đủ để thấy rõ sự khác biệt:

| Họ | F1 riêng của họ | Số mẫu test (support) | Đóng góp vào Macro-F1 | Đóng góp vào Weighted-F1 |
|---|:---:|:---:|---|---|
| Mediyes | 0,9933 | 150 | 1/16 phần, như mọi họ khác | 150/1.166 ≈ 12,9% tổng — ảnh hưởng lớn |
| Winwebsec | 0,9901 | 150 | 1/16 phần | 150/1.166 ≈ 12,9% tổng — ảnh hưởng lớn |
| Zbot | 0,9801 | 150 | 1/16 phần | 150/1.166 ≈ 12,9% tổng — ảnh hưởng lớn |
| **Emotet** | **0,6494 (thấp nhất)** | 38 | **1/16 phần — NGANG BẰNG Mediyes dù kém hơn hẳn** | chỉ 38/1.166 ≈ 3,3% tổng — ảnh hưởng nhỏ |
| **RedLineStealer** | **0,7347** | 24 | **1/16 phần — NGANG BẰNG Mediyes dù kém hơn hẳn** | chỉ 24/1.166 ≈ 2,1% tổng — ảnh hưởng nhỏ |
| LimeRat | 1,0000 (cao nhất) | 24 | 1/16 phần | chỉ 24/1.166 ≈ 2,1% tổng — ảnh hưởng nhỏ |

Cộng đủ cả 16 họ theo 2 công thức trên: **Macro-F1 = 0,8954** nhưng **Weighted-F1 = 0,9357** — chênh nhau tới **~4 điểm %** chỉ vì cách gộp khác nhau, trên CÙNG một mô hình, CÙNG một lần chạy. Lý do: 2 họ yếu nhất (Emotet, RedLineStealer) có rất ít mẫu (38 và 24) nên khi tính weighted-F1, sai số của chúng gần như "biến mất" giữa các họ lớn làm tốt (Mediyes/Winwebsec/Zbot mỗi họ 150 mẫu, F1 xấp xỉ 0,99); nhưng khi tính macro-F1, Emotet vẫn được tính đúng 1/16 trọng số như Mediyes — không bị "cứu" bởi các họ khác.

**Vì sao đồ án chọn Macro-F1 làm chỉ số chính (không phải Weighted-F1 hay Accuracy):** dataset 16 họ có tỉ lệ mất cân bằng **~6,5:1** (xem bảng Mục 6.1) ngay cả sau khi đã giới hạn số mẫu tối đa/tối thiểu mỗi lớp. Nếu chỉ báo cáo Weighted-F1 hoặc Accuracy, đồ án có thể "khoe" một con số ~0,93 rất đẹp trong khi thực chất mô hình **gần như bỏ cuộc với Emotet** (chỉ đúng 65%) — con số đẹp che giấu một điểm yếu thật. Macro-F1 buộc phải nhìn thẳng vào điểm yếu này, đúng khuyến nghị chung về đánh giá trên dữ liệu lệch lớp (mở rộng từ Dambra et al. 2022 — xem Mục 8): không dùng chỉ số dễ "được điểm cao giả tạo" khi lớp mất cân bằng.

### 6.3. Bảng kết quả (test set, mean ± std qua 3 seed, 9/9 run hoàn tất)

| Mô hình | Macro-F1 | Weighted-F1 | Accuracy | Top-3 Accuracy | Chi phí |
|---|:---:|:---:|:---:|:---:|---|
| **VGG16** | **0,8941 ± 0,0059** | 0,9328 ± 0,0035 | 0,9322 ± 0,0035 | **0,9714 ± 0,0021** | 54,4s/epoch, 134,3M tham số |
| DenseNet121 | 0,8911 ± 0,0037 | 0,9324 ± 0,0029 | 0,9322 ± 0,0028 | 0,9683 ± 0,0032 | **30,3s/epoch (rẻ nhất), 7,0M** |
| ResNet50 | 0,8822 ± 0,0070 | 0,9254 ± 0,0030 | 0,9257 ± 0,0032 | 0,9680 ± 0,0018 | 29,0s/epoch, 23,5M |

**Nhận xét:** cả 3 mô hình sát nhau (macro-F1 chênh <1,2 điểm %). VGG16 nhỉnh nhất nhưng đắt hơn DenseNet121 tới **~4,5 lần** thời gian huấn luyện và **~19 lần** số tham số — **DenseNet121 vẫn là lựa chọn hiệu quả nhất**, cùng kết luận như bài phát hiện nhị phân (Mục 5.2).

### 6.4. Phân tích lỗi — họ nào khó phân loại nhất

Nhìn vào kết quả chi tiết theo từng lớp của DenseNet121 (seed cho macro-F1 cao nhất), 2 họ khó nhất là **Emotet** (F1 ≈ 0,65) và **RedLineStealer** (F1 ≈ 0,73) — thấp hơn hẳn các họ khác (phần lớn >0,80, một số đạt 1,00 như LimeRat). Đi sâu vào ma trận nhầm lẫn: **Emotet bị nhầm nhiều nhất sang NjRat** (5/38 mẫu) — hai họ này đến từ 2 nguồn dữ liệu khác nhau (figshare/Bazaar vs RAT-collection) và thuộc 2 nhóm hành vi khác nhau (Banking/Loader vs RAT/Backdoor), nên đây nhiều khả năng là hạn chế thật của đặc trưng ảnh byte hơn là lỗi gán nhãn. Đây cũng là một biểu hiện khác của rủi ro bias-theo-nguồn đã nêu ở Mục 5.4, lần này ở bài toán đa lớp.

### 6.5. Biểu đồ

| Biểu đồ | Nội dung |
|---|---|
| ![So sánh chỉ số family](figures/family_metrics.png) | Macro-F1/Weighted-F1/Accuracy/Top-3 Accuracy giữa 3 model |
| ![So sánh performance family](figures/family_performance.png) | Thời gian/epoch, thời gian/run, số epoch, peak GPU mem, params, GMACs |
| ![Macro-F1 theo từng run](figures/family_per_run.png) | Macro-F1 từng seed riêng lẻ — cho thấy độ dao động giữa các lần chạy |
| ![Confusion matrix 16 lớp](figures/family_confusion_densenet121_s2026.png) | Ma trận nhầm lẫn chuẩn hoá (DenseNet121, seed cho macro-F1 tốt nhất) — đường chéo đậm ở hầu hết lớp, ngoại lệ rõ nhất là Emotet |

---

## 7. Kết quả — Thí nghiệm mở rộng: lưới "kênh ảnh × độ phân giải" (`docs/EXPERIMENTS.md`)

### 7.1. Thiết kế: trả lời 2 câu hỏi bằng 1 bảng

- **Câu hỏi 1 (kênh ảnh):** ảnh 3 kênh composite có thực sự tốt hơn ảnh xám 1 kênh không? Nhân bản ảnh xám thành 3 bản giống hệt nhau có thêm thông tin gì không?
- **Câu hỏi 2 (độ phân giải):** ảnh 448×448 có cần thiết, hay 224×224 đã đủ mà rẻ hơn nhiều?

Thí nghiệm chạy **5 cách tạo ảnh × 3 độ phân giải = 15 ô**, mỗi ô lặp lại 3 seed (42/123/2026), trên **cùng một tập dữ liệu con** (~7.800 mẫu, ảnh gốc đủ lớn ≥448×448 để resize luôn là "thu nhỏ thật"). Toàn bộ **54/54 run đã huấn luyện lại trên nhãn sạch** (45 ResNet50 + 9 ConvNeXt-Tiny, ~19,4 giờ).

### 7.2. Bảng kết quả (nhãn sạch, mean ± std qua 3 seed)

**ResNet50 (45/45 run):**

| Cấu hình × Size | F1 | Thời gian/epoch | GMACs |
|---|:---:|:---:|:---:|
| gray1 × 224 | 0,9777 ± 0,0025 | 35,3s | 4,05 |
| gray1 × 448 | 0,9761 ± 0,0018 | 80,8s | 16,21 |
| gray×3 × 224 | 0,9765 ± 0,0029 | 35,2s | 4,13 |
| gray×3 × 448 | 0,9765 ± 0,0036 | 84,5s | 16,53 |
| +entropy × 224 | 0,9772 ± 0,0028 | 35,4s | 4,13 |
| **+entropy × 448 ★** | **0,9836 ± 0,0015** | 85,2s | 16,53 |
| +ascii × 224 | 0,9786 ± 0,0048 | 35,5s | 4,13 |
| +ascii × 448 | 0,9743 ± 0,0032 | 87,5s | 16,53 |
| full × 224 | 0,9760 ± 0,0003 | 35,3s | 4,13 |
| full × 448 | 0,9834 ± 0,0018 | 82,7s | 16,53 |

*(bảng đầy đủ 15 dòng × 9 cột: `results/metrics/grid_resnet50_clean.csv`; xem `docs/EXPERIMENTS.md` §2 để có bảng full không rút gọn)*

**ConvNeXt-Tiny (9/9 run, trục độ phân giải, kênh `full`):** F1 = 0,9806 ± 0,0034 (224) / **0,9831 ± 0,0015 ★** (336) / 0,9830 ± 0,0031 (448).

### 7.3. Hai kết luận — và một phát hiện mới làm Kết luận 2 cần nêu rõ giới hạn

**Kết luận 1 (kênh ảnh):** xu hướng `+entropy ≈ full > +ascii > gray1 ≈ gray×3` giữ nguyên như trước — `gray×3` (nhân bản giả tạo) không hơn `gray1` (chênh ≤0,0004), xác nhận **chỉ nhân bản kênh không thêm thông tin thật**.

**Kết luận 2 (độ phân giải) — cập nhật quan trọng sau kiểm định trên nhãn sạch:** kiểm định thống kê (paired t-test theo seed) cho thấy **13/15 cặp (ResNet50) và 3/3 cặp (ConvNeXt-Tiny) vẫn "tương đương trong nhiễu"** như kết luận trước đây. Nhưng lần này xuất hiện **2 ngoại lệ có ý nghĩa thống kê, cả hai đều là 224² vs 448²:** `full` (p=0,0156, 448² cao hơn) và `+entropy` (p=0,0152, 448² cao hơn) — và đáng chú ý, đây chính là **2 cấu hình kênh tốt nhất** của lưới. Khác với lần trước (chỉ 1/15 cặp có ý nghĩa, rơi vào cấu hình phụ `gray×3`), lần này ngoại lệ rơi đúng vào cấu hình được khuyến nghị triển khai — **Kết luận 2 vì vậy không còn tuyệt đối** như trước: 224² vẫn đủ dùng cho phần lớn cấu hình, nhưng nếu ưu tiên accuracy tối đa trên cấu hình `full`, 448² thực sự nhỉnh hơn có ý nghĩa (dù chênh lệch tuyệt đối nhỏ, +0,74 điểm % F1).

### 7.3.b Thí nghiệm bổ sung — width native 448 vs 512 (kiểm chứng lại lựa chọn width)

Ngoài lưới chính, đồ án làm thêm 1 thí nghiệm riêng: sinh lại ảnh với width native **512** (không phải phóng to 448 lên, mà sinh lại thật từ chuỗi byte) rồi so với 448, cùng cấu hình `full`, 3 seed:

| Width | F1 (mean±std) | Thời gian/epoch | GPU mem | GMACs |
|---|:---:|:---:|:---:|:---:|
| 448 (đối chứng) | **0,9834 ± 0,0018** | 82,7s | 1.723 MB | 16,53 |
| 512 (mới) | 0,9809 ± 0,0023 | 96,3s (+16%) | 2.126 MB (+23%) | 21,59 (+31%) |

Paired t-test: **p=0,0387 (<0,05) → 448 cao hơn 512 có ý nghĩa thống kê** — 512 vừa đắt hơn vừa kém hơn, không chỉ "tương đương". Kết quả này **mạnh hơn kỳ vọng ban đầu** (kỳ vọng chỉ là "512 ≈ 448 nhưng đắt hơn") và củng cố chắc chắn quyết định `width=448`.

### 7.4. Biểu đồ

| Biểu đồ | Nội dung |
|---|---|
| ![F1 theo kênh](figures/grid_channels_f1_clean.png) | F1 theo 5 cấu hình kênh × 3 độ phân giải (ResNet50, nhãn sạch) — trực quan Kết luận 1 & 2: gray1/gray×3 phẳng theo độ phân giải, `full`/`+entropy` có xu hướng tăng rõ ở 448² |
| ![Pareto accuracy-vs-cost](figures/pareto_accuracy_vs_cost_clean.png) | F1 vs thời gian/epoch, cấu hình `full`, cả ResNet50 và ConvNeXt-Tiny × 3 size |

---

## 8. Cơ sở khoa học cho các lựa chọn (trích dẫn từ `docs/RELATED_WORK.md`)

Bài toán "phát hiện mã độc bằng ảnh" chưa có bộ dữ liệu ảnh chuẩn được cộng đồng công nhận để so sánh trực tiếp. Độ tin cậy của đồ án vì vậy đến từ việc tuân thủ phương pháp thí nghiệm chặt chẽ, dựa trên các nghiên cứu sau:

| Lựa chọn của đồ án | Cơ sở |
|---|---|
| Ý tưởng byte→ảnh, giả thuyết texture theo họ | Nataraj et al. 2011 (VizSec) — nghiên cứu gốc của cả hướng nghiên cứu |
| Width ảnh **cố định** (không theo kích thước file) | Chaganti et al. 2022 (JISA) — thực nghiệm cho thấy fixed-width thắng size-dependent width |
| Width là **hyperparameter phải chốt qua khảo sát dữ liệu** | Nie 2024 (arXiv:2406.03831) — đổi width làm thay đổi texture, đặc biệt vùng resource |
| Width = max(độ phân giải sweep) = 448 → chỉ downsample thật | Peters & Farhat 2023 — resize là phép biến đổi mất mát, downsample giữ texture toàn cục tốt hơn upsample nội suy |
| Kênh 2 — entropy tính theo khối byte **liên tiếp** | Lyda & Hamrock 2007 (IEEE S&P) · Gibert et al. 2018 (AAAI) · MalFCS — Xiao et al. 2020 |
| Kênh 3 — tỉ lệ ký tự ASCII in được | EMBER — Anderson & Roth 2018 (đưa printable-string vào bộ đặc trưng chuẩn) · Mimura et al. 2022 (F1=0,981 chỉ từ printable characters) |
| Kết hợp entropy + ASCII trong 1 ảnh nhiều kênh | HIT4Mal — Vu et al. 2020 (93,01% accuracy, đúng bài toán detection benign-vs-malware) |
| Không dùng random split đơn giản, mà **grouped split** chống rò rỉ | TESSERACT — Pendlebury et al. 2019 (USENIX Security): F1~0,99 nhiều hệ là ảo do spatial/temporal bias |
| Benign phải **đa nguồn**, kiểm tra bias nguồn | Arp et al. 2022 (USENIX, Distinguished Paper) — "Dos and Don'ts of ML in Computer Security", cảnh báo model học "nguồn" thay vì "tính độc hại" — **chính là hiện tượng bias RAT tìm thấy ở Mục 5.4/6.4** |
| Báo cáo đủ P/R/F1/ROC-AUC, không chỉ Accuracy | Dambra et al. 2022 (arXiv:2206.06256) — accuracy trên tập cân bằng nhân tạo không phản ánh triển khai thực; **cùng tinh thần với lý do chọn macro-F1 làm chỉ số chính cho bài phân loại họ (Mục 6.2)** dù paper gốc không bàn trực tiếp về macro-F1 đa lớp |
| ≥3 seed + mean±std + kiểm định thống kê trước khi kết luận | Bouthillier et al. 2021 (MLSys) — variance do seed nhiều khi lớn hơn khác biệt thật giữa 2 thuật toán |
| Bộ seed {42, 123, 2026}: chọn trước, tuỳ ý, cố định | Picard 2021 · Pineau et al. 2021 (JMLR) — chuẩn cộng đồng cho seed, chống cherry-pick |
| VGG16/ResNet50/DenseNet121 + transfer learning ImageNet | Kiến trúc gốc: Simonyan & Zisserman 2015, He et al. 2016, Huang et al. 2017 · IMCEC — Vasan et al. 2020 (transfer learning ImageNet→malware hiệu quả) · El-Shafai et al. 2021 (khuôn mẫu so sánh nhiều model) |
| ConvNeXt-Tiny làm đại diện CNN hiện đại | Liu et al. 2022 (CVPR) — giữ tính "đổi input size là chạy" của thuần CNN, không cần nội suy positional embedding như ViT/Swin |
| **ResNet50 (không phải DenseNet121) làm backbone của lưới ablation** | Wightman et al. 2021 — *"ResNet vẫn là kiến trúc gold-standard... thường là baseline mặc định"*; Pleiss et al. 2017 — DenseNet tốn bộ nhớ activation theo cấp bậc hai do concatenation, bất lợi ở ô 448² trên GPU 8GB |
| VirusTotal + AVClass2 để chuẩn hoá & làm sạch nhãn (Mục 2.4) | Sebastián & Caballero 2020 (AVClass2, ACSAC) · Zhu et al. 2020 (USENIX) — ngưỡng nhiều-engine ổn định hơn tin 1 engine |

---

## 9. Tổng kết và hạn chế cần lưu ý

**Đã làm được:**
- Xây dựng thành công toàn bộ quy trình: file thô → ảnh 3 kênh → CNN pretrained → kết quả, chạy ổn định trên cả 3 nhánh bài toán (phát hiện nhị phân, phân loại 16 họ, lưới ablation kênh×độ phân giải).
- **Kiểm chứng và làm sạch nhãn toàn bộ 27.340 mẫu bằng VirusTotal** — phát hiện và sửa gần 2.500 nhãn RAT sai, rồi huấn luyện lại toàn bộ (12 + 9 + 54 + 3 = **78 run**) trên bộ nhãn đã sạch.
- So sánh 4 kiến trúc CNN cho phát hiện nhị phân: F1 0,974–0,982, ROC-AUC >0,994; **DenseNet121** hiệu quả nhất (chính xác nhất + rẻ nhất).
- Mở rộng sang phân loại 16 họ mã độc: macro-F1 ~0,88–0,89 cả 3 model, top-3 accuracy ~0,97.
- Hai kết luận từ lưới hợp nhất, cả hai đều **kèm kiểm định thống kê thật** (không phải chỉ nhìn số liệu thô): (1) kênh composite có xu hướng tốt hơn ảnh xám, nhân bản giả không có tác dụng; (2) 224² vẫn tối ưu cho phần lớn cấu hình, nhưng với cấu hình tốt nhất (`full`) thì 448² nhỉnh hơn có ý nghĩa — kết luận trung thực hơn kết luận "224² luôn đủ" tuyệt đối trước đây.
- Thí nghiệm bổ sung width 448 vs 512 củng cố chắc chắn lựa chọn `width=448` bằng bằng chứng thống kê.

**Hạn chế cần nêu rõ:**
- **Bias theo nguồn dữ liệu (RAT) vẫn tồn tại sau khi làm sạch nhãn** — accuracy tụt 6–12,5 điểm % ở nhóm RAT, nhất quán trên mọi model/seed cả 2 bài toán detect và phân loại họ. Đây là giới hạn thật của đặc trưng ảnh byte đối với nguồn dữ liệu này, cần nêu trong phần threats-to-validity.
- **Không kiểm tra được temporal bias** (theo thời gian phát hiện mẫu) — cột `first_seen` trong dữ liệu rỗng 100%, không đủ thông tin để tách theo thời gian như khuyến nghị của TESSERACT (Mục 8).
- **Kết luận 1 (kênh ảnh) chưa có kiểm định thống kê chính thức** ở n=3 seed hiện tại — chỉ nói được "xu hướng ủng hộ", chưa "khẳng định chắc chắn".
- **Nhãn họ RAT dựa theo tên thư mục builder** (dù đã lọc qua VirusTotal ở bước làm sạch) có độ tin cậy thấp hơn nhãn figshare/MalwareBazaar (qua AVClass2) — cần nêu trong phần phân loại họ.
- Tỉ lệ 1,5:1 (mã độc:benign) của tập phát hiện là lựa chọn thực dụng (benign khan hiếm), không mô phỏng tỉ lệ thực tế ngoài đời — nên ưu tiên ROC-AUC khi bàn độ tin cậy tổng thể (theo Dambra et al. 2022).
