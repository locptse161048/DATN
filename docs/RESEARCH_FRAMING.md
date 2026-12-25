# KHUNG NGHIÊN CỨU — Research Gap · Research Questions · Mục tiêu · Literature Review

> Đề tài: **Phát hiện mã độc bằng kỹ thuật học sâu dựa trên biểu diễn ảnh**
> (*Malware Detection using Image-based Deep Learning Techniques*)
> Tài liệu này soạn để đưa vào Chương 1 (Mở đầu) và Chương 2 (Tổng quan) của luận án.
> Nguồn trích dẫn chi tiết: `docs/RELATED_WORK.md` (trích dẫn nguyên văn từng paper) · `docs/SOTA_2026.md`.
>
> **Đây là bản DUY NHẤT về khung nghiên cứu.** Đã gộp toàn bộ nội dung của `RESEARCH_FRAMEWORK.md`
> (bản 2026-08-18) vào đây và xóa bản đó để tránh trùng lặp — bao gồm: các trích dẫn nguyên văn
> (Stamp 2025, Nataraj 2011, Nie 2024, Wightman 2021), định vị so với HIT4Mal, cơ sở chọn backbone
> ResNet50, bảng ánh xạ Gap → RQ → Mục tiêu → Kết quả (§5) và mục hạn chế hiệu lực (§6).

---

## 1. RESEARCH GAP — Khoảng trống nghiên cứu

Hướng "biểu diễn mã độc dưới dạng ảnh" đã có hơn một thập kỷ phát triển kể từ Nataraj et al. (2011),
và nhiều công trình báo cáo độ chính xác rất cao (thường >0,98). Tuy nhiên, khi rà soát có hệ thống,
đồ án nhận thấy **sáu khoảng trống** mà phần lớn các công trình hiện có chưa giải quyết trọn vẹn.

### Khoảng trống 1 — Bộ dữ liệu chuẩn không cho phép giải bài toán PHÁT HIỆN

Hai bộ dữ liệu được dùng nhiều nhất trong mảng này đều có giới hạn cấu trúc:

- **Malimg** chỉ chứa mã độc, **không có file lành tính** đi kèm → chỉ dùng được cho bài toán *phân loại họ*,
  không thể huấn luyện bộ *phát hiện* benign/malware.
- **Microsoft BIG2015** đã **cắt bỏ phần header** của file trước khi công bố — trong khi header PE
  (bảng import, section, timestamp, entry point) chứa rất nhiều dấu hiệu phân biệt — và cũng **không có file sạch**.

Hệ quả: đa số công trình ảnh-mã-độc thực chất đang giải bài toán **phân loại họ trong tập đóng**,
rồi được diễn giải như thể đã giải quyết bài toán *phát hiện*. **Khoảng trống:** cần một bộ dữ liệu
**PE thô nguyên vẹn header**, có **cả benign lẫn malware**, và benign phải **đa dạng nguồn**.

### Khoảng trống 2 — Ba kênh màu bị lãng phí, hoặc ghép kênh không đồng nhất ngữ nghĩa

Các mô hình CNN tiền huấn luyện trên ImageNet nhận đầu vào 3 kênh. Thực tiễn hiện nay chia hai nhánh:

- Phần lớn công trình dùng **ảnh xám 1 kênh rồi nhân bản ba lần** (gray×3) chỉ để khớp `in_chans=3` —
  hai kênh còn lại **không mang thêm bất kỳ thông tin nào**.
- Một số công trình có ghép thêm kênh (entropy, bigram, Hilbert curve, Markov), nhưng các kênh
  **không cùng một hệ quy chiếu**: ví dụ entropy thường được tính bằng **cửa sổ 2D trên ảnh đã dựng**,
  khiến các byte **cách nhau đúng bằng chiều rộng ảnh** bị trộn vào cùng một cửa sổ — điều này
  **không có ý nghĩa vật lý** đối với một chuỗi byte tuần tự.

Chính khảo sát của nhóm Stamp (2025) nhận xét nguyên văn:

> *"The malware-to-image conversion strategies found in the literature often appear to be ad hoc."*

**Khoảng trống:** chưa có nghiên cứu nào tách bạch và **kiểm chứng bằng thực nghiệm** rằng
ba kênh **cùng sinh từ chuỗi byte, căn chỉnh không gian trùng khớp** thì tốt hơn hẳn ảnh xám —
đồng thời chứng minh **nhân bản kênh không đem lại lợi ích gì**.

### Khoảng trống 3 — Chiều rộng ảnh và độ phân giải được chọn tùy tiện

Chiều rộng ảnh (`width`) quyết định toàn bộ texture của ảnh byte, nhưng cách chọn hiện nay rất thiếu nhất quán:
Nataraj (2011) dùng **bảng tra theo kích thước file** dựa trên "empirical observations", Chaganti (2022)
chọn 512 **"vì là quy ước"**, số khác lấy `sqrt(file_size)`. **Không công trình nào biện minh con số của
mình bằng khảo sát dữ liệu.** Nie (2024) chỉ đích danh đây là siêu tham số:

> *"the alignment method for image width emerges as a new hyperparameter"*

Tương tự, độ phân giải đầu vào thường mặc định 224² theo thói quen ImageNet mà **không kiểm chứng**
liệu độ phân giải cao hơn có đáng với chi phí tính toán tăng theo bình phương hay không.

**Khoảng trống:** thiếu một **thí nghiệm hợp nhất** khảo sát **đồng thời** hai trục *cấu hình kênh* ×
*độ phân giải* trên **cùng một tập dữ liệu**, có **kiểm định thống kê**, kèm phân tích **đánh đổi
độ chính xác – chi phí**.

### Khoảng trống 4 — Đánh giá thiếu chặt chẽ về phương pháp luận

Pendlebury et al. (TESSERACT, USENIX 2019) và Arp et al. (USENIX 2022) đã cảnh báo rằng nhiều kết quả
F1 ≈ 0,99 trong học máy an ninh là **ảo**, do thiên lệch không gian/thời gian, rò rỉ dữ liệu và
**thiên lệch theo nguồn** (*sampling bias*). Trong khi đó, thực tiễn phổ biến của mảng ảnh-mã-độc là:
báo cáo kết quả từ **một lần chạy duy nhất**, không nêu độ lệch chuẩn, **không kiểm định thống kê**,
và **không kiểm tra** xem mô hình có đang học "nguồn dữ liệu" thay vì "tính độc hại" hay không.

**Khoảng trống:** cần quy trình đánh giá **đa seed + kiểm định thống kê**, chia tập **chống rò rỉ**
(khử trùng lặp SHA-256, biến thể/họ không vắt qua train/test), và **đo trực tiếp mức thiên lệch nguồn**.

### Khoảng trống 5 — Chất lượng nhãn được mặc nhiên tin tưởng

Hầu hết công trình lấy nhãn kèm theo bộ dữ liệu làm chân lý. Nhưng Zhu et al. (USENIX 2020) chứng minh
nhãn của các engine diệt virus **thay đổi theo thời gian**, còn nhãn suy từ **tên thư mục** (rất phổ biến
với các kho RAT/builder) có thể sai nghiêm trọng — nhiều file trong kho mã độc thực chất chỉ là
**thành phần lành tính** (thư viện, trình cài đặt) đi kèm.

**Khoảng trống:** thiếu bước **kiểm chứng và làm sạch nhãn trên toàn bộ dữ liệu**, cùng với việc
**báo cáo trung thực** kết quả *trước* và *sau* khi làm sạch.

### Khoảng trống 6 — Giả định tập đóng: mô hình không biết nói "tôi không biết"

Các bộ phân loại họ dùng softmax luôn ép mẫu vào một trong các lớp đã học. Khi gặp **họ mã độc mới**
(vốn xuất hiện liên tục trong thực tế), mô hình vẫn đưa ra một nhãn **sai nhưng với độ tin cậy cao**.
Đây là bài toán **Open-Set Recognition**; trong lĩnh vực mã độc gọi là **MOSR**, và vẫn còn ít được
tích hợp vào các hệ thống ảnh-mã-độc.

**Khoảng trống:** chưa có nhiều nghiên cứu kiểm chứng khả năng **từ chối họ lạ** ngay trên
**bộ đặc trưng ảnh byte** đã huấn luyện, mà không cần huấn luyện lại mô hình.

---

## 2. RESEARCH QUESTIONS — Câu hỏi nghiên cứu

**Câu hỏi tổng quát (RQ0).**
> Liệu có thể phát hiện mã độc một cách hiệu quả và đáng tin cậy bằng cách **chỉ đọc chuỗi byte**
> của tệp PE thô, biểu diễn thành ảnh nhiều kênh và học bằng mạng nơ-ron tích chập —
> **không cần dịch ngược (disassembly) và không cần thực thi tệp (phân tích động)**?

Từ RQ0, đồ án tách thành bốn câu hỏi cụ thể, mỗi câu ứng với một khoảng trống đã nêu:

**RQ1 — Về biểu diễn kênh ảnh** *(Khoảng trống 2)*
> Ảnh composite ba kênh với **cả ba kênh cùng sinh từ chuỗi byte** (grayscale, entropy theo cửa sổ byte,
> tỉ lệ ký tự ASCII in được) có mang lại độ chính xác **cao hơn có ý nghĩa** so với ảnh xám một kênh không?
> Và việc **nhân bản kênh** (gray×3) có đóng góp thông tin thực sự nào không?

**RQ2 — Về chiều rộng và độ phân giải** *(Khoảng trống 3)*
> Chiều rộng ảnh native và độ phân giải đầu vào ảnh hưởng thế nào tới độ chính xác và chi phí tính toán?
> Tồn tại hay không một **điểm cân bằng** giữa độ chính xác và chi phí, và điểm đó có **ổn định về mặt
> thống kê** qua nhiều lần chạy không?

**RQ3 — Về độ tin cậy của kết quả** *(Khoảng trống 4 & 5)*
> Sau khi áp dụng quy trình đánh giá chặt chẽ (chia tập chống rò rỉ, đa seed, kiểm định thống kê,
> kiểm chứng nhãn toàn bộ dữ liệu), kết quả thay đổi ra sao so với khi đánh giá theo cách thông thường?
> Mô hình có đang học **đặc trưng của nguồn dữ liệu** thay vì **tính độc hại** hay không?

**RQ4 — Về khả năng mở rộng và giới hạn** *(Khoảng trống 1 & 6)*
> Cùng một biểu diễn ảnh byte có thể mở rộng sang **phân loại họ** (đơn nhãn) và **phân loại hành vi**
> (đa nhãn) đến mức nào? Và khi gặp một **họ mã độc chưa từng thấy**, hệ thống có thể **nhận biết đó là
> mẫu lạ** thay vì gán bừa vào một họ đã biết hay không?

---

## 3. MỤC TIÊU NGHIÊN CỨU

### 3.1. Mục tiêu tổng quát

Xây dựng và đánh giá một cách có hệ thống một **hệ thống phát hiện mã độc dựa trên biểu diễn ảnh của
chuỗi byte tệp PE**, sử dụng học sâu, đạt độ chính xác cao trong khi vẫn bảo đảm **tính chặt chẽ về
phương pháp luận** và **trung thực về giới hạn** — thay vì chỉ theo đuổi một con số độ chính xác đẹp.

### 3.2. Mục tiêu cụ thể

**MT1 — Xây dựng bộ dữ liệu và quy trình biểu diễn ảnh.**
Thu thập tệp PE thô **nguyên vẹn header** từ nhiều nguồn, trong đó **benign được lấy từ nhiều nguồn khác
nhau** để chống thiên lệch nguồn; xây dựng pipeline chuyển chuỗi byte thành **ảnh 3 kênh composite**
với cả ba kênh cùng sinh từ chuỗi byte và **căn chỉnh không gian trùng khớp**.
*(Trả lời một phần RQ1; khắc phục Khoảng trống 1, 2)*

**MT2 — Kiểm chứng đóng góp của từng kênh và của độ phân giải.**
Thiết kế **một thí nghiệm hợp nhất** dạng lưới **5 cấu hình kênh × 3 độ phân giải**, chạy trên **cùng một
tập dữ liệu**, mỗi ô **≥ 3 seed**, báo cáo **mean ± std** kèm **kiểm định thống kê**; bổ sung thí nghiệm
so sánh **chiều rộng native** để chốt tham số.
*(Trả lời RQ1 và RQ2; khắc phục Khoảng trống 2, 3)*

**MT3 — Huấn luyện và so sánh nhiều kiến trúc cho bài toán phát hiện nhị phân.**
So sánh ít nhất ba kiến trúc CNN kinh điển trên cùng điều kiện, báo cáo đầy đủ
Accuracy / Precision / Recall / F1 / ROC-AUC và ma trận nhầm lẫn, **kèm phân tích chi phí tính toán**
để đưa ra khuyến nghị triển khai thực tế.
*(Trả lời RQ0; phục vụ RQ2)*

**MT4 — Bảo đảm độ tin cậy của kết quả.**
Áp dụng chia tập **chống rò rỉ**; **kiểm chứng và làm sạch nhãn trên 100% dữ liệu** bằng nguồn độc lập;
**huấn luyện lại toàn bộ** trên nhãn sạch và **báo cáo song song** kết quả trước/sau; **đo trực tiếp**
mức độ thiên lệch theo nguồn dữ liệu và ghi nhận như một hạn chế nếu còn tồn tại.
*(Trả lời RQ3; khắc phục Khoảng trống 4, 5)*

**MT5 — Mở rộng sang phân loại họ và phân loại hành vi.**
Tái sử dụng **cùng một biểu diễn ảnh** cho hai bài toán mở rộng: **phân loại họ đơn nhãn** và
**phân loại hành vi đa nhãn**, nhằm kiểm chứng tính tổng quát của biểu diễn đề xuất.
*(Trả lời một phần RQ4)*

**MT6 — Khảo sát giới hạn tập đóng và khả năng nhận biết họ lạ.**
Đánh giá khả năng **từ chối mẫu thuộc họ chưa từng thấy** bằng cách khai thác **không gian đặc trưng**
của mô hình đã huấn luyện, so sánh với đường cơ sở dựa trên ngưỡng softmax.
*(Trả lời phần còn lại của RQ4; khắc phục Khoảng trống 6)*

**MT7 — Xây dựng hệ thống demo và trực quan hóa quyết định.**
Tích hợp các mô hình vào một **dashboard** chạy nối tiếp trên cùng một tệp, kèm **Grad-CAM** để trực quan
hóa vùng byte mà mô hình dựa vào, và **hiệu chỉnh độ tin cậy** để phần trăm hiển thị phản ánh đúng độ
chính xác thực tế.

---

## 4. LITERATURE REVIEW — Tổng quan tài liệu

Phần này tổng hợp theo **năm chủ đề**, mỗi chủ đề nêu *hiện trạng nghiên cứu → hạn chế còn lại →
đề tài kế thừa và bổ sung điều gì*. Danh mục đầy đủ kèm liên kết: `docs/RELATED_WORK.md`.

### 4.1. Nền tảng: biểu diễn chuỗi byte thành ảnh

**Nataraj et al. (2011, VizSec)** là công trình khai sinh hướng nghiên cứu này: đọc byte của tệp nhị phân,
mỗi byte thành một điểm ảnh xám, rồi phân loại bằng đặc trưng texture GIST + k-NN, đạt ~98% trên 25 họ.
Quan sát then chốt của công trình — cũng chính là **giả thuyết nền của đồ án** — được phát biểu nguyên văn:

> *"images belonging to the same family appear very similar in layout and texture"*

Tức các họ mã độc khác nhau tạo ra **texture ảnh phân biệt được**, do các đoạn mã, dữ liệu, tài nguyên và
vùng nén/mã hóa có phân bố byte khác nhau. Đồ án **mở rộng giả thuyết này từ phân loại họ sang phát hiện**.
Công trình cũng đề xuất **bảng tra chiều rộng theo kích thước tệp**, quy ước được kế thừa rộng rãi
nhưng về sau bị đặt dấu hỏi.

Về hiện trạng, SOTA 2024–2026 đã dịch chuyển sang ViT/ConvNeXt/hybrid với độ chính xác **bão hòa >99%**
trên Malimg/BIG2015 (GCViT 99,46%; DSPFOA 99,76% — xem `docs/SOTA_2026.md`), khiến trọng tâm nghiên cứu
chuyển sang **khả năng giải thích, robustness và tổng quát hóa** thay vì đua thêm điểm phần trăm.
Survey **Aghakhani et al. (2025)** hệ thống hóa toàn bộ pipeline và chỉ ra đúng các khoảng trống về
chuẩn hóa sinh ảnh và thiếu benchmark cho bài toán phát hiện.

Các khảo sát gần đây (**survey 2025** về trực quan hóa trong phát hiện mã độc) cho thấy hướng này đã
chuyển từ đặc trưng thủ công sang **học sâu đầu-cuối**, nhưng đồng thời chỉ ra sự **phân mảnh về quy ước
tiền xử lý** khiến các kết quả khó so sánh trực tiếp với nhau.

Song song, **MalConv (Raff et al., 2018)** chứng minh có thể học trực tiếp từ **toàn bộ chuỗi byte** bằng
mạng 1D mà không cần trích xuất đặc trưng thủ công, còn **EMBER (Anderson & Roth, 2018)** chuẩn hóa bộ
đặc trưng tĩnh cho PE — trong đó có cả đặc trưng về **chuỗi ký tự in được**, một tín hiệu mà đồ án
đưa vào làm kênh ảnh thứ ba.

> **Đề tài kế thừa:** quy ước byte → điểm ảnh, giữ **toàn bộ header**.
> **Đề tài bổ sung:** thay bảng tra chiều rộng bằng **chiều rộng cố định chọn qua EDA**, và mở rộng từ
> ảnh xám một kênh sang **ảnh composite ba kênh**.

### 4.2. Từ một kênh đến nhiều kênh: entropy và chuỗi ký tự in được

**Lyda & Hamrock (2007)** là cơ sở lý thuyết kinh điển: **entropy cao báo hiệu vùng bị nén hoặc mã hóa** —
dấu hiệu đặc trưng của mã độc đóng gói (*packed*). **Gibert et al. (2018)** và **MalFCS (Xiao et al., 2020)**
cho thấy chỉ riêng biểu diễn entropy kết hợp CNN đã đạt độ chính xác ~0,99, xác nhận entropy là tín hiệu
**giàu thông tin và bổ sung** cho texture byte thô.

Ở hướng khác, **Otsubo et al. (2022)** chứng minh phương pháp chỉ dựa trên **ký tự in được (printable
characters)** vẫn phát hiện tệp PE độc hại rất tốt, còn **Wojnowicz et al. (2016)** kết hợp phân rã wavelet
của entropy phần mềm để lộ ra "triệu chứng" của mã độc. **HIT4Mal (Vu et al., 2020)** đi xa hơn khi ghép
nhiều phép biến đổi thành ảnh nhiều kênh.

Tuy vậy, **hạn chế chung** là các kênh thường **không đồng nhất về hệ quy chiếu**: entropy hay được tính
trên **cửa sổ 2D của ảnh đã dựng**, làm trộn lẫn các byte vốn cách xa nhau trong tệp; hoặc các kênh
được ghép từ những phép biến đổi có bản chất khác nhau, khiến đóng góp của từng kênh khó bóc tách.
Nhiều công trình cũng chỉ **nhân bản ảnh xám** cho đủ ba kênh, một lựa chọn tiện lợi nhưng
**về nguyên tắc không thêm thông tin**.

**Tiền lệ trực tiếp nhất — HIT4Mal (Vu et al., 2020).** Đây là công trình gần đồ án nhất: ghép ảnh màu
từ **entropy + lớp ký tự (character class)**, đạt **93,01%** trên bài toán *phát hiện* — thắng mọi cách
mã hóa đơn kênh. Ngoài ra **Mimura (2022)** cho thấy chỉ riêng **printable characters** đã đạt
**F1 = 0,981** trên 800.000 mẫu, xác nhận đây là tín hiệu mạnh chứ không phải phụ trợ.

**Định vị đồ án so với HIT4Mal — bốn khác biệt có chủ đích:**

1. **Giữ layout tuyến tính row-major** thay vì đường cong Hilbert → bảo toàn tương ứng **pixel ↔ offset**
   trong tệp, nhờ đó Grad-CAM chỉ được đúng **vùng byte** nào ảnh hưởng tới quyết định.
2. **Tỉ lệ ASCII liên tục** (0–1) thay vì phân lớp ký tự rời rạc → giữ được mức độ, không mất thông tin
   khi lượng tử hóa.
3. **Cả ba kênh căn chỉnh không gian từ cùng một chuỗi byte**, cùng kích thước H×W.
4. **Có ablation hệ thống từng kênh kèm đối chứng `gray×3`** — điều chưa công trình nào làm.

> **Đề tài kế thừa:** entropy và tỉ lệ ASCII là hai tín hiệu bổ sung có cơ sở lý thuyết vững.
> **Đề tài bổ sung:** cả ba kênh **cùng tính trên chuỗi byte một chiều** (entropy theo **cửa sổ byte liên
> tiếp 256B**, không phải cửa sổ 2D), **căn chỉnh không gian trùng khớp**, và **kiểm chứng bằng lưới
> ablation** có đối chứng `gray×3` để chứng minh lợi ích đến từ **thông tin thật**, không phải từ việc
> có đủ ba kênh.

### 4.3. Chiều rộng ảnh, độ phân giải và đánh đổi chi phí

**Chaganti et al. (2022, JISA)** so sánh trực tiếp và kết luận **chiều rộng cố định (512)** cho kết quả
tốt hơn chiều rộng phụ thuộc kích thước tệp, với lý giải thuyết phục: chiều rộng cố định giúp **cùng một
mẫu byte tạo ra cùng một texture** giữa các mẫu, nhờ đó CNN học được đặc trưng nhất quán. **Nie (2024)**
định vị chiều rộng là **siêu tham số cần thực nghiệm**, và cho thấy chiều rộng lớn (1024) cho log-loss
tốt hơn cả bảng tra Nataraj lẫn cách lấy căn bậc hai kích thước tệp.

Về độ phân giải, **Rukundo (2021)** chỉ ra quan hệ giữa độ chính xác và kích thước ảnh là **phi tuyến** —
tăng quá mức thì độ chính xác đi ngang rồi giảm — trong khi **Peters & Farhat (2023)** nhấn mạnh
**resize là phép biến đổi mất mát**, nên nên giữ ảnh gốc lớn và chỉ thu nhỏ khi cần.

**Hạn chế còn lại:** các khảo sát này **tách rời hai trục** (kênh và độ phân giải), và thường **không kiểm
định thống kê**, nên khó biết chênh lệch quan sát được là thật hay chỉ là nhiễu giữa các lần chạy.

> **Đề tài bổ sung:** **một lưới hợp nhất 5×3** chạy trên **đúng cùng một tập dữ liệu**, mỗi ô ≥3 seed,
> kèm **paired t-test theo seed** và bảng **độ chính xác – chi phí**; cùng một thí nghiệm riêng so sánh
> **chiều rộng native 224 / 448 / 512** để chốt tham số có căn cứ.

### 4.4. Phương pháp luận đánh giá và chất lượng nhãn

Đây là nhóm tài liệu định hình **cách làm** của đồ án nhiều hơn là cách *xây mô hình*.

**TESSERACT (Pendlebury et al., USENIX 2019)** chứng minh nhiều kết quả F1 ≈ 0,99 trong phát hiện mã độc
là **ảo**, do thiên lệch không gian (tỉ lệ lớp không thực tế) và thời gian (huấn luyện trên mẫu mới, kiểm
thử trên mẫu cũ). **Arp et al. (USENIX 2022, Distinguished Paper)** hệ thống hóa các lỗi thường gặp trong
học máy an ninh, trong đó **sampling bias** và **rò rỉ dữ liệu** là hai lỗi trực tiếp đe dọa tính hợp lệ
của bài toán này: nếu benign chỉ đến từ một nguồn còn malware từ nguồn khác, mô hình rất dễ học
**"nguồn dữ liệu"** thay vì **"tính độc hại"**.

Về nhãn, **AVClass2 (Sebastián & Caballero, 2020)** cung cấp công cụ chuẩn hóa nhãn đa-engine về một họ
thống nhất, còn **Zhu et al. (USENIX 2020)** đo lường **động lực học của nhãn** và cho thấy nhãn AV
**thay đổi theo thời gian**, đồng thời đề xuất gộp theo **ngưỡng số engine** để có nhãn ổn định.
**Dambra et al. (2022)** cảnh báo rằng đánh giá trên tập cân bằng nhân tạo cho kết quả **lạc quan hơn**
triển khai thực, và khuyến nghị dùng chỉ số phù hợp với dữ liệu mất cân bằng.

Về phương sai thực nghiệm, **Bouthillier et al. (2021, MLSys)** chứng minh phương sai từ seed, khởi tạo
và lấy mẫu đủ lớn để **đảo ngược kết luận so sánh giữa các mô hình** — do đó bắt buộc phải chạy nhiều
seed và kiểm định thống kê thay vì kết luận từ một lần chạy.

> **Đề tài áp dụng:** khử trùng lặp SHA-256 và **chia tập chống rò rỉ**; **benign đa nguồn** kèm
> **đo trực tiếp thiên lệch nguồn**; **kiểm chứng nhãn 100% dữ liệu** bằng nguồn độc lập rồi **huấn luyện
> lại toàn bộ** trên nhãn sạch; **≥3 seed + paired t-test** cho mọi so sánh; ưu tiên **ROC-AUC** và
> **macro-F1** khi lớp mất cân bằng.

### 4.5. Kiến trúc mô hình, khả năng giải thích và nhận dạng tập mở

Về kiến trúc, ba mạng **VGG16 (2014)**, **ResNet50 (2016)** và **DenseNet121 (2017)** là những backbone
được dùng phổ biến nhất trong văn liệu ảnh-mã-độc, đại diện cho ba triết lý thiết kế khác nhau
(xếp chồng sâu, kết nối tắt residual, tái dùng đặc trưng). **IMCEC (Vasan et al., 2020)** và
**El-Shafai et al. (2021)** — so sánh 6 CNN tiền huấn luyện trên Malimg — xác nhận **học chuyển giao từ
ImageNet** hoạt động tốt trên ảnh mã độc dù miền dữ liệu khác xa ảnh tự nhiên. **ConvNeXt (Liu et al., 2022)**
đại diện cho thế hệ CNN hiện đại được thiết kế lại theo tinh thần Transformer.

**Vì sao ResNet50 làm backbone cho lưới ablation** (không phải VGG16 hay DenseNet121): (a) là baseline
**"gold-standard"** của cộng đồng thị giác máy tính — Wightman et al. (2021), *"ResNet strikes back"*;
(b) đúng backbone mà các ablation gần nhất trong mảng ảnh-mã-độc sử dụng (Nie 2024; IMCEC — Vasan 2020;
MalFCS — Xiao 2020) nên kết quả **đối chiếu trực tiếp được** với văn liệu; (c) cân bằng hiệu năng/tài nguyên
tốt nhất trong họ ResNet (Nie 2024 §4.3), chạy được ô 448² trên GPU 8GB — trong khi DenseNet tiêu tốn
nhiều bộ nhớ activation do cơ chế nối chuỗi.

Về khả năng giải thích, **Grad-CAM (Selvaraju et al., 2017)** và biến thể **HiResCAM** cho phép trực quan
hóa vùng đầu vào ảnh hưởng nhiều nhất đến quyết định — trong ngữ cảnh ảnh byte, điều này giúp
đối chiếu vùng "nóng" với cấu trúc thật của tệp PE (header, section code, tài nguyên, vùng packed).

Về **tập mở**, **OpenMax (Bendale & Boult, 2016)** thay softmax bằng hiệu chỉnh dựa trên lý thuyết cực trị
để bổ sung một "ô" cho lớp unknown, đồng thời chỉ rõ **đặt ngưỡng trên softmax là chưa đủ** vì mạng sâu
**quá tự tin** với đầu vào lạ. Trong lĩnh vực an ninh, **CADE (USENIX Security 2021)** học một **hàm khoảng
cách** bằng contrastive learning để phát hiện và **giải thích** mẫu trôi (họ chưa từng thấy), còn
**Transcend/Transcendent** dùng **conformal evaluation** để từ chối mẫu không phù hợp với dữ liệu huấn luyện.
Các hướng few-shot đa prototype nhắm tới nhận diện họ mới với rất ít mẫu.

> **Đề tài kế thừa:** học chuyển giao ImageNet, bộ ba backbone kinh điển, Grad-CAM cho phần giải thích.
> **Đề tài bổ sung:** kiểm chứng khả năng **từ chối họ lạ ngay trên không gian đặc trưng** của mô hình
> đã huấn luyện (không huấn luyện lại), sử dụng **các họ bị loại khỏi tập huấn luyện làm tập "unknown" thật**
> — cách đánh giá **held-out families** đúng chuẩn của văn liệu.

### 4.6. Tổng kết khoảng trống và định vị đóng góp

| Chủ đề | Hiện trạng văn liệu | Hạn chế còn lại | Đóng góp của đồ án |
|---|---|---|---|
| Dữ liệu | Malimg / BIG2015 thống trị | Không có benign hoặc mất header | PE thô nguyên header, benign **đa nguồn** |
| Kênh ảnh | Chủ yếu ảnh xám hoặc `gray×3` | Kênh không đồng nhất ngữ nghĩa | 3 kênh **cùng từ chuỗi byte**, có ablation đối chứng |
| Kích thước ảnh | Chọn theo thói quen hoặc bảng tra | Hai trục khảo sát tách rời, thiếu kiểm định | **Lưới hợp nhất 5×3** + kiểm định thống kê |
| Đánh giá | Thường một lần chạy | Không đo thiên lệch nguồn | Đa seed + t-test + **đo bias nguồn** |
| Nhãn | Tin tưởng nhãn có sẵn | Nhãn AV trôi, nhãn thư mục sai | **Kiểm chứng & làm sạch 100%**, báo cáo trước/sau |
| Tập đóng | Softmax bắt buộc chọn một lớp | Không từ chối được họ lạ | **Open-set** trên embedding, đánh giá held-out families |

---

---

## 5. SƠ ĐỒ LIÊN KẾT — Gap → RQ → Mục tiêu → Kết quả đạt được

| Khoảng trống | RQ | Mục tiêu | Kết quả (2026-08) |
|---|---|---|---|
| G2 — sinh ảnh tùy nghi, kênh nhân bản | RQ1 | MT1, MT2 | `full` > `+entropy`/`+ascii` > `gray1` ≈ `gray×3` → composite thêm **thông tin thật**, nhân bản thì không |
| G3 — độ phân giải vs chi phí | RQ2 | MT2 | 13/15 cặp tương đương trong nhiễu; riêng `full`/`+entropy` thì 448² nhỉnh hơn 224² **có ý nghĩa** (p<0,02) → kết luận kèm giới hạn. Width 448 > 512 (p=0,0387) |
| G1 — phát hiện trên PE thô | RQ0, RQ3 | MT1, MT3 | F1 0,974–0,982; ROC-AUC >0,994; DenseNet121 hiệu quả nhất (chính xác nhất + rẻ nhất) |
| G4, G5 — phương pháp luận & nhãn | RQ3 | MT4 | Kiểm chứng nhãn 100% (21% nhãn RAT sai); train lại toàn bộ; **bias nguồn RAT Δacc −6…−12,5% vẫn tồn tại** — ghi nhận là giới hạn thật |
| G1, G6 — mở rộng & tập mở | RQ4 | MT5, MT6 | Họ 16 lớp macro-F1 ~0,88–0,89; hành vi macro-F1 0,838 / mAP 0,904; open-set `maha` AUROC 0,894, giảm **3,4×** báo động giả so với ngưỡng softmax |

## 6. HẠN CHẾ VỀ HIỆU LỰC (threats to validity)

Cần nêu minh bạch trong luận án:

- **Thiên lệch nguồn RAT** vẫn tồn tại sau khi làm sạch nhãn (Δacc −6% đến −12,5%, nhất quán mọi
  model/seed) — hạn chế thật của đặc trưng ảnh byte.
- **Cap chiều cao ảnh:** 419 mẫu có kích thước >3,5 MB bị thu nhỏ chiều cao trước khi tính kênh 2 và 3
  → với nhóm này, entropy và tỉ lệ ASCII được tính trên dữ liệu **đã downsample**, không phải byte gốc.
- **Phạm vi:** chỉ **phân tích tĩnh** trên **PE Windows**; không bao phủ ELF/Mach-O, script, tài liệu
  nhúng macro, và không phát hiện được hành vi chỉ bộc lộ khi thực thi.
- **Nhãn hành vi là silver-standard** (đồng thuận AV/sandbox), không phải chân lý do người xác minh.
- **Không đánh giá theo trục thời gian** → chưa đo được *concept drift*.
- **F1 nội bộ không phải hiệu năng thực tế:** kiểm chứng trên nguồn ngoài cho thấy Recall tụt 14 điểm
  (`docs/EXPERIMENT_BASELINE.md`).

---

> **Ghi chú sử dụng:** phần 1–3 dùng cho **Chương 1 (Mở đầu)**; phần 4 dùng cho **Chương 2 (Tổng quan
> nghiên cứu liên quan)**; phần 5–6 dùng cho phần **kết luận và bàn luận hạn chế**. Khi đưa vào luận án cần bổ sung số hiệu trích dẫn theo định dạng nhà trường
> yêu cầu — thông tin đầy đủ (tác giả, năm, venue, DOI/arXiv) đã có sẵn trong `docs/RELATED_WORK.md`.
