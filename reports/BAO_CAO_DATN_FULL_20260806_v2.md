**BÁO CÁO ĐỒ ÁN TỐT NGHIỆP**

**Phát hiện mã độc bằng kỹ thuật học sâu dựa trên biểu diễn ảnh**

# **PHẦN 1 — HUẤN LUYỆN PHÁT HIỆN (DETECT)**

## **1.1. Thu thập dữ liệu**

Dữ liệu là các file PE thô (đầy đủ header) từ nhiều nguồn để chống thiên lệch nguồn. Sau khi dedup SHA-256 và kiểm chứng nhãn 100% dataset bằng VirusTotal + ClamAV, thu được 26.241 mẫu (labels_clean).

### **Nguồn MALWARE (17.969 mẫu)**

| **Nguồn** | **Số file** | **Mô tả** |
|----|:--:|:--:|
| **figshare 6635642** | **8.970** | **5 loại malware PE + benign kèm theo** |
| **Ultimate-RAT-Collection** | **7.968** | **builder/payload RAT, nhãn = tên thư mục** |
| **MalwareBazaar** | **1.031** | **kéo theo signature (họ) qua API** |
| **Tổng malware** | **17.969** |  |

### **Nguồn BENIGN (8.272 mẫu — đa nguồn chống bias)**

| **Nguồn**                                                     | **Số file** |
|---------------------------------------------------------------|:-----------:|
| **RAT builders (0-engine, VT xác nhận sạch → chuyển benign)** |  **2.447**  |
| **Windows 10 System32**                                       |  **1.729**  |
| **Program Files (máy host)**                                  |  **1.175**  |
| **Windows 10 SysWOW64**                                       |   **960**   |
| **figshare benign**                                           |   **968**   |
| **Windows 10 WinSxS**                                         |   **576**   |
| **Program Files (đóng gói)**                                  |   **250**   |
| **Sysinternals**                                              |   **151**   |
| **Khác (opensource/portable apps)**                           |   **16**    |
| **Tổng benign**                                               |  **8.272**  |

### **Lý do chọn các nguồn**

- figshare 6635642: bộ PE thô công khai, có sẵn CẢ malware (5 loại) LẪN benign, được dùng rộng trong văn liệu → dễ đối chiếu; đã verify lại bằng VirusTotal.

- MalwareBazaar (abuse.ch): kho malware THẬT, kéo được theo signature (họ) qua API → co giãn số lượng theo nhu cầu và lấy được mẫu mới đúng thời điểm.

- Ultimate-RAT-Collection: kho RAT builder/payload rất phong phú (500+ họ) → bổ sung đa dạng họ RAT mà 2 nguồn kia thiếu.

- **Benign đa nguồn (Win10 System32/SysWOW64/WinSxS, Program Files, Sysinternals, figshare, portable apps):** benign là lớp KHAN HIẾM, nên phải đa dạng nguồn để CHỐNG THIÊN LỆCH NGUỒN — nếu benign chỉ đến từ một nguồn còn malware từ kho khác, model dễ học 'nguồn dữ liệu' thay vì 'tính độc hại' (bẫy source bias).

**Cơ sở tài liệu**

- **TESSERACT (Pendlebury 2019) —** chứng minh F1 ~0,99 của nhiều hệ malware-ML là ẢO do thiên lệch không gian/thời gian → cơ sở cho việc đồ án đa dạng nguồn benign và split chống rò rỉ (biến thể/họ không vắt qua train/test).

- **Dos & Don'ts of ML in Security (Arp 2022) —** liệt kê các lỗi phổ biến gồm 'sampling bias' → nhắc đồ án tránh bẫy model học 'nguồn dữ liệu' thay vì 'tính độc hại' (lý do benign phải đa nguồn).

- **AVClass2 (Sebastián & Caballero 2020) —** chuẩn hóa nhãn AV đa-engine về một họ nhất quán → cơ sở gán/gộp họ và kiểm chứng nhãn.

- **Zhu 2020 (Label Dynamics) —** nhãn AV lật theo thời gian; gộp theo NGƯỠNG số engine giúp ổn định → cơ sở quy tắc lọc VT ≥5 engine của đồ án.

Kiểm chứng VirusTotal phát hiện ~21% nhãn RAT sai (2.447 mẫu builder thực chất lành tính → chuyển malware→benign); MalwareBazaar 99,6% sạch; figshare đúng nhãn. Quy tắc lọc VT (≥ 5 engine → malware; benign bị vài engine detect → loại) dựa trên phân tích ổn định nhãn của Zhu 2020.

### **Chia tập phát hiện (split_clean — cân bằng ~1,4:1)**

Bài phát hiện dùng tập cân bằng (cap bớt malware do benign khan hiếm), chia stratified chống rò rỉ (dedup SHA-256, biến thể/họ không vắt qua train/test).

| **Tập**        | **Benign** | **Malware** |  **Tổng**  |
|----------------|:----------:|:-----------:|:----------:|
| **Train**      | **4.212**  |  **5.878**  | **10.090** |
| **Validation** |  **923**   |  **1.243**  | **2.166**  |
| **Test**       |  **907**   |  **1.256**  | **2.163**  |
| **TỔNG**       | **6.042**  |  **8.377**  | **14.419** |

Tỉ lệ 1,5:1 là lựa chọn thực dụng (cap malware, giữ toàn bộ benign); theo Dambra 2022, cần nêu rằng precision đo được sẽ lạc quan hơn triển khai thực → ưu tiên ROC-AUC (ít nhạy tỉ lệ lớp).

## **1.2. Tiền xử lý & các kênh ảnh**

Đọc toàn bộ chuỗi byte của PE thô (giữ header) → chuyển thành ảnh 3 kênh composite, cả 3 kênh đều sinh từ chuỗi byte, căn chỉnh không gian trùng nhau:

- Kênh 1 — Grayscale: mỗi byte (0–255) là một pixel; width native CỐ ĐỊNH = 448, height = ceil(len/448). Texture thô của file.

- Kênh 2 — Entropy: Shannon entropy trên cửa sổ byte liên tiếp (256 byte), trải về vị trí byte → chuẩn hóa 0–255. Phát hiện vùng packed/mã hóa.

- Kênh 3 — Tỉ lệ ASCII in được: tỉ lệ byte 0x20–0x7E trong cửa sổ byte → làm nổi vùng chuỗi/text vs code/packed.

Stack \[k1,k2,k3\] → 3×H×W, resize về img_size khi train, chuẩn hóa per-channel bằng thống kê tập train (KHÔNG dùng stat ImageNet). Bỏ file \< 4 KB, đọc tối đa 30 MB/file.

**Cơ sở tài liệu**

- **Nataraj 2011 (Malware Images) —** lần đầu biểu diễn byte thành ảnh grayscale và chỉ ra texture PHÂN BIỆT được giữa các họ malware → giả thuyết nghiên cứu gốc của đồ án + quy ước 'kênh 1 = grayscale từ byte'.

- **Lyda & Hamrock 2007 (Entropy Analysis) —** entropy cao báo hiệu vùng PACKED/mã hóa → cơ sở lý thuyết cho kênh 2 (entropy tính trên cửa sổ byte liên tiếp 256B).

- **Gibert 2018 · MalFCS (Xiao 2020) —** chỉ riêng biểu diễn entropy + CNN đã đạt accuracy ~0,99 → kỳ vọng hợp lý rằng ghép entropy làm kênh bổ sung sẽ tăng thông tin (điều lưới ablation của đồ án kiểm chứng).

- **Otsubo 2022 · Wojnowicz 2016 —** chuỗi ký tự IN ĐƯỢC (printable) và kết hợp entropy+string phát hiện malware rất tốt → cơ sở cho kênh 3 (tỉ lệ ASCII) và cho ý tưởng gộp 3 kênh.

### **"Native width" là gì?**

Thuật ngữ *native width* được dùng xuyên suốt báo cáo, nên cần định nghĩa rõ trước khi bàn vì sao chốt giá trị 448.

Một file PE khi đọc thô chỉ là **một chuỗi byte 1 chiều** — dãy số 0–255 nối đuôi nhau, hoàn toàn không có khái niệm "hàng" hay "cột". Muốn biến nó thành ảnh 2 chiều cho CNN xử lý, ta phải TỰ quy định **cắt bao nhiêu byte thì xuống dòng**. Con số đó chính là native width:

> **native width (W)** = số byte được xếp trên **MỖI HÀNG** của ảnh gốc.
> Chiều cao ảnh suy ra theo đó: **height = ceil(len(bytes) / W)**; chỉ hàng cuối được pad 0 nếu thiếu byte.

Gọi là *native* (gốc, nguyên bản) vì đây là kích thước ảnh **sinh trực tiếp từ chuỗi byte**, chưa qua bất kỳ phép co giãn nào. Ví dụ file 540.672 byte với W = 448 cho ảnh gốc **1.207 × 448** pixel.

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image11.png" style="width:6.5in;height:3.16in" />

*Hình 1.1. Native width là gì — cùng một đoạn byte, ba giá trị W cho ba ảnh khác hẳn nhau về hình dạng lẫn texture. Panel ngoài cùng bên phải (viền xanh đứt) là BƯỚC KHÁC: resize về img_size.*

#### **Phân biệt native width với img_size — hai tham số dễ nhầm**

|                        | **native width (W)**                                        | **img_size**                                          |
|------------------------|-------------------------------------------------------------|-------------------------------------------------------|
| **Là gì**              | số byte trên mỗi hàng khi cuộn chuỗi byte                    | cạnh của ảnh VUÔNG đưa vào CNN                        |
| **Xảy ra ở bước nào**  | sinh ảnh (tiền xử lý, chạy 1 lần, lưu ra đĩa)               | nạp dữ liệu lúc train (transform, mỗi lần đọc ảnh)    |
| **Đổi giá trị thì**    | phải SINH LẠI toàn bộ ảnh từ file PE                        | chỉ đổi tham số resize, dùng lại ảnh cũ               |
| **Ảnh hưởng gì**       | đổi CÁCH các byte nằm cạnh nhau → đổi texture                | đổi mức chi tiết còn giữ lại sau khi thu nhỏ         |
| **Giá trị trong đồ án**| **448, cố định cho mọi mẫu**                                 | **224 / 336 / 448** (trục độ phân giải của Mục 1.4)   |

Vì đồ án luôn sinh ảnh ở native width 448 rồi mới resize, nên ô "full @224" ở Bảng 1.2 nghĩa là *ảnh gốc 448 thu nhỏ về 224×224* — KHÁC hoàn toàn với "native-224" ở Bảng 1.1 (*sinh ảnh trực tiếp ở W = 224*). Hai thứ này cho kết quả khác nhau và được đo bằng hai thí nghiệm riêng.

#### **Vì sao native width lại quan trọng?**

- **Nó quyết định "hàng xóm" của mỗi byte.** Trong ảnh, pixel nằm ngay DƯỚI một byte chính là byte cách nó đúng W vị trí trong file. Đổi W là đổi toàn bộ quan hệ trên–dưới, tức đổi texture mà CNN nhìn thấy — dù nội dung file không thay đổi một byte nào. Hình 1.1 cho thấy rõ: cùng một đoạn byte, ba giá trị W cho ba ảnh trông khác hẳn.

- **Nó là TRẦN độ phân giải thật.** Ảnh sinh ở W = 448 có thể thu nhỏ về 224 (mất mát thật, nhưng thông tin gốc vốn có đủ); ngược lại ảnh sinh ở W = 224 mà phóng lên 448 chỉ là nội suy — pixel "bịa" ra, không thêm thông tin nào. Đây chính là lý do đồ án sinh ảnh ở độ phân giải LỚN NHẤT của lưới (448) rồi mới downsample xuống 336/224.

- **Cố định W mới so sánh được giữa các mẫu.** Nếu mỗi file một W khác nhau, cùng một pattern byte sẽ tạo hình dạng khác nhau ở mỗi file, CNN không học được đặc trưng nhất quán — lý do trình bày ngay ở mục kế tiếp.


### **Vì sao WIDTH CỐ ĐỊNH (không theo kích thước file) và vì sao = 448**

- **Cố định thay vì theo kích thước file:** nếu mỗi file một width (theo file size như bảng tra của Nataraj 2011), thì CÙNG một pattern byte sẽ tạo texture KHÁC nhau giữa các mẫu → CNN khó học đặc trưng nhất quán. Chaganti 2022 chứng minh fixed width thắng size-dependent width; Nie 2024 kết luận width là siêu tham số phải chọn và cố định có chủ đích.

- **Vì sao = 448:** (1) 448 = độ phân giải LỚN NHẤT của lưới sweep (448²) → mọi resize về 224/336 là THU NHỎ thật (giữ texture toàn cục), không phải phóng to nội suy 'bịa' pixel — nhờ vậy so sánh độ phân giải mới công bằng; (2) chọn qua EDA phân bố kích thước file của chính dataset; (3) 448 = 2×224; (4) nằm trong dải width phổ biến của văn liệu 256–1024 (Chaganti dùng 512).

**Cơ sở tài liệu**

- **Chaganti 2022 (EfficientNet) —** chứng minh width CỐ ĐỊNH (512) cho phân loại tốt hơn width theo kích thước file trên BIG2015, vì texture giữa các mẫu đồng nhất → cơ sở trực tiếp cho việc đồ án dùng MỘT width cố định; giá trị 512 cùng bậc với 448.

- **Nie 2024 (Image Segmentation) —** width là SIÊU THAM SỐ phải chốt bằng thực nghiệm (width 1024 logloss 0,0265 \< bảng Nataraj 0,0316 \< sqrt-file-size 0,0330) → cơ sở đồ án chọn width qua EDA thay vì lấy đại một con số.

- **Peters & Farhat 2023 · Rukundo 2021 —** resize là phép biến đổi MẤT MÁT và quan hệ accuracy–kích-thước phi tuyến → cơ sở dùng ảnh native LỚN (448) rồi thu nhỏ, và cho việc khảo sát độ phân giải tối ưu.

### **Nếu được chọn width, sao không native-224 ngay mà phải 448 rồi resize?**

**Trả lời (có số liệu thực nghiệm):** ở độ phân giải 224, ảnh native-224 (F1 = 0,9769) và ảnh native-448 rồi resize về 224 (ô 'full @224' = 0,9760) cho kết quả GẦN NHƯ NHAU. Nên nếu CHỈ cần một model 224, sinh native-224 cũng được.

### **So sánh width native 224 vs 448 vs 512 — vì sao chốt 448 (không phải 512)**

Thí nghiệm bổ sung trên ResNet50 (cấu hình full, tập sweep_clean): sinh lại ảnh ở đúng width native 224/448/512 rồi train ở đúng độ phân giải đó (không upscale), 3 seed.

| **Width native** |    **F1 (3 seed)**    | **Thời gian/epoch** |    **GMACs**     |
|------------------|:---------------------:|:-------------------:|:----------------:|
| **224**          |  **0,9769 ± 0,0051**  |      **36,7s**      |     **4,13**     |
| **448**          | **0,9834 ± 0,0018 ★** |        82,7s        |      16,53       |
| **512**          |  **0,9809 ± 0,0019**  |  **97,0s (+16%)**   | **21,59 (+31%)** |

*Bảng 1.1. Width native — 448 cao nhất; 224 thấp hơn; 512 vừa ĐẮT hơn (+16% thời gian, +31% GMACs) vừa F1 THẤP hơn 448.*

**Kết luận:** 448 là ĐIỂM NGỌT. So 448 vs 512 bằng paired t-test theo seed: p = 0,0387 (\< 0,05) → 448 cao hơn 512 CÓ Ý NGHĨA thống kê, dù 512 đắt hơn 16–31%. Mở rộng width quá 448 không thêm thông tin có ích, có thể còn làm loãng texture cục bộ. Kết hợp với native-224 (0,9769 \< 448) → 448 là lựa chọn tối ưu, củng cố chắc chắn quyết định image_width = 448.

***Cơ sở tài liệu:** thí nghiệm nội bộ (docs/EXPERIMENTS.md §9b, nhãn sạch, 3 seed); nguyên tắc resize mất mát → cần native lớn — Peters & Farhat 2023.*

## **1.3. Các mô hình sử dụng**

Transfer learning từ ImageNet (in_chans=3), fine-tune toàn mạng. Ba kiến trúc CNN kinh điển, làm backbone phổ biến nhất trong văn liệu ảnh-mã-độc:

- VGG16 (Simonyan & Zisserman 2014): sâu 16 lớp, filter 3×3 xếp chồng; nặng nhất (134M tham số).

- ResNet50 (He et al. 2016): residual connection, cân bằng hiệu năng/tài nguyên; là backbone tham chiếu cho lưới ablation.

- DenseNet121 (Huang et al. 2017): dense connection (tái dùng đặc trưng), nhẹ nhất (6,96M tham số), hiệu quả tham số cao.

### **Ngưỡng quyết định của 3 bài toán**

- **Phát hiện (detect) — 2 lớp softmax:** dự đoán = argmax, tương đương ngưỡng 0,5 trên P(malware). Có thể chỉnh ngưỡng theo đường cong ROC nếu muốn siết FPR (vd 0,1% FPR cho quét hàng loạt).

- **Phân loại họ (family) — 16 lớp softmax:** dự đoán = argmax (lớp có xác suất cao nhất). 16 xác suất cộng lại = 1 (một mẫu thuộc đúng một họ).

- **Phân loại hành vi (behavior) — 6 nơ-ron sigmoid (multi-label):** mỗi hành vi so với ngưỡng 0,5 ĐỘC LẬP; các xác suất KHÔNG cộng lại = 1 → một mẫu có thể vượt ngưỡng nhiều hành vi cùng lúc.

Đánh giá: Accuracy, Precision/Recall/F1, ROC-AUC, Confusion Matrix; mỗi cấu hình ≥ 3 seed (42/123/2026), báo cáo mean ± std + kiểm định thống kê (theo Bouthillier 2021 — chênh lệch nhỏ giữa model phải qua kiểm định, không kết luận từ 1 run).

### **Vì sao đồ án chú trọng chỉ số F1 (không phải Accuracy hay chỉ số khác)**

Ba bài toán của đồ án đều có dữ liệu MẤT CÂN BẰNG: phát hiện malware:benign ≈ 1,5:1, phân loại họ lệch tới ~29:1 (thô), hành vi ~5,7:1. Với dữ liệu lệch, **Accuracy gây hiểu lầm** — model chỉ cần đoán thiên về lớp đa số vẫn cho accuracy cao nhưng thực chất vô dụng (bỏ lọt lớp hiếm). Vì vậy đồ án lấy F1 làm chỉ số chính.

- **F1 = trung bình điều hòa của Precision và Recall**, chỉ cao khi CẢ HAI cùng cao — nên không thể "ăn gian" bằng cách bỏ một trong hai.

- **Đúng ngữ cảnh phát hiện mã độc:** Recall thấp = bỏ lọt mã độc (rủi ro an ninh nghiêm trọng); Precision thấp = báo động giả nhiều (tốn công điều tra, mất niềm tin). F1 buộc cân bằng đồng thời hai loại rủi ro này, điều Accuracy không phản ánh được.

- **Nhất quán với dữ liệu lệch lớp:** bài họ dùng macro-F1 (mỗi lớp trọng số bằng nhau, lớp hiếm không bị "nuốt"), bài hành vi multi-label dùng thêm mAP — cùng tinh thần ưu tiên chỉ số phản ánh đúng lớp thiểu số.

Lưu ý: đồ án KHÔNG bỏ các chỉ số khác — vẫn báo cáo đầy đủ Accuracy, Precision, Recall, ROC-AUC và confusion matrix để nhìn toàn cảnh; ROC-AUC bổ trợ (đánh giá khả năng phân tách độc lập với ngưỡng). F1 là chỉ số để KẾT LUẬN, các chỉ số kia để DIỄN GIẢI.

## **1.4. Thí nghiệm hợp nhất: Kênh ảnh × Độ phân giải**

Một thí nghiệm hợp nhất trên ResNet50: 5 cấu hình kênh × 3 độ phân giải = 15 ô, mỗi ô 3 seed, cùng tập sweep_clean (nhãn sạch, res_eligible ≥ 448²). Từ một bảng rút ra 2 kết luận.

### **Vì sao chọn ResNet50 làm mô hình chạy lưới (không phải VGG16 hay DenseNet121)**

Lưới 5×3 = 15 ô × 3 seed = 45 lần train chỉ cho MỘT kiến trúc. Mục tiêu của lưới không phải tìm model mạnh nhất mà là **so sánh CÔNG BẰNG ảnh hưởng của kênh ảnh và độ phân giải**, nên cần một backbone trung tính, mang tính tham chiếu. ResNet50 được chọn vì:

- **Backbone tham chiếu chuẩn mực:** ResNet50 (residual connection) là kiến trúc được trích dẫn và tái lập nhiều nhất trong văn liệu ảnh, nên kết luận rút ra dễ đối chiếu với các công trình khác.

- **Cân bằng chi phí — điểm giữa của 3 model:** VGG16 quá nặng (134M tham số, ~15,5 GMACs, train chậm ~2×) → 45 run sẽ cực tốn; DenseNet121 tuy nhẹ nhưng kiến trúc dense-connection đặc thù, dễ khiến kết luận về kênh/độ phân giải bị nhuốm theo đặc tính riêng của nó. ResNet50 nằm giữa: đủ mạnh, chi phí vừa phải, kiến trúc "trung lập".

- **Không thiên vị kết quả bàn giao:** ResNet50 chỉ dùng để CHẠY LƯỚI (rút 2 kết luận về kênh & độ phân giải). Việc so sánh để chọn model bàn giao là thí nghiệm riêng ở Mục 1.5, chạy đủ cả 3 kiến trúc — và DenseNet121 mới là bản được bàn giao. Hai việc tách bạch nên lựa chọn ResNet50 ở đây không ảnh hưởng kết luận chọn model cuối.

### **Bảng F1 (%) theo cấu hình kênh × độ phân giải — ResNet50 (nhãn sạch, mean 3 seed)**

| **Cấu hình kênh**      | **224²**  | **336²**  |  **448²**   |
|------------------------|:---------:|:---------:|:-----------:|
| **gray1 (xám 1 kênh)** | **97,77** | **97,96** |  **97,61**  |
| **gray×3 (nhân bản)**  | **97,65** | **97,60** |  **97,65**  |
| **+entropy**           | **97,72** | **97,95** | **98,36 ★** |
| **+ascii**             | **97,86** | **97,93** |  **97,43**  |
| **full (composite)**   | **97,60** | **98,10** | **98,34 ★** |

*Bảng 1.2. F1 (%) trung bình 3 seed (nhãn sạch). Ở 448², hai cấu hình composite (+entropy 98,36; full 98,34) cao nhất rõ rệt.*

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image1.png" style="width:6.25in;height:3.125in" />

*Hình 1.2. F1 theo cấu hình kênh, nhóm theo độ phân giải (nhãn sạch).*

**Kết luận 1 (theo hàng — kênh):** kênh kỹ thuật (entropy/ASCII) thêm thông tin thật — ở 448², +entropy (98,36) và full (98,34) vượt hẳn ảnh xám (~97,6), trong khi gray×3 (chỉ nhân bản) không hơn gray1. Ba kênh composite hữu ích hơn ảnh xám 1 kênh; nhân bản kênh thì không.

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image2.png" style="width:5.41667in;height:3.3125in" />

*Hình 1.3. Accuracy-vs-Cost: 224² rẻ hơn ~2–4× nhưng ở cấu hình composite tốt nhất, 448² cao hơn có ý nghĩa.*

**Kết luận 2 (theo cột — độ phân giải):** 13/15 cặp 224² vs 448² tương đương trong nhiễu (p \> 0,05), NHƯNG ở hai cấu hình tốt nhất — +entropy (p = 0,015) và full (p = 0,016) — 448² cao hơn 224² CÓ Ý NGHĨA THỐNG KÊ (paired t-test). Vậy không khẳng định '224 luôn đủ': 224² rẻ ~2–4× và đủ tốt cho phần lớn cấu hình, nhưng muốn F1 cao nhất với ảnh composite thì 448² nhỉnh hơn — cần nêu rõ giới hạn này.

**Cơ sở tài liệu**

- **Rukundo 2021 (Image Size Impact) —** quan hệ accuracy–độ-phân-giải PHI TUYẾN (tăng size quá mức thì accuracy đi ngang rồi giảm) → cơ sở cho kỳ vọng 224² xấp xỉ 448².

- **Peters & Farhat 2023 (High-res MIL) —** ảnh độ phân giải cao giữ texture, resize gây mất mát → cơ sở dùng native lớn (448) làm gốc downsample.

- **Bouthillier 2021 (Variance in ML) —** phương sai từ seed/khởi tạo/lấy mẫu có thể làm sai lệch so sánh → cơ sở chạy ≥3 seed + kiểm định thống kê (paired t-test) thay vì kết luận từ 1 run.

## **1.5. Kết quả huấn luyện PHÁT HIỆN (3 model, nhãn sạch)**

So sánh 3 kiến trúc trên ảnh full 3 kênh @224, mỗi model 3 seed. Đây là kết quả headline của đề tài.

| **Model** | **Accuracy** | **F1** | **ROC-AUC** | **Params** | **T/run (phút)** |
|----|:--:|:--:|:--:|:--:|:--:|
| **DenseNet121** | **0,9786** | **0,9815 ★** | 0,9952 | 6,96M | 12,9 |
| **ResNet50** | **0,9743** | **0,9779** | **0,9940** | **23,5M** | **17,1** |
| **VGG16** | **0,9699** | **0,9742** | **0,9954** | **134,3M** | **28,4** |

*Bảng 1.3. Phát hiện nhị phân — trung bình 3 seed. DenseNet121: F1 cao nhất mà nhẹ & nhanh nhất.*

**Nhận xét:** Cả 3 model đạt F1 ≥ 0,974 và ROC-AUC ≥ 0,994 — phương pháp ảnh-byte phát hiện mã độc rất hiệu quả. DenseNet121 là lựa chọn tốt nhất: F1 0,9815 cao nhất trong khi chỉ 6,96M tham số (nhẹ hơn VGG16 ~19×) và train nhanh nhất → được bàn giao cho dashboard.

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image3.png" style="width:6.25in;height:2.84375in" />

*Hình 1.4. So sánh Accuracy/Precision/Recall/F1/ROC-AUC giữa 3 model (trung bình 3 seed).*

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image4.png" style="width:4.27083in;height:3.61458in" />

*Hình 1.5. Pareto Accuracy-vs-Cost — DenseNet121 ở góc tối ưu (chính xác nhất + rẻ nhất).*

# **PHẦN 2 — PHÂN LOẠI HÀNH VI (MULTI-LABEL)**

## **2.1. Thu thập dữ liệu**

Bài độc lập, dựng dataset MỚI hoàn toàn từ MalwareBazaar. Chỉ giữ file PE (exe/dll), kéo đa dạng từ 39 họ khác nhau. Tổng 9.384 mẫu PE unique, gán 6 nhãn hành vi (multi-label): backdoor, stealer, loader, ransomware, banking, worm.

### **Lý do chọn nguồn & thiết kế**

- Thuần MalwareBazaar: để MỌI mẫu đều có nhãn hành vi đồng đều (Bazaar liên thông sandbox Triage + có tag), tránh lỗ hổng độ phủ khi trộn nhiều nguồn.

- Đa dạng theo họ mỗi hành vi (vd stealer gộp nhiều họ): buộc model học đặc trưng HÀNH VI, không đi tắt theo họ.

- Chỉ PE (exe/dll): để đồng nhất pipeline ảnh-byte và so sánh được với detect/family (loại .vbs/.js/.doc).

### **Nguồn nhãn (per-sample, phủ 100%)**

| **Nguồn nhãn**                                         | **Số mẫu** |  **%**   |
|--------------------------------------------------------|:----------:|:--------:|
| **ClarAVy (đồng thuận AV từ VirusTotal) — nhãn chính** | **8.124**  | **86,6** |
| **MB Triage vi_tags (sandbox động, bù)**               |  **938**   | **10,0** |
| **Signature tải về (fallback)**                        |  **322**   | **3,4**  |

**Cơ sở tài liệu**

- **AVClass2 (Sebastián & Caballero 2020) —** trích không chỉ họ mà cả THẺ (class/behavior/file-property) từ nhãn AV lộn xộn → cơ sở cho ý tưởng dán nhãn hành vi từ nhãn AV thay vì chỉ dán họ.

- **ClarAVy (Joyce et al. 2025) —** công cụ đồng thuận nhãn AV thế hệ mới, được dùng để gán nhãn cho bộ EMBER2024 → cơ sở chọn ClarAVy làm NGUỒN NHÃN CHÍNH (86,6%) cho tập hành vi của đồ án.

- **Capa (Mandiant) —** ánh xạ năng lực tĩnh của mẫu sang kỹ thuật MITRE ATT&CK từ bytecode (không chạy) → cơ sở dùng Capa làm nguồn ĐỐI CHIẾU tĩnh cho nhãn hành vi.

Kiểm chứng chéo bằng Capa (8.998 mẫu có capability). Đồng thuận 3 nguồn: 6.123 mẫu (65%) high-confidence. Nhãn là silver-standard (đồng thuận AV/sandbox), không phải chân lý — nêu rõ trong giới hạn.

- **"Nhãn silver-standard" là gì?** Trong học máy, "gold-standard" (nhãn vàng) là nhãn do CHUYÊN GIA con người tự tay xác minh từng mẫu — chính xác nhất nhưng cực tốn công, gần như bất khả thi với ~9.400 mẫu mã độc. "Silver-standard" (nhãn bạc) là nhãn sinh TỰ ĐỘNG từ ĐỒNG THUẬN của nhiều nguồn đáng tin (ở đây: ClarAVy tổng hợp nhiều AV + sandbox Triage + Capa tĩnh) — độ tin cậy cao, đủ tốt để huấn luyện, nhưng KHÔNG được con người kiểm từng mẫu nên vẫn có thể lẫn sai sót. Vì vậy đồ án gọi rõ là silver và ghi vào phần giới hạn: model học nhãn silver, không phải chân lý tuyệt đối.

### **Chia tập (iterative stratification — cân bằng 6 nhãn, đã trừ 6 mẫu demo)**

| **Tập**                          | **Số mẫu** |
|----------------------------------|:----------:|
| **Train**                        | **6.556**  |
| **Validation**                   | **1.378**  |
| **Test**                         | **1.444**  |
| **Demo holdout (1 mẫu/hành vi)** |   **6**    |
| **TỔNG**                         | **9.384**  |

Phân bố 6 vai trò (multi-label): loader 3.393 · ransomware 2.941 · backdoor 2.771 · stealer 2.530 · banking 978 · worm 592.

## **2.2. Tiền xử lý & kênh ảnh**

Dùng CHÍNH XÁC cùng pipeline ảnh 3 kênh composite (grayscale + entropy + ASCII, width native 448 → resize 224, normalize per-channel bằng stat train riêng của tập behavior). Đầu ra là 6 nơ-ron sigmoid (multi-label), KHÔNG softmax — mỗi hành vi một xác suất độc lập, ngưỡng quyết định 0,5/nhãn; loss BCEWithLogitsLoss với pos_weight per-label để cân 6 nhãn lệch (~5,7:1).

## **2.3. Kết quả huấn luyện HÀNH VI (DenseNet121, seed 42)**

| **Chỉ số**                      | **Giá trị** |
|---------------------------------|:-----------:|
| **macro-F1**                    |  **0,838**  |
| **micro-F1**                    |  **0,822**  |
| **mAP**                         |  **0,904**  |
| **macro ROC-AUC**               |  **0,951**  |
| **subset-accuracy (khớp đủ 6)** |  **0,679**  |

*Bảng 2.1. Chỉ số tổng thể (test, 6 nhãn multi-label).*

- **macro-F1 là gì?** Tính F1 riêng cho TỪNG hành vi (dựa trên ngưỡng 0,5) rồi lấy TRUNG BÌNH CỘNG không trọng số của 6 F1 đó. Mỗi hành vi đóng góp ngang nhau bất kể số mẫu (support) nhiều hay ít → hành vi hiếm (vd worm, chỉ 89 mẫu) được tính công bằng như hành vi phổ biến (vd loader, 509 mẫu), không bị "nuốt" bởi lớp đông.
- **micro-F1 là gì?** Gộp TẤT CẢ dự đoán đúng/sai của cả 6 hành vi lại thành một bài toán nhị phân lớn (cộng dồn TP, FP, FN trên toàn bộ nhãn) rồi mới tính F1 MỘT LẦN trên tổng đó. Vì mỗi mẫu dương đóng góp một phiếu như nhau, micro-F1 bị chi phối bởi hành vi có nhiều mẫu (loader 509, ransomware 441, backdoor 415, stealer 379) — về bản chất nó xấp xỉ trung bình F1 CÓ TRỌNG SỐ theo support (tính từ Bảng 2.2 được 0,823, khớp với micro-F1 = 0,822).
- **macro-F1 > micro-F1 nói lên điều gì?** Ở đây macro-F1 (0,838) > micro-F1 (0,822) → model làm TỐT HƠN trên các hành vi HIẾM so với các hành vi PHỔ BIẾN. Cụ thể: worm chỉ có 89 mẫu nhưng F1 cao nhất (0,967) nên kéo macro-F1 lên mạnh, trong khi đóng góp rất ít vào micro-F1; ngược lại stealer (379 mẫu) và loader (509 mẫu) là hai hành vi đông mẫu nhưng F1 chỉ 0,754 và 0,804 nên ghì micro-F1 xuống. Nếu ngược lại (macro-F1 < micro-F1) thì đó là dấu hiệu điển hình của thất bại do mất cân bằng: model chạy theo lớp đông và bỏ rơi lớp hiếm. Khoảng cách ở đây nhỏ (0,016) và nghiêng về phía có lợi, cho thấy `pos_weight` per-label trong BCEWithLogitsLoss đã bù được phần lớn độ lệch ~5,7:1 giữa 6 nhãn — model không hy sinh lớp thiểu số để lấy điểm tổng.
- **mAP (mean Average Precision) là gì?** Với MỖI hành vi, xếp toàn bộ mẫu theo xác suất model dự đoán rồi tính Average Precision (AP) = diện tích dưới đường cong Precision–Recall — AP cao nghĩa là model xếp đúng các mẫu dương lên trên bất kể chọn ngưỡng nào. mAP là TRUNG BÌNH của 6 AP đó (một AP cho mỗi hành vi). Khác với F1 (phụ thuộc ngưỡng 0,5 cố định), mAP đánh giá chất lượng XẾP HẠNG độc lập với ngưỡng, nên rất hợp cho bài multi-label lệch lớp. mAP = 0,904 (thang 0–1) cho thấy khả năng phân biệt tốt trên cả 6 hành vi.

| **Hành vi**    | **Precision** | **Recall** |  **F1**   | **ROC-AUC** | **Support** |
|----------------|:-------------:|:----------:|:---------:|:-----------:|:-----------:|
| **worm**       |   **0,956**   | **0,978**  | **0,967** |  **0,995**  |   **89**    |
| **ransomware** |   **0,898**   | **0,880**  | **0,889** |  **0,968**  |   **441**   |
| **backdoor**   |   **0,800**   | **0,836**  | **0,817** |  **0,947**  |   **415**   |
| **loader**     |   **0,786**   | **0,823**  | **0,804** |  **0,929**  |   **509**   |
| **banking**    |   **0,776**   | **0,823**  | **0,799** |  **0,948**  |   **147**   |
| **stealer**    |   **0,718**   | **0,794**  | **0,754** |  **0,919**  |   **379**   |

*Bảng 2.2. Chi tiết từng hành vi. worm cao nhất (F1 0,967), stealer thấp nhất (0,754); mọi hành vi AUC ≥ 0,92.*

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image5.png" style="width:5.83333in;height:3.23958in" />

*Hình 2.1. F1 & ROC-AUC theo từng hành vi.*

**Nhận xét:** Model multi-label đạt macro-F1 0,838 và mAP 0,904 — ảnh byte tĩnh học được hành vi ở mức tốt. worm/ransomware dễ nhất (texture đặc trưng), stealer khó nhất (nhiễu, chồng lấn nhiều hành vi). Nhãn là silver nên cần nêu giới hạn về độ tin cậy.

# **PHẦN 3 — PHÂN LOẠI HỌ (16 LỚP)**

## **3.1. Thu thập dữ liệu**

Dùng phần MALWARE của labels_clean (đã kiểm chứng VirusTotal), gán họ theo Phương án B: tách RAT-collection thành các sub-family RAT thật (ngưỡng ≥150 mẫu) đặt ngang hàng họ figshare/Bazaar → 16 lớp. Chỉ giữ họ ≥150 mẫu; cap tối đa 1.000/lớp để giảm mất cân bằng.

Nguồn (giống Phần 1): figshare 6635642 + MalwareBazaar + Ultimate-RAT-Collection. Lý do chọn đã nêu ở mục 1.1; ở đây chỉ dùng phần malware đã làm sạch nhãn.

**Cơ sở tài liệu**

- **AVClass2 (Sebastián & Caballero 2020) —** chuẩn hóa hàng chục tên khác nhau của cùng một họ (alias) về MỘT nhãn thống nhất → cơ sở gộp alias (Heodo→Emotet, njrat→NjRat) khi dựng 16 lớp họ.

- **Dambra 2022 (Malware Classification) —** khi phân bố lớp mất cân bằng nặng, accuracy gây hiểu lầm, phải báo cáo macro-F1 → cơ sở đồ án chọn macro-F1 làm chỉ số chính cho phân loại họ (thô 29:1).

### **Chia tập (stratified per-family)**

| **Tập**        | **Số mẫu** |
|----------------|:----------:|
| **Train**      | **5.375**  |
| **Validation** | **1.147**  |
| **Test**       | **1.166**  |
| **TỔNG**       | **7.688**  |

### **16 lớp & số mẫu train (cap 1.000 / min 150)**

| **Họ**             | **Train** |       **Họ**        | **Train** |
|--------------------|:---------:|:-------------------:|:---------:|
| **Mediyes**        |  **700**  |      **NjRat**      |  **365**  |
| **Winwebsec**      |  **700**  |     **Locker**      |  **230**  |
| **Zbot**           |  **700**  | **EagleMonitorRat** |  **225**  |
| **XWorm**          |  **511**  |    **AsyncRAT**     |  **193**  |
| **LiberiumRat**    |  **488**  |     **Emotet**      |  **170**  |
| **Zeroaccess**     |  **482**  |      **DcRat**      |  **141**  |
| **Gh0stRat**       |  **129**  |    **Trickbot**     |  **122**  |
| **RedLineStealer** |  **112**  |     **LimeRat**     |  **107**  |

8 họ figshare/Bazaar + 8 sub-family RAT (XWorm, LiberiumRat, NjRat, EagleMonitorRat, AsyncRAT, DcRat, Gh0stRat, LimeRat). Gộp alias Heodo→Emotet, njrat(Bazaar)→NjRat.

## **3.2. Tiền xử lý & kênh ảnh**

Dùng CHÍNH XÁC cùng pipeline ảnh 3 kênh composite (grayscale k1 + entropy k2 + ASCII k3), width native 448 → resize 224, normalize per-channel bằng thống kê tập train riêng của bài phân loại họ. Đầu ra 16 nơ-ron softmax, ngưỡng quyết định = argmax; loss CrossEntropyLoss có class-weight (nghịch tần suất) do lớp mất cân bằng; chỉ số chính là macro-F1 (để lớp hiếm được tính ngang lớp đông).

## **3.3. Kết quả huấn luyện HỌ (3 model, 3 seed)**

| **Model**       | **Macro-F1** | **Accuracy** | **Top-3 Acc** | **Params** |
|-----------------|:------------:|:------------:|:-------------:|:----------:|
| **VGG16**       | **0,8941 ★** |  **0,9322**  |  **0,9714**   | **134,3M** |
| **DenseNet121** |  **0,8911**  |    0,9322    |    0,9683     |   6,96M    |
| **ResNet50**    |  **0,8822**  |  **0,9257**  |  **0,9680**   | **23,5M**  |

*Bảng 3.1. Phân loại họ — trung bình 3 seed. VGG16 nhỉnh nhất ~0,3 điểm F1 nhưng DenseNet121 gần bằng mà nhẹ & nhanh gấp đôi.*

**Nhận xét:** Cả 3 model đạt Macro-F1 ~0,88–0,89 và Top-3 ~0,97 trên 16 lớp mất cân bằng — kết quả tốt. Xét cả chi phí, DenseNet121 là lựa chọn cân bằng nhất (ngang VGG16 nhưng nhẹ hơn ~19×), đồng nhất với kết luận ở bài phát hiện.

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image6.png" style="width:6.25in;height:3.125in" />

*Hình 3.1. So sánh Macro-F1/Weighted-F1/Accuracy/Top-3 giữa 3 model (trung bình 3 seed).*

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image7.png" style="width:6.25in;height:3.57292in" />

*Hình 3.2. So sánh performance — DenseNet121 rẻ nhất rõ rệt.*

**Giải thích 6 chỉ số trong Hình 3.2** (tất cả là trung bình 3 seed, đo trên cùng một GPU RTX 4060 8GB, ảnh 224×224, batch size như nhau):

| **Chỉ số** | **Ý nghĩa** | **DenseNet121** | **ResNet50** | **VGG16** |
|---|---|:--:|:--:|:--:|
| **Thời gian/epoch (s)** | Thời gian chạy hết MỘT lượt toàn bộ tập train (gồm cả forward, backward, cập nhật trọng số) + đánh giá trên tập val. Phản ánh tốc độ huấn luyện thực tế. | **30,3** | **29,0** | **54,4** |
| **Tổng thời gian/run (phút)** | Tổng thời gian huấn luyện trọn một run, từ epoch 1 đến khi early-stopping dừng = *thời gian/epoch × số epoch*. Đây mới là chi phí thực để có một model hoàn chỉnh. | **10,8** | **13,0** | **23,3** |
| **Số epoch** | Số epoch model thực sự chạy trước khi early-stopping kích hoạt (val macro-F1 không cải thiện suốt `patience` = 8 epoch). Ít epoch ⇒ hội tụ nhanh. | **21,3** | **27,0** | **25,7** |
| **Peak GPU mem (MB)** | Đỉnh bộ nhớ VRAM chiếm dụng trong lúc train (`torch.cuda.max_memory_allocated`). Gồm trọng số + gradient + **feature map trung gian** giữ lại cho backward. Quyết định model có vừa GPU hay không. | **2.169,7** | **1.722,7** | **3.795,9** |
| **Params (M)** | Số tham số học được (triệu). Quyết định dung lượng file `.pt` khi lưu/triển khai và mức rủi ro overfit. | **6,96** | **23,51** | **134,27** |
| **GMACs** | Giga Multiply–Accumulate: số tỉ phép nhân–cộng để suy luận **một** ảnh 224×224 (1 MAC ≈ 2 FLOPs). Là chi phí tính toán **lý thuyết**, độc lập phần cứng — khác với thời gian thực đo ở trên. | **2,90** | **4,13** | **15,47** |

*Bảng 3.2. Định nghĩa 6 chỉ số chi phí trong Hình 3.2 (nguồn: `results/metrics/family_by_model.csv`).*

Ba điểm cần đọc chéo giữa các panel, nếu chỉ nhìn từng panel riêng sẽ hiểu sai:

- **Nhanh nhất mỗi epoch ≠ rẻ nhất cả run.** ResNet50 có thời gian/epoch thấp nhất (29,0s < 30,3s của DenseNet121) nhưng tổng thời gian lại CAO hơn (13,0 vs 10,8 phút), vì nó cần tới 27,0 epoch mới early-stop trong khi DenseNet121 chỉ cần 21,3. Phải nhân hai panel đầu với nhau mới ra chi phí thật.

- **Bộ nhớ KHÔNG tỉ lệ với số tham số.** ResNet50 nhiều tham số hơn DenseNet121 ~3,4× (23,51M vs 6,96M) nhưng lại tốn ÍT VRAM hơn (1.722,7 vs 2.169,7 MB). Lý do: DenseNet nối dày (*dense connectivity*) — mỗi tầng ghép (concat) đầu ra của TẤT CẢ tầng trước, nên phải giữ sống rất nhiều feature map trung gian cho backward. Với ảnh đầu vào lớn, phần bộ nhớ *kích hoạt* này mới là chi phối, không phải trọng số.

- **GMACs thấp KHÔNG tự động đồng nghĩa chạy nhanh.** DenseNet121 có GMACs thấp nhất (2,90, bằng ~70% ResNet50) nhưng thời gian/epoch lại nhỉnh hơn ResNet50. Nguyên nhân: các phép concat + convolution nhỏ rải rác của DenseNet tạo nhiều lượt truy cập bộ nhớ rời rạc, GPU khó song song hoá bằng các khối convolution lớn, đều đặn của ResNet. GMACs đo *khối lượng phép tính*, còn thời gian đo cả *hiệu suất tận dụng phần cứng*.

Lưu ý: ba chỉ số cuối (peak GPU mem, Params, GMACs) là **thuộc tính cố định của kiến trúc** nên độ lệch chuẩn giữa 3 seed xấp xỉ 0; chỉ ba chỉ số đầu (thời gian/epoch, tổng thời gian, số epoch) mới thực sự biến thiên theo seed — trong đó số epoch dao động mạnh nhất (ResNet50: 27,0 ± 11,0) do early-stopping nhạy với quỹ đạo huấn luyện của từng seed.

<img src="BAO_CAO_DATN_FULL_20260806_v2_media/media/image8.png" style="width:5.20833in;height:4.73958in" />

*Hình 3.3. Ma trận nhầm lẫn 16 lớp (DenseNet121) — nhầm chủ yếu giữa các sub-family RAT gần nhau.*

## **3.4. Tổng kết pipeline chung**

Cả ba bài toán dùng CHUNG một pipeline ảnh 3 kênh composite sinh từ chuỗi byte (grayscale + entropy-byte + tỉ lệ ASCII), width native 448 → resize 224, chuẩn hóa per-channel bằng thống kê tập train riêng của từng bài. Khác biệt chỉ ở đầu ra & ngưỡng: phát hiện = 2 lớp softmax (argmax); họ = 16 lớp softmax (argmax); hành vi = 6 nơ-ron sigmoid (ngưỡng 0,5 độc lập, multi-label). Nhờ dùng chung biểu diễn ảnh, ba model chạy nối tiếp trên cùng một file trong dashboard, kèm Grad-CAM cho từng model.
