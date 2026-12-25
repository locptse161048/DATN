# SCRIPT THUYẾT TRÌNH BẢO VỆ KHÓA LUẬN

**Đề tài:** Malware Detection using Image-based Deep Learning Techniques
**Mã nhóm:** GSU26IA09 / SU26IA09 · **GVHD:** Thầy Trần Văn Ninh
**Số slide:** 46 · **Thời lượng mục tiêu:** 15–20 phút

---

## 0. BẢNG PHÂN BỔ THỜI GIAN

| Khối | Slide | Nội dung | Thời gian |
|---|---|---|---|
| A | 1–4 | Mở đầu, vấn đề, research gap | ~1 phút 40 |
| B | 5–13 | Literature review, CNN, 3 model, đề xuất, scope | ~3 phút 30 |
| C | 14–17 | Workflow 4 giai đoạn | ~1 phút 20 |
| D | 18–28 | **PHẦN 1 — Detection** (dữ liệu, 3 kênh, ablation, kết quả) | ~5 phút 30 |
| E | 29–35 | **PHẦN 2 — Behavior** (multi-label) | ~2 phút 20 |
| F | 36–39 | **PHẦN 3 — Family** (16 lớp) | ~1 phút 30 |
| G | 40–44 | Demo prototype | ~2 phút |
| H | 45–46 | Tổng kết & cảm ơn | ~40 giây |

> **Quy ước ký hiệu trong file này**
> 🎤 = lời nói ra miệng (đọc/nói phần này)
> 💡 = ghi chú cho người trình bày (KHÔNG đọc)
> ⏱ = thời lượng gợi ý

---

# PHẦN A — SCRIPT TỪNG SLIDE

## SLIDE 1 — Trang bìa
⏱ 20 giây

🎤 "Kính chào thầy cô trong hội đồng. Em xin phép được thay mặt nhóm SU26IA09 trình bày khóa luận tốt nghiệp với đề tài **Phát hiện mã độc bằng kỹ thuật Deep Learning dựa trên ảnh** — Malware Detection using Image-based Deep Learning Techniques, dưới sự hướng dẫn của thầy Trần Văn Ninh."

💡 Đứng thẳng, nhìn hội đồng, đừng nhìn slide. Câu này học thuộc.

---

## SLIDE 2 — Meet our team
⏱ 15 giây

🎤 "Nhóm em gồm 5 thành viên: Phạm Tuấn Lộc, Ngô Trần Anh Quân, Ngô Gia Huy, Võ Thị Thanh Ngân và Phạm Ngọc Minh Tâm."

💡 Đọc nhanh, không dừng lâu ở slide này.

---

## SLIDE 3 — Problem statement & Objectives
⏱ 40 giây

🎤 "Về bài toán. Phát hiện mã độc dựa trên ảnh là hướng nghiên cứu rất triển vọng, nhưng khi đưa vào môi trường an ninh mạng thực tế thì vẫn còn nhiều vấn đề chưa được giải quyết.

Mục tiêu của nhóm là xây dựng và **đánh giá một cách nghiêm ngặt** một pipeline end-to-end: đọc file PE của Windows dưới dạng byte thô, chuyển thành ảnh composite 3 kênh, rồi đưa vào CNN. Điểm nhấn ở đây không phải là 'chạy ra con số cao', mà là **mọi kết luận đều phải được kiểm chứng** bằng ablation có kiểm soát, bằng nhiều random seed, và bằng kiểm định thống kê."

💡 Nhấn mạnh cụm "được kiểm chứng" — đây là điểm mạnh nhất của đồ án, và cũng là thứ hội đồng đánh giá cao nhất.

---

## SLIDE 4 — Research Gap
⏱ 45 giây

🎤 "Nhóm xác định ba khoảng trống nghiên cứu.

**Gap 1** — chưa có một benchmark chuẩn cho bài toán *detection* dựa trên ảnh. Hai bộ dữ liệu nổi tiếng nhất đều không dùng được: MalImg không có file lành tính nào cả, còn Microsoft BIG2015 thì đã bị cắt bỏ phần PE header trước khi phát hành.

**Gap 2** — cách chuyển binary thành ảnh mỗi bài báo làm một kiểu, chọn chiều rộng bao nhiêu, dùng mấy kênh, resize về bao nhiêu — hầu như không ai chứng minh vì sao chọn như vậy.

**Gap 3** — đánh đổi giữa độ phân giải và chi phí tính toán chưa được giải quyết.

Vì vậy khóa luận này xây dựng một pipeline có kiểm soát và đánh giá một cách hệ thống bốn yếu tố: cách biểu diễn ảnh, độ phân giải, độ chính xác, và chi phí tính toán."

---

## SLIDE 5 — Literature Review (Nataraj)
⏱ 30 giây

🎤 "Nền tảng của hướng nghiên cứu này là bài báo của **Nataraj và cộng sự năm 2011**: chuyển file nhị phân thành ảnh xám 8-bit để phân loại họ mã độc. Quan sát cốt lõi là các mẫu cùng một họ có bố cục và texture rất giống nhau.

Các nghiên cứu gần đây chuyển dần sang ViT, ConvNeXt và các mô hình lai, đạt trên 99% trên các bộ benchmark. Trọng tâm hiện nay đã dịch sang XAI, tính bền vững, khả năng tổng quát hóa, và bài toán detection."

---

## SLIDE 6 — Literature Review (bảng câu hỏi → thí nghiệm)
⏱ 40 giây

🎤 "Từ các khoảng trống đó, nhóm chuyển thành bốn câu hỏi nghiên cứu, mỗi câu gắn với một thí nghiệm cụ thể và một quyết định thiết kế cụ thể.

Thứ nhất, chiều rộng gốc nào giữ được nhiều tín hiệu nhất — trả lời bằng thí nghiệm native width 224, 448, 512.
Thứ hai, các kênh do nhóm thiết kế có thực sự mang thêm thông tin không — trả lời bằng ablation 5 cấu hình kênh.
Thứ ba, độ phân giải có quan trọng không và tốn bao nhiêu — trả lời bằng resolution sweep 224, 336, 448.
Và thứ tư, nên chọn backbone nào để triển khai — trả lời bằng so sánh ba kiến trúc.

Điểm quan trọng là: **mỗi ô trong bảng này đều dẫn tới một quyết định**, không có thí nghiệm nào chạy cho vui."

---

## SLIDE 7 — What is CNN?
⏱ 25 giây

🎤 "Nói ngắn về CNN. Mạng nơ-ron tích chập là kiến trúc deep learning được thiết kế riêng cho dữ liệu ảnh. Các lớp convolution trích xuất đặc trưng cục bộ — cạnh, texture, hoa văn; các lớp pooling giảm kích thước không gian nhưng giữ lại thông tin quan trọng.

Trong bài toán của nhóm, chính khả năng đọc **texture cục bộ** này là thứ giúp mô hình phân biệt được vùng code, vùng dữ liệu nén và vùng chuỗi ký tự trong file."

💡 Nếu bị thiếu giờ, slide này có thể rút còn 1 câu.

---

## SLIDE 8 — Models used
⏱ 35 giây

🎤 "Nhóm so sánh ba backbone tiêu chuẩn, đều dùng transfer learning từ ImageNet.

**VGG16** — 16 lớp, xếp chồng các filter 3×3, nặng nhất với 134 triệu tham số.
**ResNet50** — dùng residual connection, cân bằng giữa hiệu năng và tài nguyên; đây là backbone tham chiếu cho toàn bộ lưới ablation.
**DenseNet121** — dùng dense connection, tái sử dụng feature map, nhẹ nhất chỉ 6,96 triệu tham số, hiệu quả tham số cao nhất."

💡 Nếu hội đồng hỏi "sao lại chọn 3 model cũ này mà không dùng ViT": trả lời rằng mục tiêu của đồ án là **so sánh cách biểu diễn ảnh**, nên backbone cần là loại đã được kiểm chứng và có pretrained weight ổn định để loại bỏ nhiễu do kiến trúc; đồng thời đây là 3 kiến trúc được dùng phổ biến nhất trong literature của lĩnh vực này nên kết quả so sánh được. ViT được đưa vào Future Work.

---

## SLIDE 9 — VGG16 (sơ đồ kiến trúc)
⏱ 20 giây

🎤 "Đây là kiến trúc VGG16: một chuỗi tuyến tính gồm 5 khối convolution, sau mỗi khối là max-pooling làm giảm một nửa kích thước không gian và tăng gấp đôi số kênh — từ 224×224×64 xuống còn 7×7×512 — rồi kết thúc bằng ba lớp fully-connected. Chính ba lớp FC này là nguyên nhân khiến VGG16 nặng tới 134 triệu tham số."

---

## SLIDE 10 — ResNet50 (sơ đồ kiến trúc)
⏱ 25 giây

🎤 "ResNet50 gồm 5 stage, mỗi stage lặp lại các bottleneck block. Điểm mấu chốt nằm ở hình bên phải: **skip connection**. Đầu vào của block được cộng thẳng vào đầu ra, nên mạng chỉ cần học phần *chênh lệch* — phần residual. Nhờ vậy có thể xếp chồng rất sâu mà gradient vẫn truyền ngược được, không bị triệt tiêu."

---

## SLIDE 11 — DenseNet121 (sơ đồ kiến trúc)
⏱ 30 giây

🎤 "DenseNet đi xa hơn một bước. Hình bên trái so sánh ba kiểu kết nối: mạng thường nối tuần tự, ResNet **cộng** feature theo từng phần tử, còn DenseNet **nối chồng** — concatenation — nên mỗi lớp đều nhìn thấy trực tiếp đầu ra của tất cả các lớp trước nó.

Hệ quả là feature được tái sử dụng rất mạnh, số tham số giảm hẳn. Nhưng có một đánh đổi mà nhóm đo được: vì phải giữ lại toàn bộ feature map để nối, nên **DenseNet ít tham số nhất nhưng lại tốn bộ nhớ GPU nhiều hơn ResNet50** — 2.169 MB so với 1.722 MB. Đây chính là lý do nhóm dùng ResNet50, chứ không phải DenseNet, làm backbone cho lưới ablation ở độ phân giải 448."

💡 Chi tiết này rất "ăn điểm" — nó cho thấy nhóm hiểu bản chất chứ không chỉ chạy code.

---

## SLIDE 12 — Từ backbone có sẵn đến biểu diễn đề xuất
⏱ 50 giây

🎤 "Đây là slide bản lề, nêu rõ đâu là phần kế thừa và đâu là phần đóng góp của nhóm.

**Điểm xuất phát đã có sẵn:** ý tưởng byte-to-image là khả thi — Nataraj 2011; và các backbone CNN có thể phân loại được những ảnh đó.

**Đề xuất của nhóm gồm bốn ý.** Một, mở rộng từ một kênh xám thành **ba kênh được căn chỉnh theo từng pixel**: grayscale, entropy cục bộ, và tỉ lệ ASCII. Hai, cả ba kênh đều tính từ **cùng một chuỗi byte**, ở chiều rộng gốc cố định 448, và **không hề thực thi file** — chỉ đọc byte. Ba, kiểm chứng thiết kế bằng thí nghiệm có kiểm soát: ablation kênh, quét độ phân giải, thí nghiệm chiều rộng gốc, và so sánh model đa seed. Bốn, chọn backbone dựa trên bằng chứng thực nghiệm rồi đóng gói thành một sản phẩm phân tích tĩnh."

💡 Nhấn mạnh "không hề thực thi file" — đây là ưu điểm an toàn quan trọng của static analysis.

---

## SLIDE 13 — Scope of work
⏱ 35 giây

🎤 "Phạm vi công việc.

Đầu vào: file PE của Windows — EXE, DLL, BIN — chỉ đọc dưới dạng byte.
Biểu diễn: 3 kênh căn chỉnh — grayscale, entropy, ASCII ratio.
Mô hình: ba backbone CNN với transfer learning.
Nhiệm vụ: ba bài toán — phát hiện nhị phân, phân loại 16 họ mã độc, và suy luận 6 hành vi.
Kiểm chứng: thí nghiệm có kiểm soát, nhiều seed, kiểm định thống kê.
Sản phẩm: một công cụ phân tích tĩnh có khả năng truy vết dự đoán — nhóm sẽ demo ở cuối bài."

---

## SLIDE 14 — Workflow (1) Thu thập & tiền xử lý
⏱ 25 giây

🎤 "Quy trình tổng thể gồm bốn giai đoạn.

Giai đoạn một — thu thập và tiền xử lý dữ liệu. Mã độc lấy từ figshare và các repository, file lành tính lấy từ figshare cộng với file hệ thống Windows. Toàn bộ được khử trùng lặp bằng SHA-256, sau đó **xác minh và làm sạch nhãn** bằng VirusTotal và ClamAV."

---

## SLIDE 15 — Workflow (2) Trích xuất đặc trưng & sinh ảnh
⏱ 25 giây

🎤 "Giai đoạn hai — sinh ảnh. Đọc file thành chuỗi byte thô, sinh ảnh composite 3 kênh gồm grayscale, entropy và ASCII, sau đó resize về 224×224×3 để đưa vào mạng.

Xin lưu ý ở đây có **hai tham số hoàn toàn khác nhau**: chiều rộng gốc 448 quyết định cách *cuộn* chuỗi byte thành ảnh; còn 224 là kích thước *sau khi resize* để đưa vào mạng. Nhóm sẽ nói kỹ hơn ở slide 23."

---

## SLIDE 16 — Workflow (3) Huấn luyện song song & đánh giá
⏱ 25 giây

🎤 "Giai đoạn ba — huấn luyện và đánh giá song song hai nhánh. Nhánh trên huấn luyện mô hình nhị phân với cả ba backbone; nhánh dưới huấn luyện mô hình đa lớp cho 16 họ, có áp dụng class weight để xử lý mất cân bằng. Mỗi nhánh đều đi qua vòng lặp đánh giá — nếu chưa đạt thì tinh chỉnh siêu tham số — cho tới khi chọn ra mô hình tốt nhất. Cả hai nhánh đều hội tụ về DenseNet121."

---

## SLIDE 17 — Workflow (4) Tích hợp & triển khai
⏱ 20 giây

🎤 "Giai đoạn bốn — tích hợp và triển khai. Nhóm gắn thêm module XAI dùng **Grad-CAM**, tức Gradient-Weighted Class Activation Mapping, rồi hiển thị toàn bộ lên một web dashboard cho phép phân tích file theo thời gian thực và xuất báo cáo."

---

## SLIDE 18 — PART 1: DETECTION
⏱ 10 giây

🎤 "Bây giờ em xin đi vào phần một: bài toán phát hiện mã độc."

---

## SLIDE 19 — Data collection (nguồn MALWARE)
⏱ 45 giây

🎤 "Về dữ liệu mã độc, nhóm dùng ba nguồn độc lập.

figshare 6635642 — 8.970 file, gồm 5 loại mã độc PE và có kèm một tập lành tính.
Ultimate-RAT-Collection — 7.968 file, là các builder và payload của Trojan truy cập từ xa, nhãn lấy theo tên thư mục.
MalwareBazaar — 1.031 file, kéo về qua API theo chữ ký họ.

Tổng cộng 17.969 mẫu mã độc.

Toàn bộ dữ liệu là **file PE thô còn nguyên header**, cố tình lấy từ nhiều nguồn để chống source bias. Sau khi khử trùng lặp bằng SHA-256 và xác minh nhãn trên **100% dataset** bằng VirusTotal và ClamAV, nhóm thu được bộ sạch cuối cùng 26.241 mẫu."

💡 Con số quan trọng cần nhớ: 27.340 mẫu thô → sau làm sạch còn 26.241 (17.969 malware + 8.272 benign).

---

## SLIDE 20 — Data collection (nguồn BENIGN)
⏱ 50 giây

🎤 "Về dữ liệu lành tính — đây là phần nhóm đầu tư nhiều nhất, vì nó quyết định kết quả có đáng tin hay không.

Dòng đầu tiên rất đáng chú ý: **2.447 file RAT builder** ban đầu bị gán nhãn là mã độc, nhưng khi tra VirusTotal thì **không một engine nào phát hiện**. Nhóm đã chuyển chúng sang lành tính. Đây là các DLL phụ trợ, thư viện sạch và giao diện .NET nằm chung thư mục builder nên bị gán nhãn nhầm theo tên thư mục.

Phần còn lại lấy từ nhiều nguồn khác nhau: Windows System32, SysWOW64, WinSxS, Program Files trên cả máy thật lẫn bản đóng gói, figshare benign, Sysinternals, và một số ứng dụng portable mã nguồn mở. Tổng 8.272 mẫu.

Lý do phải đa nguồn: nếu toàn bộ file lành tính đến từ một bản cài Windows còn toàn bộ mã độc đến từ repository mã độc, thì mô hình có thể đạt điểm rất cao chỉ bằng cách nhận ra **file này đến từ kho nào** — đúng cái bẫy shortcut learning mà Arp và cộng sự cảnh báo năm 2022."

💡 Đây là slide có khả năng bị hỏi cao nhất. Nắm chắc con số 2.447.

---

## SLIDE 21 — Channel Image Representation (4 ảnh minh họa)
⏱ 45 giây

🎤 "Đây là hình minh họa trực quan cho biểu diễn của nhóm. Bốn ảnh này đều sinh ra từ **cùng một file, cùng một chuỗi byte**, và được căn chỉnh **từng pixel một**.

Ảnh 1 — grayscale: cho thấy cấu trúc và bố cục file. Các dải sáng tối khác nhau chính là các section khác nhau.
Ảnh 2 — entropy: **càng sáng thì càng ngẫu nhiên**, tức là vùng đã bị nén hoặc mã hóa. Các dải vàng chói kia là payload bị pack.
Ảnh 3 — ASCII ratio: **càng sáng thì càng nhiều text**, tức vùng chứa chuỗi ký tự, đường dẫn, thông báo, resource.
Ảnh 4 — ảnh composite: gán kênh đỏ là grayscale, kênh lục là entropy, kênh lam là ASCII.

Điểm mấu chốt: một CNN pretrained trên ImageNet vốn đã nhận đầu vào 3 kênh. Cách làm thông thường là **nhân bản ảnh xám ra ba lần** — hoàn toàn không thêm thông tin gì. Nhóm thay ba kênh đó bằng ba góc nhìn thực sự khác nhau của cùng chuỗi byte."

💡 Câu cuối là luận điểm cốt lõi của cả đồ án. Nói chậm.

---

## SLIDE 22 — 3 Channels (định nghĩa)
⏱ 40 giây

🎤 "Cụ thể ba kênh được tính như sau.

**Kênh 1 — Grayscale:** mỗi byte có giá trị từ 0 đến 255 trở thành đúng một pixel, chuỗi byte được cuộn theo chiều rộng gốc cố định 448.

**Kênh 2 — Entropy:** tính entropy Shannon trên cửa sổ 256 byte liên tiếp, làm nổi bật vùng bị pack hoặc mã hóa.

**Kênh 3 — ASCII ratio:** tính tỉ lệ byte in được — từ 0x20 đến 0x7E — trong cùng cửa sổ đó, làm nổi bật vùng text so với vùng code nhị phân.

Em xin phép trình bày chi tiết công thức toán của ba kênh này khi hội đồng có câu hỏi, hoặc ngay bây giờ nếu thầy cô muốn."

💡 **Nếu hội đồng gật đầu hoặc hỏi → mở `GIAI_THICH_CONG_THUC.md` mục B.2 và B.3.** Học thuộc phần đó.

---

## SLIDE 23 — Native width là gì (hình giải thích)
⏱ 50 giây

🎤 "Slide này giải thích khái niệm **native width** — chiều rộng gốc.

Dải băng ở trên là một file PE dưới dạng chuỗi byte một chiều. Ta cắt nó cứ mỗi W byte, mỗi đoạn cắt trở thành **một hàng** của ảnh. Ở đây W bằng 448, nên các mốc cắt rơi vào 448, 896, 1344, 1792, 2240 và cứ thế tiếp tục.

Bên dưới là cùng một file với ba chiều rộng khác nhau. W nhỏ cho ảnh **cao và hẹp**; W lớn cho ảnh **thấp và rộng**. Chỉ đổi W thôi mà cả hình dạng lẫn texture của ảnh đều đổi.

Và ở cột cuối cùng bên phải là bước **hoàn toàn tách biệt**: resize ảnh 448 xuống 224×224 để đưa vào mạng.

Xin nhấn mạnh: **native width quyết định cách byte được cuộn thành ảnh; img_size quyết định kích thước đưa vào mạng. Đây là hai tham số khác nhau hoàn toàn** — và trong literature hai khái niệm này thường bị nhập nhằng."

💡 Nếu hội đồng hỏi "vì sao phải sinh ở 448 rồi mới hạ xuống 224, sao không sinh thẳng 224": trả lời — sinh ở 448 rồi hạ xuống là **downsampling thật**, giữ được tỉ lệ cấu trúc; còn nếu sinh ở độ phân giải thấp rồi phóng lên thì là **nội suy**, tạo ra artefact chứ không tạo ra thông tin. Đây là khuyến nghị của Peters & Farhat (2023).

---

## SLIDE 24 — Chọn native width: 224 vs 448 vs 512
⏱ 50 giây

🎤 "Đây là thí nghiệm trả lời câu hỏi thứ nhất, chạy trên ResNet50 với đủ ba kênh, mỗi cấu hình ba seed.

Width 224 cho F1 là 0,9769, 36,7 giây mỗi epoch.
Width 448 cho F1 là 0,9834 — cao nhất — 82,7 giây.
Width 512 cho F1 là 0,9809, nhưng tốn thêm 16% thời gian, 23% bộ nhớ và 31% GMACs.

Nhóm chạy hai kiểm định t-test bắt cặp trên các seed:

**448 so với 512:** t = 4,93, **p = 0,0387 — có ý nghĩa thống kê**. Nghĩa là nới rộng lên 512 làm kết quả **tệ đi thật sự**, chứ không phải chỉ ngang bằng, mà lại đắt hơn về mọi mặt.

**224 so với 448:** t = −1,47, p = 0,280 — **không có ý nghĩa thống kê**. Về mặt trung bình, thu hẹp xuống 224 không mất gì.

Vậy vì sao nhóm vẫn chọn 448? Vì cấu hình 224 có **độ lệch chuẩn 0,0063 — gấp hơn ba lần so với 0,0018 của 448**. Nó tương đương về trung bình nhưng kém ổn định hẳn giữa các lần chạy. Nhóm chọn 448 không phải vì nó là tối ưu toàn cục đã chứng minh, mà vì nó nằm ở vùng **vừa chính xác vừa ổn định**, ngay trước điểm mà việc nới rộng bắt đầu làm giảm độ chính xác."

💡 Đây là câu trả lời trung thực và rất mạnh. Đừng nói "448 là tốt nhất"; nói "448 nằm trong vùng ổn định nhất".

---

## SLIDE 25 — Lưới thí nghiệm: Channel × Resolution
⏱ 60 giây

🎤 "Đây là thí nghiệm trung tâm của khóa luận: lưới 5 cấu hình kênh nhân 3 độ phân giải, mỗi ô 3 seed — tổng cộng 45 lần huấn luyện, tất cả trên cùng một split cố định và cùng backbone ResNet50.

Đọc **theo hàng ngang** để trả lời câu hỏi về kênh. Xin thầy cô chú ý hai hàng đầu: **gray1 và gray×3 gần như bằng nhau** ở cả ba độ phân giải — chênh lệch lần lượt là −0,0012, −0,0036 và +0,0004, không có hướng nhất quán và đều nằm trong nhiễu seed. Điều này chứng minh rằng **nhân bản ảnh xám ra ba kênh hoàn toàn không thêm thông tin gì** — nó chỉ là thao tác làm cho đúng shape đầu vào. Đây là bằng chứng phủ định một thực hành rất phổ biến trong literature.

Đọc tiếp: hai ô tốt nhất toàn lưới là **+entropy tại 448² đạt 98,36** và **full tại 448² đạt 98,34**, đều vượt rõ ô grayscale tốt nhất là 97,96.

Nhưng ở 224² thì trật tự đảo lộn: gray1 đạt 97,77 lại nhỉnh hơn full 97,60, và cả năm cấu hình chỉ chênh nhau khoảng 0,3 điểm.

Cách đọc chặt chẽ là: **kênh entropy và ASCII có mang thêm thông tin thật, nhưng thông tin đó rất mịn**. Cả hai kênh đều hằng số từng khối 256 byte; ở 448×448 mỗi khối chiếm được một dải nhìn thấy được, nhưng khi hạ xuống 224 thì các dải bị trộn trung bình với hàng xóm và tín hiệu bị làm mượt mất."

💡 Nếu hết giờ, chỉ cần nói 2 ý: (1) gray×3 = gray1, nhân bản kênh vô ích; (2) entropy chỉ giúp ở độ phân giải đủ cao.

---

## SLIDE 26 — Biểu đồ Accuracy vs Cost (15 ô)
⏱ 40 giây

🎤 "Biểu đồ này là cùng dữ liệu đó nhưng nhìn theo góc độ chi phí. Trục ngang là thời gian mỗi epoch, trục dọc là F1.

Cụm xanh lá bên trái là 224², cụm xanh dương ở giữa là 336², cụm cam bên phải là 448².

Điều đáng nói: cụm 224 đạt F1 gần bằng cụm 448 nhưng chỉ tốn khoảng **một phần ba chi phí**. Hai điểm cam cao nhất ở góc trên bên phải chính là hai ô có entropy.

Nhóm cũng chạy t-test bắt cặp cho toàn bộ 15 cặp trên trục độ phân giải: **13 trên 15 cặp không có khác biệt có ý nghĩa**. Hai ngoại lệ rơi đúng vào +entropy với p = 0,015 và full với p = 0,016 — và đó chính là hai cấu hình tốt nhất, tức là hai cấu hình sẽ được đem đi triển khai.

Kết luận có điều kiện: **nếu ưu tiên chi phí thì 224 gần như không mất gì; nếu ưu tiên độ chính xác trên cấu hình kênh tốt nhất thì 448 tốt hơn thật và khác biệt đó có ý nghĩa thống kê.**"

---

## SLIDE 27 — Kết quả detection (bảng 3 model)
⏱ 45 giây

🎤 "Kết quả bài toán phát hiện, trên tập test 2.163 mẫu, trung bình 3 seed.

DenseNet121: Accuracy 0,9786, **F1 0,9815**, ROC-AUC 0,9952, chỉ 6,96 triệu tham số, 12,9 phút mỗi lần chạy.
ResNet50: F1 0,9779, 23,5 triệu tham số, 17,1 phút.
VGG16: F1 0,9742, 134 triệu tham số, 28,4 phút.

DenseNet121 dẫn đầu ở bốn trên năm chỉ số. Khoảng cách F1 so với VGG16 là 0,9815 so với 0,9742 — tức là **gấp khoảng bảy lần độ lệch chuẩn giữa các seed**, nên đây không phải nhiễu ngẫu nhiên.

Có một điểm nhóm xin nói thẳng: VGG16 có ROC-AUC cao nhất, 0,9954 so với 0,9952. Nhưng chênh lệch 0,0002 nằm gọn trong độ lệch chuẩn của cả hai, nên ba kiến trúc thực chất **hòa nhau về khả năng xếp hạng độc lập ngưỡng**. Cái mà DenseNet làm tốt hơn không phải là tách hai lớp giỏi hơn về nguyên tắc, mà là **đặt biên quyết định đúng chỗ hơn tại điểm vận hành thực tế**."

💡 Sự phân biệt giữa "ROC-AUC" và "F1 tại ngưỡng vận hành" là điểm rất chuyên nghiệp. Nếu bị hỏi, xem `GIAI_THICH_CONG_THUC.md` mục B.5.

---

## SLIDE 28 — Biểu đồ Accuracy vs Cost (3 model)
⏱ 30 giây

🎤 "Nhìn theo chi phí thì kết luận rất dứt khoát. **VGG16 bị thống trị trên mọi trục**: chậm nhất mỗi epoch, tốn bộ nhớ nhất, nhiều hơn DenseNet121 tới mười chín lần tham số, mà F1 lại thấp nhất. Không có điều kiện vận hành nào khiến VGG16 là lựa chọn đúng ở đây.

DenseNet121 nằm ở góc trên bên trái — vùng lý tưởng: chính xác nhất mà rẻ nhất. Vì vậy nhóm chọn DenseNet121 làm mô hình bàn giao."

---

## SLIDE 29 — PART 2: BEHAVIOR CLASSIFICATION
⏱ 10 giây

🎤 "Phần hai: phân loại hành vi, bài toán đa nhãn."

---

## SLIDE 30 — Data collection (nguồn behavior)
⏱ 35 giây

🎤 "Bài toán này dùng một bộ dữ liệu **hoàn toàn riêng**, 9.384 mẫu, lấy thuần từ MalwareBazaar.

Lý do chọn thuần một nguồn ở đây thì ngược với bài toán detection. Ở đây nhóm cần **mọi mẫu đều có nhãn hành vi đồng nhất**, mà MalwareBazaar thì tích hợp sandbox Triage và có sẵn hệ thống tag. Nếu trộn nhiều nguồn thì sẽ có mẫu không được gán nhãn hành vi, tạo lỗ hổng phủ nhãn.

Ngoài ra nhóm cố tình lấy **nhiều họ khác nhau cho cùng một hành vi** — ví dụ nhãn stealer gộp rất nhiều họ — để ép mô hình học **đặc trưng của hành vi**, chứ không đi đường tắt qua đặc trưng của họ."

---

## SLIDE 31 — Data collection (chi tiết)
⏱ 25 giây

🎤 "Cụ thể: đây là một nhiệm vụ độc lập với bộ dữ liệu hoàn toàn mới từ MalwareBazaar, chỉ giữ file PE là exe và dll, lấy đa dạng từ 39 họ khác nhau. Tổng 9.384 mẫu PE duy nhất, gán 6 nhãn hành vi đa nhãn: backdoor, stealer, loader, ransomware, banking và worm."

---

## SLIDE 32 — Nguồn nhãn & chia tập
⏱ 30 giây

🎤 "Về nguồn nhãn, nhóm dùng ba tầng để đạt **phủ 100%**: nhãn chính là ClarAVy — đồng thuận nhiều engine từ VirusTotal — chiếm 86,6%; bổ sung bằng tag động từ sandbox Triage 10%; và cuối cùng dùng chữ ký tải về làm dự phòng cho 3,4% còn lại.

Chia tập bằng **iterative stratification** để cân bằng đồng thời cả 6 nhãn: 6.556 train, 1.378 validation, 1.444 test.

Nhóm xin nói rõ: đây là nhãn **silver standard** — đồng thuận tự động, không phải reverse engineering thủ công — nên nó mang theo sai số của các engine phía sau. Nhóm ghi nhận đây là một giới hạn."

💡 Chủ động thừa nhận giới hạn trước khi hội đồng chỉ ra — điểm cộng lớn.

---

## SLIDE 33 — Kết quả behavior (tổng thể)
⏱ 40 giây

🎤 "Kết quả tổng thể trên tập test với DenseNet121:

macro-F1 0,838 · micro-F1 0,822 · mAP 0,904 · macro ROC-AUC 0,951 · subset-accuracy 0,679.

Xin giải thích con số subset-accuracy 0,679, vì thoạt nhìn nó thấp hơn hẳn macro-F1 0,838. **Subset accuracy đòi hỏi cả sáu nhãn phải đúng đồng thời thì mẫu đó mới được tính là đúng** — nghĩa là nó cộng dồn sáu cơ hội sai độc lập. Trong khi macro-AUC 0,95 cho thấy khả năng xếp hạng theo từng nhãn là rất tốt. Nói cách khác: mô hình đánh giá từng hành vi khá chính xác, chỉ là **không phải lúc nào cả sáu cũng cùng đúng một lúc**. Đây là hành vi bình thường của bài toán đa nhãn, không phải dấu hiệu bất thường."

### 💡 Ghi chú slide 33 — vì sao cần đúng năm đại lượng này

Nếu hội đồng hỏi *"sao phải báo cáo tận 5 chỉ số, một cái không đủ à?"* — câu trả lời là **mỗi chỉ số bịt một lỗ hổng mà các chỉ số kia để lọt**. Bỏ bất kỳ cái nào là mở đường cho một cách đọc sai.

| Đại lượng | Giá trị | Nó chống lại điều gì |
|---|---|---|
| **macro-F1** | 0,838 | Chống việc **giấu nhãn yếu**. Cho mọi nhãn trọng số bằng nhau nên stealer (0,754) không bị worm che lấp |
| **micro-F1** | 0,822 | Chống việc **macro thổi phồng nhờ nhãn ít mẫu**. Nó phản ánh trải nghiệm thực tế trên toàn bộ dự đoán |
| **mAP** | 0,904 | Chống việc **phụ thuộc ngưỡng 0,5**. Đo chất lượng xếp hạng trên toàn dải ngưỡng |
| **macro ROC-AUC** | 0,951 | Chống việc **kết luận sai vì chọn sai điểm vận hành**. Đo khả năng tách hai lớp một cách thuần túy |
| **subset-accuracy** | 0,679 | Chống việc **báo cáo theo nhãn che giấu lỗi theo mẫu**. Đây là con số gần nhất với "mô tả đúng hoàn toàn một mẫu" |

**Bốn cặp đối lập cần nắm** — mỗi cặp là một câu hỏi mà một chỉ số không tự trả lời được:

1. **macro vs micro** — *"Trung bình theo nhãn hay theo mẫu?"*
 Macro cho mỗi nhãn $1/6$ trọng số; micro dồn hết TP/FP/FN vào một bảng rồi tính một lần, nên nhãn đông mẫu chi phối. Ở đây micro (0,822) **thấp hơn** macro (0,838) vì nhãn dễ nhất lại ít mẫu nhất — worm F1 0,967 nhưng chỉ 89 mẫu — còn hai nhãn đông nhất là loader (509 mẫu, 0,804) và ransomware (441 mẫu, 0,889). Nếu chỉ báo cáo macro, người đọc sẽ nghĩ hiệu năng thực tế tốt hơn thực tế một chút.

2. **F1 vs mAP/AUC** — *"Tại một ngưỡng, hay trên mọi ngưỡng?"*
 F1 đo hiệu năng tại đúng ngưỡng 0,5. Nếu chỉ có F1, ai đó có thể nghi ngờ nhóm đã chọn ngưỡng có lợi. mAP và AUC **không phụ thuộc ngưỡng**, nên chúng chứng minh chất lượng mô hình chứ không phải chất lượng của một lựa chọn ngưỡng.

3. **mAP vs ROC-AUC** — *"Khắt khe hay lạc quan với lớp thiểu số?"*
 Cả hai đều độc lập ngưỡng, nhưng ROC-AUC **lạc quan hơn khi lớp dương chiếm thiểu số**: FPR có mẫu số là toàn bộ mẫu âm (rất đông) nên vài chục false positive cũng chỉ làm FPR nhích nhẹ. Precision thì có mẫu số là số ca *dự đoán* dương nên phản ứng mạnh hơn nhiều. Đó là lý do mAP (0,904) thấp hơn AUC (0,951) — **mAP là thước đo khắt khe hơn**, và việc báo cáo cả hai cho thấy nhóm không chọn cái đẹp hơn.

4. **Theo nhãn vs theo mẫu** — *"Đúng từng nhãn, hay đúng cả mẫu?"*
 Bốn chỉ số đầu đều tính **theo từng nhãn rồi mới tổng hợp**. Chúng có thể đẹp trong khi **chưa mẫu nào được mô tả đúng hoàn toàn**. Subset-accuracy đóng lỗ hổng đó: nó hỏi *"bao nhiêu mẫu mà cả sáu nhãn cùng đúng?"* Đây là con số sát nhất với giá trị sử dụng thực tế đối với một analyst muốn nhận đủ hồ sơ hành vi của một mẫu.

> **Câu chốt nếu bị hỏi:** *"Dạ năm chỉ số này không phải để cho nhiều. Bốn cái đầu đo theo nhãn nên có thể đẹp trong khi không mẫu nào đúng trọn vẹn — subset-accuracy bịt lỗ đó. Macro có thể đẹp nhờ nhãn ít mẫu — micro bịt lỗ đó. F1 có thể đẹp nhờ chọn ngưỡng may mắn — mAP và AUC bịt lỗ đó. Và AUC lạc quan với lớp thiểu số — mAP bịt lỗ đó. Bỏ bất kỳ cái nào cũng để lại một cách đọc sai."*

💡 **Cách nói nhanh 3 nhóm** nếu bị thúc giờ: *"Hai chỉ số F1 đo tại ngưỡng vận hành, hai chỉ số mAP và AUC đo độc lập ngưỡng, và subset-accuracy đo theo mẫu thay vì theo nhãn."*

---

## SLIDE 34 — Kết quả behavior (từng nhãn)
⏱ 40 giây

🎤 "Chi tiết theo từng hành vi, sắp xếp từ dễ đến khó:

worm — F1 0,967, cao nhất.
ransomware — 0,889.
backdoor — 0,817.
loader — 0,804.
banking — 0,799.
stealer — 0,754, thấp nhất.

Mọi hành vi đều có AUC từ 0,92 trở lên. Khoảng cách giữa worm và stealer là hơn hai mươi điểm, và **thứ tự này giống hệt nhau ở cả ba kiến trúc**, nên nó phản ánh bản chất dữ liệu chứ không phải đặc thù của một mô hình nào."

### 💡 Ghi chú slide 34 — cột Support là gì

**Support = số mẫu trong tập test thực sự mang nhãn đó** (số ca dương thật theo ground truth), **không phải** số ca mô hình dự đoán.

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

**Vì sao cần cột này:** nó cho biết **mức tin cậy của từng dòng**. F1 tính trên 509 mẫu (loader) đáng tin hơn hẳn F1 tính trên 89 mẫu (worm) — với 89 mẫu, chỉ vài ca đổi kết quả là con số nhảy đáng kể. Nên khi phát biểu "worm dễ nhất", cột support tự động kèm theo cảnh báo rằng kết luận đó dựa trên ít dữ liệu nhất.

⚠️ **Câu hội đồng rất dễ hỏi:** *"Cộng cột support được 1.980, mà tập test chỉ có 1.444 mẫu — sai ở đâu?"*

> "Dạ không sai ạ. Đây là bài toán **đa nhãn**, một mẫu có thể mang nhiều hành vi cùng lúc — ví dụ một mẫu vừa là backdoor vừa là stealer thì được đếm ở cả hai dòng. Trung bình mỗi mẫu mang 1.980 chia 1.444, tức khoảng **1,37 nhãn**. Nếu đây là bài toán đơn nhãn thì tổng support bắt buộc phải bằng đúng 1.444."

**Liên kết slide 33 ↔ 34** — nếu bị hỏi macro-F1 ở slide trước từ đâu ra, bạn có thể tính ngay tại chỗ:

$$\text{macro-F1} = \frac{0{,}967 + 0{,}889 + 0{,}817 + 0{,}804 + 0{,}799 + 0{,}754}{6} = \frac{5{,}030}{6} = 0{,}838$$

Đúng bằng con số ở slide 33. Cột support **không tham gia** phép tính này — đó chính là điều làm nó là *macro* chứ không phải *weighted*.

---

## SLIDE 35 — Biểu đồ behavior & diễn giải
⏱ 45 giây

🎤 "Và đây là phần diễn giải mà nhóm cho là thú vị nhất trong bài toán này.

Vì sao worm dễ mà stealer khó? Cách giải thích hợp lý là: **những hành vi cần bộ máy đặc thù thì để lại dấu vết tĩnh; còn những hành vi định nghĩa bởi việc code làm gì với dữ liệu lúc chạy thì không.**

Worm cần routine nhân bản và lan truyền. Ransomware cần khối code mã hóa đồ sộ. Cả hai đều cồng kềnh, có cấu trúc đặc trưng, và **nhìn thấy được trong ảnh byte**.

Ngược lại, đánh cắp thông tin có thể chỉ là đọc vài file rồi gửi nội dung đi đâu đó — một lượng code rất nhỏ, không có chữ ký byte đặc trưng nào, và xuất hiện rải rác ở rất nhiều họ khác nhau.

Đây là **một ranh giới thật của phương pháp phân tích tĩnh**, và đúng là loại câu trả lời mà nhiệm vụ này được thiết kế để tìm ra: không phải 'có dự đoán được hành vi hay không', mà là **'những hành vi nào dự đoán được tốt và những hành vi nào thì không'**."

💡 Slide này rất "ăn điểm" về mặt tư duy khoa học. Nói chậm và tự tin.

---

## SLIDE 36 — PART 3: FAMILY CLASSIFICATION
⏱ 10 giây

🎤 "Phần ba: phân loại họ mã độc, 16 lớp."

---

## SLIDE 37 — Data collection (16 họ)
⏱ 35 giây

🎤 "16 lớp gồm 8 họ thông thường và 8 nhánh con RAT, với ngưỡng cắt là tối đa 1.000 và tối thiểu 150 mẫu mỗi họ.

Nhóm nhân đây xin giải thích một quyết định thiết kế: thay vì giữ 'RAT' làm **một lớp duy nhất**, nhóm đã tách nó thành 8 nhánh con — XWorm, LiberiumRat, NjRat, EagleMonitorRat, AsyncRAT, DcRat, Gh0stRat, LimeRat. Kết quả cho thấy quyết định này đúng: mô hình vẫn phân tách được hầu hết các nhánh này — XWorm đạt 0,9633, LiberiumRat 0,9524 — mặc dù chúng chia sẻ nguồn gốc code.

Tổng: 5.375 train, 1.147 validation, 1.166 test, chia phân tầng theo họ."

---

## SLIDE 38 — Kết quả family (bảng)
⏱ 40 giây

🎤 "Kết quả trên 16 lớp, trung bình 3 seed:

VGG16: macro-F1 0,8941, accuracy 0,9322, top-3 0,9714, 134,3 triệu tham số.
DenseNet121: macro-F1 0,8911, accuracy 0,9322, top-3 0,9683, chỉ 6,96 triệu tham số.
ResNet50: macro-F1 0,8822.

Ba mô hình chỉ chênh nhau 1,2 điểm macro-F1. VGG16 nhỉnh hơn về danh nghĩa, nhưng khoảng cách 0,0030 so với DenseNet121 **nhỏ hơn độ lệch chuẩn của chính từng mô hình**, nên đây không phải khác biệt có ý nghĩa — mà lại phải trả giá bằng 4,5 lần thời gian huấn luyện và 19 lần số tham số. Kết luận giống hệt bài toán detection: **DenseNet121 là lựa chọn hiệu quả.**

Top-3 accuracy khoảng 0,97 ở cả ba mô hình. Chỉ số này có ý nghĩa thực tế: ngay cả khi đoán sai họ chính xác thì họ đúng gần như luôn nằm trong ba ứng viên hàng đầu — một danh sách rút gọn rất hữu ích cho analyst."

💡 Nếu hội đồng hỏi "sao macro-F1 chỉ 0,89 mà accuracy tới 0,93" → xem `GIAI_THICH_CONG_THUC.md` mục B.6 (macro vs weighted). Câu trả lời ngắn: macro-F1 cho mọi lớp trọng số bằng nhau nên các lớp nhỏ và khó như Emotet (F1 0,6494) kéo tụt chỉ số này xuống, trong khi accuracy bị các lớp lớn dễ chi phối.

---

## SLIDE 39 — Biểu đồ chi phí family
⏱ 25 giây

🎤 "Về chi phí thì bức tranh lặp lại y hệt: VGG16 tốn 54,4 giây mỗi epoch, 3.795 MB bộ nhớ, 134,3 triệu tham số, 15,5 GMACs. DenseNet121 tốn 30,3 giây, 2.169 MB, 6,96 triệu tham số, 2,9 GMACs — và tổng thời gian huấn luyện chỉ 10,8 phút so với 23,3 phút.

Nói cách khác, DenseNet121 cho độ chính xác tương đương với **khoảng một nửa thời gian và một phần mười chín số tham số**."

---

## SLIDE 40 — DEMO PROTOTYPE
⏱ 10 giây

🎤 "Cuối cùng, em xin giới thiệu sản phẩm demo mà nhóm đã đóng gói từ các mô hình này."

---

## SLIDE 41 — Demo: giao diện Analyze
⏱ 30 giây

🎤 "Đây là MalVision Lab. Người dùng kéo thả một file bất kỳ, tối đa 30 MB. Thanh trạng thái phía trên cho biết hệ thống đang nạp đúng hai checkpoint nào — ở đây là detect_densenet121_224_clean_s42 và behavior_densenet121_224_s42.

Dải System Architecture ở giữa hiển thị nguyên trạng đường đi của dữ liệu: từ binary sample, sang byte matrix, sang three channels, resize về 224×224, qua screening model, rồi tới threshold gate.

Xin lưu ý dòng ghi chú: **hệ thống chỉ đọc file dưới dạng byte và không bao giờ thực thi nó; file gốc cũng không được lưu lại.**"

---

## SLIDE 42 — Demo: kết quả Stage 1
⏱ 30 giây

🎤 "Sau khi phân tích, Stage 1 trả về kết quả phát hiện. Ở đây hệ thống báo **High malware suspicion**, screening score 1,000 so với ngưỡng cấu hình 0,500, nên hai nhánh phân loại họ và hành vi được kích hoạt.

Nhóm cố ý đặt ngôn từ rất thận trọng ở đây: giao diện ghi rõ **'đây không phải bằng chứng file là mã độc'** và **'điểm số này là đầu ra chưa hiệu chỉnh của mô hình, không phải xác suất đã được calibrate'**. Nhóm cho rằng một công cụ an ninh phải trung thực về mức độ chắc chắn của chính nó."

💡 Điểm này thể hiện tư duy responsible AI — hội đồng thường rất thích.

---

## SLIDE 43 — Demo: Stage 2 & 3
⏱ 30 giây

🎤 "Tiếp theo là xếp hạng họ mã độc — ở mẫu này hệ thống đưa ra Trickbot với độ tin cậy cao — kèm mô tả ngắn về họ đó và nhóm hành vi tham chiếu. Có nút mở rộng để xem đủ 16 lớp.

Bên dưới là dự đoán hành vi đa nhãn, với backdoor cao nhất, sau đó banking và stealer. Xin lưu ý dòng cảnh báo: **hai mô hình này được huấn luyện trên hai bộ dữ liệu tách biệt nên không được đối chiếu chéo nhãn của chúng với nhau**; và mô hình họ là closed-set trên 16 lớp, không có lớp benign và không có cơ chế từ chối out-of-distribution ở phiên bản này."

---

## SLIDE 44 — Demo: ảnh & Grad-CAM
⏱ 25 giây

🎤 "Và đây là phần giải thích được. Hệ thống hiển thị lại chính những ảnh mà mô hình đã nhìn thấy: bên trái là grayscale byteplot, bên phải là ảnh composite ba kênh, và bên dưới là bản đồ nhiệt **Grad-CAM** cho biết vùng nào của file đã dẫn tới quyết định.

Nhờ đó analyst không chỉ nhận được một nhãn, mà còn biết được **mô hình đã nhìn vào đâu** — có thể đối chiếu ngược lại với offset byte trong file thật."

---

## SLIDE 45 — Tổng kết pipeline
⏱ 30 giây

🎤 "Tóm lại. Cả ba nhiệm vụ dùng chung một pipeline 3 kênh: grayscale, entropy và ASCII ratio, cuộn ở chiều rộng 448 rồi resize về 224, với chuẩn hóa theo từng kênh riêng cho từng nhiệm vụ.

Chỉ có phần đầu ra là khác nhau: **softmax 2 lớp** cho detection, **softmax 16 lớp** cho phân loại họ, và **sigmoid 6 nhãn** cho hành vi — vì hành vi là đa nhãn, một mẫu có thể mang nhiều hành vi cùng lúc.

Cả ba mô hình chạy tuần tự trên cùng một file, kèm Grad-CAM."

---

## SLIDE 46 — Thank you
⏱ 15 giây

🎤 "Phần trình bày của nhóm em đến đây là hết. Em xin cảm ơn thầy cô đã lắng nghe, và rất mong nhận được câu hỏi cũng như góp ý từ hội đồng ạ."

💡 Đứng yên, không thu dọn đồ, chờ hội đồng hỏi.

---
---

# PHẦN B — GIẢI THÍCH CÔNG THỨC & ĐẠI LƯỢNG

> 📄 **Phần này đã tách sang file riêng: `GIAI_THICH_CONG_THUC.md`**
>
> File đó gồm hai phần:
> - **Phần 1 — Đại lượng theo từng slide.** Tra nhanh: slide đang chiếu có con số gì, mỗi con số nghĩa là gì, nói gì nếu bị hỏi. Bao gồm slide 24, 25, 27, 33, 34, 38, 39, 42.
> - **Phần 2 — Công thức chi tiết,** giữ nguyên đánh số **B.1 → B.13** nên mọi dẫn chiếu 💡 trong file này vẫn khớp.
>
> | Mục | Nội dung |
> |---|---|
> | B.1 | Công thức (3.1) — cấu trúc tensor ảnh 3 kênh |
> | B.2 | Công thức (3.2) — kênh 1 grayscale & chiều cao ảnh |
> | B.3 | Công thức (3.3) — kênh 2 entropy Shannon |
> | B.4 | Công thức (3.4) — kênh 3 mật độ ASCII |
> | B.5 | Precision · Recall · F1 · ROC-AUC · phân tích ngưỡng |
> | B.6 | Macro-F1 vs Weighted-F1 vs Micro-F1 |
> | B.7 | Subset accuracy |
> | B.8 | mAP |
> | B.9 | Softmax vs Sigmoid |
> | B.10 | Kiểm định t-test bắt cặp |
> | B.11 | Open-set: Mahalanobis vs Softmax |
> | B.12 | GMACs và các chỉ số chi phí |
> | B.13 | Grad-CAM |

---
---

# PHẦN C — CÂU HỎI HỘI ĐỒNG DỰ KIẾN & GỢI Ý TRẢ LỜI

### C.1 "Kết quả 98% có phải là quá tốt để đáng tin không?"
> "Dạ đúng, và nhóm đã tự kiểm tra chính điều đó. Nhóm thu thập thêm một tập ngoài từ URLhaus — repository chưa từng dùng ở bất kỳ giai đoạn nào — gồm 84 file PE thu ngày 17–18/8/2026, sau khi huấn luyện đã hoàn tất, và đã đối chiếu toàn bộ SHA-256 với 26.243 hash trong dự án, **không có mẫu nào trùng**.
>
> Kết quả: recall của mô hình ảnh tụt từ 0,985 xuống 0,845 — mất 14 điểm. ClamAV mất hơn 50 điểm, LightGBM mất 23 điểm.
>
> **Kết luận trung thực của nhóm là: con số 0,98–0,99 đo trên tập test cùng nguồn với tập huấn luyện nên được đọc như một CẬN TRÊN, chứ không phải hiệu năng vận hành kỳ vọng.** Nhóm ghi rõ điều này trong báo cáo."

### C.2 "Có so sánh với phương pháp đã được công nhận không?"
> "Dạ có. Nhóm so với hai phương pháp đại diện cho hai hướng chủ đạo: **ClamAV** cho hướng signature-based, và một mô hình **kiểu EMBER + LightGBM** cho hướng feature-engineering.
>
> Nhóm không chạy được trên benchmark EMBER gốc vì lý do pháp lý — EMBER chỉ phát hành vector đặc trưng và hash, không phát hành file thực thi, mà pipeline của nhóm bắt buộc phải đọc byte thô. BODMAS và SOREL-20M cũng vậy. Nên nhóm **đảo ngược phép so sánh**: cài đặt lại phương pháp của benchmark rồi chạy trên dữ liệu của nhóm, cùng tập test 2.163 mẫu.
>
> Trên tập test nội bộ: LightGBM F1 = 0,9928, mô hình ảnh 0,9841, ClamAV 0,8338. **Feature-engineering thắng 0,87 điểm.**
> Trên tập ngoài URLhaus: thứ tự **đảo ngược** — mô hình ảnh recall 0,845, LightGBM 0,762, ClamAV 0,214.
>
> Nhóm không kết luận rằng biểu diễn ảnh tổng quát hóa tốt hơn. Nhóm kết luận rằng **mọi phương pháp đều mất độ chính xác trên dữ liệu ngoài, và mức mất phụ thuộc vào việc phương pháp đó dựa nhiều đến đâu vào cấu trúc PE đã parse — thứ mà packing xóa đi.**"

### C.3 "Vì sao mô hình feature-based mất nhiều hơn?"
> "Vì nhóm đã đo được nó phụ thuộc vào cái gì. Khi bỏ dần từng nhóm đặc trưng: chỉ giữ **92 đặc trưng header và data directory** đã đạt F1 = 0,9924, gần bằng mô hình đủ 1.273 đặc trưng (0,9928).
>
> Mà packer thì **viết lại đúng những trường đó**: entry point chuyển vào stub giải nén, tên và kích thước section không còn mô tả chương trình thật, bảng import co lại còn vài hàm. Các giá trị này rơi vào vùng mà cây quyết định chưa từng gặp lúc train, mà gradient boosting thì **không ngoại suy được ngoài vùng đã thấy**.
>
> Mô hình ảnh mất ít hơn vì nó đọc byte thô — khối nén vẫn là một chuỗi byte và vẫn tạo ra texture nhìn thấy được. **Thông tin đổi dạng chứ không biến mất.** Số liệu ủng hộ: 67% mẫu URLhaus có entropy > 7 bit, so với 25% ở malware tập train."

### C.4 "Nhóm RAT-collection có accuracy thấp hơn 8–9 điểm, giải thích thế nào?"
> "Nhóm phát hiện chênh lệch này ngay từ baseline và đã điều tra. Giả thuyết đầu tiên là nhiễu nhãn, vì nhãn RAT ban đầu lấy từ tên thư mục builder. Nhưng nhóm đã xác minh **từng mẫu** với VirusTotal và đã sửa 2.447 mẫu gán nhãn sai. **Chênh lệch vẫn còn sau khi làm sạch.**
>
> Nên nguyên nhân nằm ở **bản thân dữ liệu chứ không phải ở nhãn**: các builder RAT thương mại dùng sinh stub động, packing đa hình và làm rối resource section — tạo ra cấu trúc byte **giống hệt** phần mềm hợp pháp được pack như installer hay tiện ích thương mại được bảo vệ. Trong một ảnh byte tĩnh, hai thứ đó **trông giống nhau thật**.
>
> Nhóm báo cáo đây là một **hạn chế**, không phải vấn đề đã giải quyết. Nhưng nó cũng là một kết quả âm tính có giá trị: nó chỉ ra một nhóm mẫu cụ thể, tái lập được, mà phân tích ảnh tĩnh yếu — đúng loại phát hiện mà việc báo cáo accuracy theo từng nguồn được thiết kế để phơi bày, và mà accuracy tổng đã che giấu."

### C.5 "Vì sao không dùng data augmentation?"
> "Vì với ảnh byte thì augmentation **không hợp lệ về mặt ngữ nghĩa**. Lật ngang một ảnh byte tức là đảo ngược thứ tự byte trong file — file kết quả không còn là một PE hợp lệ. Xoay, cắt ngẫu nhiên, đổi màu cũng vậy: chúng phá vỡ đúng cái cấu trúc tuyến tính mà mô hình cần học. Nhóm kiểm soát overfitting bằng early stopping và class weighting, và các đường cong huấn luyện ở Hình 4.5 cho thấy không có kiến trúc nào có validation loss tăng trong khi training loss giảm."

### C.6 "Nhãn silver standard có làm kết quả kém tin cậy không?"
> "Dạ có ảnh hưởng và nhóm ghi rõ trong phần hạn chế. Nhãn họ và nhãn hành vi đến từ đồng thuận đa engine tự động, không phải reverse engineering thủ công, nên chúng mang theo sai số của các engine phía sau.
>
> Nhóm bù lại bằng ba cách: một, quy tắc quyết định nhãn được áp dụng **theo cả hai chiều** — vừa hạ nhãn malware sai thành benign, vừa loại benign thực ra là độc — nên không thể nói nhóm chỉ sửa lỗi một phía. Hai, các mẫu mập mờ (1–4 engine) bị **loại bỏ** chứ không đoán bừa — 1.095 mẫu. Ba, nhóm **huấn luyện lại từ đầu** toàn bộ thí nghiệm trên nhãn sạch và **hủy toàn bộ kết quả cũ**.
>
> Một minh chứng cho thấy việc này quan trọng đến mức nào: vòng thí nghiệm chạy **trước** khi làm sạch nhãn chỉ tìm ra **1 trên 15 cặp** có ý nghĩa thống kê, và nó rơi vào cấu hình gray×3 không quan trọng. Sau khi làm sạch nhãn, kết luận đổi hoàn toàn."

### C.7 "Điểm mới của đề tài so với Nataraj 2011 là gì?"
> "Ba điểm. Một là **biểu diễn**: thay vì một kênh xám (hoặc nhân bản nó ba lần), nhóm dùng ba kênh mang thông tin thực sự khác nhau, và **chứng minh bằng ablation** rằng nhân bản kênh không thêm gì còn entropy thì có — kèm p-value.
>
> Hai là **phạm vi**: Nataraj làm phân loại họ trên tập chỉ có malware; nhóm làm cả detection nhị phân (cần tập benign nên phải tự xây dữ liệu), phân loại 16 họ, và suy luận 6 hành vi đa nhãn, cộng với open-set recognition không cần huấn luyện lại.
>
> Ba là **phương pháp đánh giá**: mọi tham số thiết kế đều được kiểm chứng bằng thí nghiệm có kiểm soát, 78 lần huấn luyện, 3 seed mỗi cấu hình, t-test bắt cặp, báo cáo accuracy theo từng nguồn dữ liệu, và kiểm chứng trên một repository độc lập thu thập sau khi train xong."

### C.8 "Hạn chế lớn nhất của đề tài?"
> "Nhóm liệt kê tám hạn chế trong báo cáo. Ba cái nhóm cho là quan trọng nhất:
>
> **Một — phương pháp thuần tĩnh.** Nhóm không bao giờ chạy file, nên bất cứ thứ gì chỉ lộ ra lúc runtime đều nằm ngoài tầm với. Kênh entropy và ASCII **làm cho vùng bị pack nhìn thấy được, nhưng không gỡ pack**.
>
> **Hai — chưa đánh giá theo thời gian.** Tập test được chia ngẫu nhiên chứ không chia theo mốc thời gian, nên nhóm không đo được mô hình xuống cấp thế nào khi mã độc tiến hóa.
>
> **Ba — power thống kê hạn chế.** Chỉ 3 seed mỗi cấu hình. Vì vậy nhóm **cố ý không** chạy kiểm định trên trục kênh và chỉ tuyên bố Finding 1 là 'xu hướng được dữ liệu ủng hộ' chứ không phải kết luận đã kiểm định.
>
> Ngoài ra còn: ranh giới không gian bị phá do cuộn theo chiều rộng cố định, trung bình theo khối 256 byte làm mượt mất các bất thường nhỏ, source bias còn tồn dư ở nhóm RAT, nhãn silver, và phạm vi so sánh giới hạn ở 50 chương trình phân biệt từ một repository trong hai ngày."

### C.9 "Hướng phát triển tiếp theo?"
> "Bảy hướng, trong đó bốn hướng gắn trực tiếp với các hạn chế vừa nêu:
> - **Cửa sổ đa tỉ lệ** cho kênh thống kê — tính entropy ở nhiều kích thước cửa sổ để tín hiệu không bị mất khi hạ độ phân giải
> - **Xử lý source bias của RAT**
> - **Đánh giá theo thời gian** — chia train/test theo mốc thời gian thật
> - **Khung phân tích lai** — kết hợp đặc trưng tĩnh dạng ảnh với đặc trưng động
> - **Open-set mạnh hơn** — hiện AUROC 0,89, còn 20% báo động giả
> - **Kiến trúc thế hệ mới** — ViT, ConvNeXt
> - **Mở rộng phạm vi dữ liệu và học liên tục**"

### C.10 "Vì sao chọn cửa sổ 256 byte mà không phải kích thước khác?"
> "256 byte tương ứng với một sector nhỏ và đủ mẫu để histogram 256 giá trị có ý nghĩa thống kê — nếu cửa sổ nhỏ hơn 256 thì không thể quan sát đủ các giá trị byte để ước lượng entropy đáng tin.
>
> Tuy nhiên nhóm thừa nhận đây **chưa phải tham số đã tối ưu bằng thí nghiệm** — khác với native width và resolution vốn đã được quét. Nhóm cũng đã đo được hệ quả của nó: vì cả hai kênh thống kê đều **hằng số từng khối 256 byte**, khi hạ ảnh từ 448 xuống 224 thì các dải bị trộn trung bình và tín hiệu bị làm mượt — đây chính là lý do kênh entropy chỉ giúp ở 448² mà không giúp ở 224². Vì vậy **cửa sổ đa tỉ lệ là hướng đầu tiên trong Future Work**."

---

# PHẦN D — CHECKLIST TRƯỚC KHI LÊN BẢO VỆ

**Con số phải thuộc lòng**

| Nội dung | Con số |
|---|---|
| Dataset thô → sạch | 27.340 → **26.241** (17.969 malware + 8.272 benign) |
| Mẫu bị sửa nhãn | **2.447** relabel + 1.095 drop + 4 benign drop |
| Tập test detection | 2.163 mẫu (1.256 malware + 907 benign) |
| Tổng số lần huấn luyện | **78 runs** |
| 3 seed cố định | 42, 123, 2026 |
| **Detection tốt nhất** | DenseNet121 · **F1 = 0,9815 ± 0,0018** · ROC-AUC 0,9952 |
| **Family tốt nhất** | VGG16 macro-F1 0,8941 (DenseNet 0,8911 với 1/19 tham số) · top-3 0,971 |
| **Behavior** | macro-F1 **0,838** · mAP 0,904 · macro-AUC 0,951 |
| **Open-set** | Mahalanobis AUROC 0,8941 · FPR@95TPR **0,2033** (baseline 0,687) |
| **Ô lưới tốt nhất** | +entropy @ 448² = **0,9836** |
| **Native width** | **448** (448 vs 512: p = 0,0387 ·  224 vs 448: p = 0,280) |
| Tập ngoài URLhaus | 84 mẫu · 50 chương trình phân biệt · recall ảnh **0,845** vs LightGBM 0,762 vs ClamAV 0,214 |
| Phần cứng | RTX 4060 8 GB (cấu hình 448 chạy trên Google Colab) |
| Siêu tham số | AdamW · lr 1×10⁻⁴ · cosine annealing · batch 32 @ 224 · max 30 epoch · patience 6 · mixed precision · **không augmentation** |

**Ba câu "cứu nguy" khi bí**
1. *"Dạ, chi tiết đó nhóm em có trình bày ở mục [X] trong báo cáo, em xin phép tóm tắt ý chính ạ…"*
2. *"Dạ đây là một hạn chế nhóm em có ghi nhận trong phần Limitations, và nhóm đã đề xuất hướng xử lý ở Future Work ạ."*
3. *"Dạ điểm này nhóm em chưa kiểm chứng bằng thực nghiệm nên em xin không khẳng định, nhưng theo lý thuyết thì…"*

**Nguyên tắc vàng**
> Đề tài này mạnh nhất ở chỗ **trung thực về giới hạn của chính nó**. Khi bị hỏi khó, đừng phòng thủ — hãy chỉ ra rằng nhóm **đã tự phát hiện và đã đo** vấn đề đó. Đó chính là điều làm nên chất lượng của một khóa luận nghiên cứu.

---

*File này được tạo từ Thesis_Report.pdf (75 trang) và PPT_FINAL_REPORT.pdf (46 slide).*
