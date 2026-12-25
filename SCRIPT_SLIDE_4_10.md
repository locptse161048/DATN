# HAI SLIDE BỔ SUNG — MỤC 4.10
## So sánh với các phương pháp phát hiện đã được công nhận

**Nguồn:** Thesis §4.10 (trang 52–58) · Bảng 4.16, 4.17, 4.18, 4.19
**Vị trí đề xuất trong bộ slide:** chèn **sau slide 39** (kết quả Family) và **trước slide 40** (Demo Prototype) — đánh số mới là **slide 40 và 41**, các slide sau dời xuống.
**Tổng thời lượng:** ~2 phút 10 giây

---

## Vì sao nên có hai slide này

Bộ slide hiện tại so sánh **các cấu hình ảnh với nhau** — kênh nào tốt hơn, độ phân giải nào, backbone nào. Nhưng nó **chưa trả lời được câu hỏi mà hội đồng gần như chắc chắn sẽ hỏi**: *"Vậy phương pháp của các em có tốt hơn cách người ta vẫn làm không?"*

Hai slide này trả lời câu đó — và trả lời một cách trung thực, kể cả ở chỗ nhóm **thua**. Đó chính là điểm mạnh: một kết quả thừa nhận mình thua ở đâu thì đáng tin hơn hẳn một kết quả chỉ toàn con số đẹp.

---
---

# SLIDE A — "COMPARISON WITH ESTABLISHED METHODS"

## 1. Nội dung đặt lên slide

**Tiêu đề:** `COMPARISON WITH ESTABLISHED METHODS`
**Phụ đề nhỏ phía dưới tiêu đề:** `Internal test set — 2,163 samples (1,256 malware / 907 benign)`

**Khối trái — hai đối thủ so sánh** *(3 dòng ngắn)*

```
Two dominant alternatives in practice

• ClamAV — signature-based
  most widely deployed open-source AV engine

• EMBER-style + LightGBM — feature engineering
  1,273 static features, gradient boosting
```

**Khối phải — bảng kết quả** *(bảng chính của slide)*

| Method | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|
| ClamAV (signature) | 1.0000 | 0.7150 | 0.8338 | — |
| EMBER-style + LightGBM | 0.9921 | 0.9936 | **0.9928** ★ | 0.9996 |
| **3-channel image (ours)** | 0.9833 | 0.9849 | 0.9841 | 0.9947 |

**Dòng chú thích chân slide** *(chữ nhỏ, quan trọng — đừng bỏ)*

```
Same test set for all three methods · image row = the exact DenseNet121
checkpoint delivered (seed 42) · EMBER could not be run directly: it
distributes feature vectors and hashes only, not the executable files
```

**Một dòng kết luận in đậm, đặt dưới bảng**

```
ClamAV misses 28.5% of malware (358 / 1,256)
→ this is why machine learning is needed at all
```

💡 *Gợi ý bố cục Canva: chia đôi 40/60. Bên trái là hai gạch đầu dòng, bên phải là bảng. Tô nhẹ dòng cuối của bảng (dòng của nhóm). Đừng tô đỏ dòng LightGBM — nó thắng, và nhóm sẽ nói thẳng chuyện đó.*

---

## 2. Script thuyết trình — Slide A

⏱ **65 giây**

🎤 "Tất cả thí nghiệm từ đầu tới giờ đều so sánh **cấu hình ảnh này với cấu hình ảnh khác**. Cách làm đó trả lời được câu hỏi *thiết lập nào tốt nhất bên trong phương pháp của nhóm*, nhưng **không** trả lời được câu hỏi *bản thân phương pháp này có cạnh tranh được không*. Slide này lấp chỗ trống đó.

Nhóm so sánh với hai phương pháp đại diện cho hai hướng chủ đạo trong thực tế: **ClamAV** cho hướng dựa trên chữ ký, và một mô hình **kiểu EMBER kết hợp LightGBM** cho hướng đặc trưng thủ công.

Xin nói rõ một điều về phương pháp luận. Cách chuẩn để định vị công trình này là chạy trên benchmark EMBER. Nhóm **không làm được**, vì lý do pháp lý: EMBER chỉ phát hành **vector đặc trưng và mã băm**, không phát hành file thực thi. Mà pipeline của nhóm bắt buộc phải đọc byte thô. BODMAS và SOREL-20M cũng vướng đúng như vậy. Nên nhóm **đảo ngược phép so sánh**: cài đặt lại phương pháp của benchmark rồi chạy trên dữ liệu của nhóm, trên **cùng một tập test 2.163 mẫu**.

Kết quả có ba điều đáng nói.

**Thứ nhất, mô hình đặc trưng thắng.** F1 của nó là 0,9928 so với 0,9841 của mô hình ảnh — hơn 0,87 điểm, và khoảng cách này **lớn hơn hẳn dao động giữa các seed**, nên đây là khác biệt thật chứ không phải nhiễu. Kết quả này thống nhất với literature: đặc trưng PE thiết kế thủ công kết hợp gradient boosting vẫn rất mạnh cho phân tích tĩnh.

**Thứ hai, ClamAV bỏ sót 28,5% mã độc** — 358 trên 1.256 mẫu. Đây là bằng chứng rõ ràng nhất trong cả khóa luận cho câu hỏi *vì sao cần đến machine learning*.

**Thứ ba**, và nhóm xin chủ động nói ra vì nó dễ bị hiểu nhầm: ClamAV có precision tuyệt đối 1,0000, nhìn như một ưu điểm nhưng thực ra **không phải**. Tập lành tính của nhóm gồm file hệ thống Windows và phần mềm phổ biến — **không hãng antivirus nào dám báo động giả trên những file đó**, vì làm vậy là làm hỏng máy khách hàng. Nếu tập lành tính chứa phần mềm hợp pháp hiếm, được pack hoặc tự biên dịch, thì precision của **cả ba phương pháp** đều sẽ kém đẹp hơn nhiều."

💡 **Ghi chú cho người trình bày**
> Đừng né chuyện thua. Nói *"mô hình đặc trưng thắng"* bằng giọng bình thường, không ngập ngừng. Slide sau sẽ lật lại — và cú lật đó chỉ có sức nặng nếu ở đây bạn thừa nhận sòng phẳng.

---
---

# SLIDE B — "EXTERNAL VALIDATION"

## 1. Nội dung đặt lên slide

**Tiêu đề:** `EXTERNAL VALIDATION — URLhaus`
**Phụ đề nhỏ:** `84 PE files collected 17–18 Aug 2026, after training · 0 hash overlap with the 26,243 in-project hashes`

**Bảng chính** *(recall, vì URLhaus không phát hành file lành tính)*

| | ClamAV | LightGBM | 3-channel image |
|---|---|---|---|
| Recall — internal test | 0.715 | 0.994 | 0.985 |
| **Recall — external** | **0.214** | **0.762** | **0.845** |
| Sụt giảm | −50.1 pts | −23.2 pts | **−14.0 pts** |
| Excluding ConnectWise | 0.261 | 0.928 | 0.942 |

**Khối phụ bên phải — vì sao mọi phương pháp đều tụt** *(bảng nhỏ, trích Bảng 4.19)*

| Sample set | Mean entropy | Share > 7 bits |
|---|---|---|
| Malware, training data | 6.16 | 25% |
| URLhaus, external | 6.69 | **67%** |

```
Two-thirds of external samples are packed,
against a quarter of the training malware.
```

**Dòng kết luận in đậm, đặt cuối slide** *(đây là câu quan trọng nhất của cả hai slide)*

```
The conclusion is NOT that one representation generalises better.
It is that accuracy measured on a test set drawn from the same
collection as the training data substantially OVERSTATES operational
performance — for every method examined.
```

💡 *Gợi ý bố cục Canva: bảng recall chiếm ~60% bên trái, bảng entropy nhỏ bên phải. Dòng kết luận đặt trong một khung riêng chạy hết chiều ngang phía dưới, nền tối chữ sáng — để nó trông như một tuyên bố, không phải một gạch đầu dòng.*

---

## 2. Script thuyết trình — Slide B

⏱ **65 giây**

🎤 "Một tập test lấy cùng nguồn với tập huấn luyện thì chia sẻ đặc điểm với nó: cùng repository, cùng giai đoạn thu thập, cùng tỉ lệ file bị pack. Điểm cao trên tập đó chứng minh mô hình học được quy luật chứ không học thuộc lòng — nhưng **không** cho biết mô hình xử sự ra sao trên dữ liệu khác thành phần.

Nhóm kiểm chứng điều đó bằng một tập ngoài từ **URLhaus** — repository chưa dùng ở bất kỳ giai đoạn nào. Thu ngày 17 và 18 tháng 8 năm 2026, **sau khi huấn luyện đã hoàn tất**, được 84 file PE. Nhóm đối chiếu toàn bộ SHA-256 với 26.243 mã băm trong dự án: **không mẫu nào trùng**.

Kết quả **đảo ngược thứ tự** so với slide trước. Trên dữ liệu ngoài, mô hình ảnh đạt recall 0,845, còn LightGBM 0,762.

Nhưng trước khi rút kết luận, xin ghi nhận hai điểm.

**Một, ClamAV sụp đổ** — recall từ 0,715 xuống 0,214, mất hơn 50 điểm. Nguyên nhân là **độ trễ chữ ký**: mẫu trong tập nội bộ đã lưu hành đủ lâu để có chữ ký, còn mẫu URLhaus **đang được phát tán ngay lúc thu thập** và hầu hết chưa có chữ ký nào.

**Hai, và đây mới là phát hiện quan trọng nhất của cả mục này: cả hai phương pháp machine learning đều mất rất nhiều.** LightGBM mất 23 điểm, mô hình ảnh mất 14 điểm. Nghĩa là **con số 0,98 đến 0,99 đo trên tập nội bộ đang nói quá** so với hiệu năng thực trước mã độc đang lưu hành.

Vì sao lại tụt? Bảng bên phải giải thích. **Hai phần ba mẫu ngoài bị pack**, so với chỉ một phần tư ở dữ liệu huấn luyện. Packing viết lại đúng những trường mà mô hình đặc trưng dựa vào nhiều nhất — nhóm đo được rằng **chỉ 92 đặc trưng header và data directory đã đạt F1 0,9924**, gần bằng mô hình đủ 1.273 đặc trưng. Mà packer thì thay đổi hết những trường đó, đẩy chúng vào vùng giá trị cây quyết định chưa từng gặp, và **gradient boosting không ngoại suy được ra ngoài vùng đã thấy**. Mô hình ảnh mất ít hơn vì nó đọc byte thô: khối nén vẫn là một chuỗi byte và vẫn tạo ra texture nhìn thấy được — **thông tin đổi dạng chứ không biến mất**.

Và đây là kết luận nhóm cho là đúng mực nhất: **không phải cách biểu diễn này tổng quát hóa tốt hơn cách kia.** Mà là: **độ chính xác đo trên tập test cùng nguồn với tập huấn luyện nói quá về hiệu năng vận hành — với mọi phương pháp** — và mức nói quá phụ thuộc vào việc phương pháp đó dựa nhiều đến đâu vào cấu trúc PE đã parse, thứ mà packing xóa đi."

💡 **Ghi chú cho người trình bày**
> Câu cuối là câu đáng giá nhất trong toàn bộ hai slide. Nói chậm lại, dừng nửa nhịp trước chữ *"với mọi phương pháp"*. Đây là loại kết luận mà hội đồng chấm cao: nhóm có mọi động cơ để tuyên bố "chúng em thắng", nhưng lại chọn phát biểu điều mà dữ liệu thực sự ủng hộ.

---
---

# PHỤ LỤC — SỐ LIỆU DỰ PHÒNG CHO Q&A

*Phần này KHÔNG lên slide. Chỉ để trả lời khi bị hỏi sâu.*

## A. Nhóm ConnectWise — chỗ khó nhất

**Nếu bị hỏi:** *"Vì sao phải tách riêng ConnectWise ra khỏi kết quả?"*

> "Dạ, 15 trong 84 mẫu ngoài là **ConnectWise ScreenConnect** — phần mềm quản trị từ xa thương mại, hợp pháp và **có chữ ký số hợp lệ**. Kẻ tấn công dùng kỹ thuật **Authenticode stuffing**: chèn dữ liệu cấu hình, gồm cả địa chỉ máy chủ trung gian của chúng, vào một vùng trong cấu trúc chữ ký **mà vẫn không làm chữ ký mất hiệu lực**. File vẫn được ConnectWise ký hợp lệ trong khi đã được cấu hình để phục vụ kẻ tấn công. Nhãn mã độc là **chính đáng**, không phải nhãn sai.
>
> Vì sao phân tích tĩnh không bắt được? Vì **kích thước của phần khác biệt**. Cấu hình chèn vào chỉ vài trăm byte, trong một file từ 312 KB đến 5,6 MB. Sau khi cuộn ở chiều rộng 448 rồi resize về 224×224, vùng đó chiếm **chưa tới một hàng pixel**. Tín hiệu phân biệt **có tồn tại, nhưng nằm dưới độ phân giải của cách biểu diễn**. Đây là **giới hạn của phương pháp, không phải lỗi của nhãn**.
>
> Cả ba phương pháp đều làm rất tệ trên nhóm này — ClamAV 0/15, LightGBM 0/15, mô hình ảnh 6/15 — và **toàn bộ khác biệt giữa hai phương pháp ML đến từ đúng nhóm này**. Bỏ nó ra thì mô hình ảnh bắt 65/69 và mô hình đặc trưng 64/69, tức là **hòa nhau**. Nhóm báo cáo cả hai con số chứ không chỉ con số có lợi."

**Chi tiết 6 mẫu bắt được:** cả 6 đều có entropy **trên 7 bit** — chúng đã bị pack lại sau khi sửa. Còn 9 mẫu bỏ sót thì **không pack**, entropy khoảng 5,3. **Ranh giới chia đúng tại mốc 7 bit.** Nghĩa là mô hình **không hề nhận ra cấu hình độc hại** — nó chỉ đang phản ứng với **sự hiện diện của packing**.

## B. Tính độc lập của 84 mẫu ngoài

**Nếu bị hỏi:** *"84 mẫu có đủ để kết luận không?"*

> "Dạ không, và nhóm nói rõ điều đó. Thực ra **84 mẫu không phải 84 chương trình độc lập**. Khi gom các mẫu có ảnh giống nhau trên 0,999 về cosine và chênh lệch kích thước dưới 5%, tập rút lại còn **50 chương trình phân biệt**. Nhóm lớn nhất là 16 mẫu CoinMiner; tám mẫu ConnectWise chênh nhau **chỉ 8 byte** — đủ để mỗi mẫu có một SHA-256 khác nhau và thoát khỏi bước khử trùng lặp theo hash.
>
> Điều này có một mặt lợi và một mặt hại. **Mặt lợi:** quyết định của mô hình **nhất quán trong từng nhóm, không có ngoại lệ** — 16 trên 16, 6 trên 6, 8 trên 8, 0 trên 8. Thay vài chục byte cấu hình không làm đổi phán quyết, mà đó chính là hành vi cần có để đối phó với các họ mã độc sinh ra hàng loạt biến thể nhỏ nhằm né chữ ký. **Mặt hại:** sai số cũng tương quan theo nhóm, nên cỡ mẫu hiệu dụng cho khoảng tin cậy là **50 chứ không phải 84**. Tính theo chương trình phân biệt, recall là **44 trên 50, tức 0,880**.
>
> Nhóm cũng lưu ý về CoinMiner: cả hai phương pháp ML đều bắt trọn 23/23, và CoinMiner là loại **hoàn toàn vắng mặt trong dữ liệu huấn luyện** — nên đây là dấu hiệu tổng quát hóa vượt ra ngoài các họ đã thấy. Nhưng 23 mẫu đó chỉ là **3 chương trình phân biệt**, và mô hình đặc trưng cũng đạt đúng kết quả, nên **không thể coi đây là ưu thế riêng của biểu diễn ảnh**."

## C. Bảng ablation đặc trưng (Bảng 4.17) — vì sao LightGBM dễ tổn thương với packing

| Tập đặc trưng | Số chiều | F1 |
|---|---|---|
| Đầy đủ | 1.273 | 0,9928 |
| Bỏ header & data directory | 1.181 | 0,9877 |
| Chỉ đặc trưng nội dung | 532 | 0,9849 |
| **Chỉ header & data directory** | **92** | **0,9924** |

> Dòng cuối là dòng thông tin nhất: **92 đặc trưng** — chỉ mô tả PE header và kích thước các data directory — đạt F1 0,9924, tức chỉ kém mô hình đủ 1.273 đặc trưng **0,0004**. Gần như toàn bộ độ chính xác của phương pháp đặc trưng đến từ **một nhúm khai báo cấu trúc nằm ở đầu file**, chứ không phải từ nội dung byte.
>
> Mà packer thì viết lại đúng những trường đó: entry point chuyển vào stub giải nén, tên và kích thước section không còn mô tả chương trình thật, bảng import co lại còn vài hàm mà stub cần để nạp phần còn lại lúc chạy.

## D. Bảng entropy đầy đủ (Bảng 4.19)

| Tập mẫu | Entropy trung bình | Tỉ lệ > 7 bit |
|---|---|---|
| Benign, tập huấn luyện | 5,42 | 1% |
| Malware, tập huấn luyện | 6,16 | 25% |
| URLhaus, tập ngoài | 6,69 | 67% |
| URLhaus, **mô hình bắt được** | 6,90 | 77% |
| URLhaus, **mô hình bỏ sót** | 5,56 | 8% |

⚠️ **Rủi ro nhóm chủ động thừa nhận:** entropy trên 7 bit xuất hiện ở **25% malware nhưng chỉ 1% benign** trong dữ liệu huấn luyện. Đây là tương quan rất mạnh mà mô hình **có thể đã học như một đường tắt**, kéo theo rủi ro báo động giả trên **phần mềm hợp pháp có pack** — installer, ứng dụng thương mại được bảo vệ bản quyền. Vì tập ngoài **không có file lành tính** nên rủi ro này **chưa đo được**.

Hai thí nghiệm sẽ giải quyết dứt điểm câu hỏi đó, và nhóm đã ghi vào Future Work:
1. Chạy tập ngoài với cấu hình **gray1** — cấu hình không có kênh entropy. Nếu recall không giảm nhiều thì nghi ngờ về đường tắt được giảm bớt.
2. Đo tỉ lệ báo động giả trên một tập **benign đã cố tình pack**.

## E. Một luận điểm nhóm CHỦ ĐỘNG bác bỏ

**Nếu bị hỏi:** *"Ưu điểm của phương pháp ảnh là không cần parse cấu trúc PE, đúng không?"*

> "Dạ về nguyên tắc thì đúng, nhưng **nhóm không dùng nó làm luận điểm**, vì đã đo và thấy nó **không đáng kể trong thực tế**. Trên tập test 2.163 mẫu, **chỉ 3 mẫu không parse được** — tức 0,14%. Lợi thế đó có thật nhưng quá nhỏ để đưa vào phần đóng góp.
>
> Hai ưu điểm nhóm **thực sự** khẳng định là: **không cần đặc trưng thiết kế thủ công**, và **suy giảm ít hơn dưới dịch chuyển phân phối** như đã đo được ở đây."

## F. Về chính phần cài đặt lại EMBER

**Nếu bị hỏi:** *"Cài đặt lại có trung thực với EMBER gốc không?"*

> "Dạ nhóm cài đặt lại **rút gọn**, và nói rõ điều đó trong báo cáo. Nó sinh ra **1.273 đặc trưng** thay vì 2.381 của bản gốc, và dùng thư viện **pefile** thay cho LIEF. Phần rút gọn nằm ở chỗ dùng bảng băm nhỏ hơn cho các đặc trưng import và export.
>
> Các **nhóm đặc trưng thì giữ nguyên như thiết kế gốc**: histogram giá trị byte, histogram byte-entropy, thống kê chuỗi in được, thuộc tính file tổng quát, trường PE header, thuộc tính section, hàm import/export, và kích thước data directory.
>
> Vì là bản rút gọn nên kết quả phải được đọc là **đại diện cho hướng feature-engineering**, chứ **không phải là tái lập chính EMBER**. Nhóm cũng đối xử công bằng: ngưỡng quyết định của LightGBM được chọn trên tập validation rồi **giữ nguyên** khi áp lên tập test, nên không có thông tin nào từ tập test rò rỉ vào việc chọn ngưỡng."

---

# CHECKLIST SỐ LIỆU CHO HAI SLIDE NÀY

| Nội dung | Con số |
|---|---|
| Tập test nội bộ | 2.163 mẫu (1.256 malware + 907 benign) |
| F1 nội bộ | ClamAV **0,8338** · LightGBM **0,9928** · Ảnh **0,9841** |
| ClamAV bỏ sót | **28,5%** = 358/1.256 |
| Tập ngoài URLhaus | **84** file PE · thu **17–18/8/2026** · **0** hash trùng trong 26.243 |
| Recall ngoài | ClamAV **0,214** · LightGBM **0,762** · Ảnh **0,845** |
| Mức sụt | **−50,1** · **−23,2** · **−14,0** điểm |
| Bỏ nhóm ConnectWise | LightGBM **0,928** · Ảnh **0,942** (hòa) |
| ConnectWise | 15 mẫu · ảnh 6/15 · hai bên còn lại 0/15 |
| Chương trình phân biệt | **50** (không phải 84) · recall theo chương trình **44/50 = 0,880** |
| Đặc trưng header-only | **92** chiều → F1 **0,9924** |
| Entropy > 7 bit | train malware **25%** · benign **1%** · URLhaus **67%** |
| Mẫu không parse được PE | **3/2.163 = 0,14%** |

---

*Tài liệu bổ sung cho `SCRIPT_BAO_VE.md` — trích từ Thesis_Report.pdf §4.10, trang 52–58.*
