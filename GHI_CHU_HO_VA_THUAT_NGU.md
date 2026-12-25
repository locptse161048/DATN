# GHI CHÚ: 16 HỌ MÃ ĐỘC & HAI THUẬT NGỮ KỸ THUẬT

**Tài liệu đi kèm** `SCRIPT_BAO_VE.md` và `GIAI_THICH_CONG_THUC.md`
**Đề tài:** Malware Detection using Image-based Deep Learning Techniques — Nhóm GSU26IA09

> **Dùng khi nào**
> **Phần 1** — hội đồng chỉ vào slide 37 hoặc 43 và hỏi *"NjRat là gì?"*, *"Emotet làm gì?"*. Mỗi họ có một câu trả lời 15 giây.
> **Phần 2** — giải thích hai cụm từ xuất hiện trong script mà dễ bị hỏi lại: **class weight** (slide 16) và **residual** (slide 10).

---
---

# PHẦN 1 — 16 HỌ MÃ ĐỘC TRONG BÀI TOÁN PHÂN LOẠI

## 1.1 — Vì sao chia thành hai nhóm

16 lớp ở slide 37 **không** đến từ một nguồn duy nhất. Chúng gồm **hai nhóm có bản chất khác nhau**, và biết điều này giúp trả lời nhiều câu hỏi cùng lúc:

| Nhóm | Số lớp | Nguồn | Đặc điểm |
|---|---|---|---|
| **Họ thông thường** | 8 | figshare + MalwareBazaar | Các họ mã độc "cổ điển", mỗi họ một dòng code riêng |
| **Nhánh con RAT** | 8 | Ultimate-RAT-Collection | Đều là công cụ điều khiển từ xa, **nhiều nhánh chia sẻ code với nhau** |

⚠️ **Quyết định thiết kế đáng nói:** nhóm **không** giữ "RAT" làm một lớp duy nhất mà **tách thành 8 nhánh con**. Kết quả cho thấy quyết định này đúng — mô hình vẫn phân tách được hầu hết (XWorm F1 = 0,9633, LiberiumRat = 0,9524) dù chúng chia sẻ nguồn gốc code.

---

## 1.2 — Tám họ thông thường

### Zbot (còn gọi Zeus)
**Loại:** Trojan ngân hàng · **Xuất hiện:** 2007 · **Train/Val/Test:** 700 / 150 / 150

Một trong những trojan ngân hàng nổi tiếng nhất lịch sử. Nó nằm chờ trong máy nạn nhân, và khi người dùng mở trang ngân hàng trực tuyến thì **chèn thêm trường nhập liệu vào chính trang web đó** (kỹ thuật web-inject) hoặc **bắt dữ liệu form trước khi được mã hóa** (form-grabbing) để lấy tài khoản, mật khẩu, mã OTP.

Mã nguồn Zeus **bị rò rỉ năm 2011**, dẫn tới hàng loạt biến thể phái sinh như Citadel và Gameover Zeus. Đây là lý do họ này có rất nhiều mẫu và rất đa dạng về hình dạng byte.

> 🎤 *"Zbot hay Zeus là trojan ngân hàng kinh điển, đánh cắp thông tin đăng nhập bằng cách chèn trường giả vào trang ngân hàng. Mã nguồn rò rỉ năm 2011 nên có rất nhiều biến thể."*

### Winwebsec
**Loại:** Phần mềm diệt virus giả (rogue AV / scareware) · **Train/Val/Test:** 700 / 150 / 150

Giả làm một phần mềm bảo mật. Nó hiện cảnh báo giả rằng máy đang nhiễm hàng chục virus, rồi **đòi tiền để "gỡ bỏ"** — trong khi thực tế không có virus nào. Đây là mã độc kiếm tiền bằng **lừa đảo tâm lý** chứ không phải bằng kỹ thuật xâm nhập.

Vì phải trưng ra giao diện đồ họa giả mạo, họ này thường **mang nhiều tài nguyên hình ảnh và chuỗi ký tự** — đặc điểm nhìn thấy được ở kênh ASCII của nhóm.

> 🎤 *"Winwebsec là antivirus giả — hiện cảnh báo nhiễm virus không có thật rồi đòi tiền gỡ bỏ."*

### Mediyes
**Loại:** Trojan gian lận nhấp chuột (click fraud) · **Train/Val/Test:** 700 / 150 / 150

Chặn và chuyển hướng kết quả tìm kiếm của nạn nhân để hưởng tiền quảng cáo. Điểm đáng chú ý về mặt an ninh: các mẫu Mediyes từng được **ký bằng chứng chỉ số đánh cắp** của một công ty hợp pháp, khiến hệ điều hành tin tưởng.

> 🎤 *"Mediyes gian lận nhấp chuột, chuyển hướng kết quả tìm kiếm để ăn tiền quảng cáo. Đáng chú ý vì từng dùng chứng chỉ số ăn cắp để qua mặt kiểm tra."*

### Zeroaccess (còn gọi Sirefef)
**Loại:** Rootkit + botnet ngang hàng · **Đỉnh điểm:** 2011–2013 · **Train/Val/Test:** 482 / 103 / 105

Một botnet quy mô rất lớn, dùng **rootkit** để ẩn mình sâu trong hệ thống và **mạng ngang hàng (P2P)** để điều khiển — nghĩa là không có máy chủ trung tâm nào để đánh sập. Máy nhiễm bị dùng để **gian lận quảng cáo** và **đào Bitcoin**.

Bị triệt phá phần lớn năm 2013 qua chiến dịch phối hợp giữa Microsoft và cơ quan thực thi pháp luật.

> 🎤 *"Zeroaccess là botnet dùng rootkit và mạng ngang hàng, biến máy nạn nhân thành công cụ gian lận quảng cáo và đào tiền ảo. Không có máy chủ trung tâm nên rất khó đánh sập."*

### Locker
**Loại:** Ransomware khóa màn hình · **Train/Val/Test:** 230 / 49 / 51

Nhãn chung cho nhóm ransomware **khóa quyền truy cập máy** thay vì (hoặc bên cạnh việc) mã hóa file. Nạn nhân bị chặn ở màn hình đòi tiền chuộc, không vào được desktop.

Khác với ransomware mã hóa (như Ryuk, Conti), locker thường **dễ khôi phục hơn** vì dữ liệu không bị mã hóa — chỉ bị chặn truy cập.

> 🎤 *"Locker là ransomware khóa màn hình — chặn không cho vào máy để đòi tiền chuộc, khác với loại mã hóa toàn bộ file."*

### Emotet (bí danh Heodo) — ⚠️ họ khó nhất
**Loại:** Ban đầu là trojan ngân hàng → về sau là **loader** · **Xuất hiện:** 2014 · **Train/Val/Test:** 170 / 36 / 38

Khởi đầu năm 2014 như một trojan ngân hàng, nhưng về sau **chuyển hẳn vai trò**: trở thành một nền tảng phát tán mã độc thuê (malware-as-a-service). Nó xâm nhập trước, rồi **tải và cài đặt payload của nhóm khác** — thường là TrickBot, rồi tới ransomware Ryuk hoặc Conti.

Bị triệt phá bởi chiến dịch quốc tế tháng 1/2021, nhưng **quay trở lại tháng 11/2021**.

⚠️ **Đây là họ mô hình làm tệ nhất: F1 = 0,6494, recall 0,658.** Nhầm lẫn nhiều nhất là với **NjRat** (5 trên 38 mẫu).

> 🎤 Nếu bị hỏi vì sao Emotet khó: *"Dạ nhóm phân tích kỹ trường hợp này. Emotet bị nhầm nhiều nhất với NjRat — một cặp rất đáng chú ý vì hai họ này đến từ **hai repository khác nhau** (figshare/Bazaar so với RAT collection) và **hai nhóm hành vi khác nhau** (loader/banking so với truy cập từ xa). Nhầm lẫn vượt qua cả hai ranh giới cùng lúc thì khó quy cho lỗi gán nhãn, mà chỉ ra một **giới hạn thật của đặc trưng ảnh byte**. Ngoài ra Emotet cũng là họ mà các lớp khác hay bị nhầm **sang**, xuất hiện ở vị trí nhầm thứ nhất hoặc thứ hai của sáu họ khác. Một yếu tố góp phần nữa là dữ liệu ít — chỉ 170 mẫu huấn luyện."*

### Trickbot
**Loại:** Trojan ngân hàng dạng mô-đun → loader · **Xuất hiện:** 2016 · **Train/Val/Test:** 122 / 26 / 27

Kế thừa vai trò của Dyre. Thiết kế **dạng mô-đun**: lõi nhỏ, rồi tải thêm từng plugin theo nhu cầu — mô-đun đánh cắp thông tin ngân hàng, mô-đun lan truyền trong mạng nội bộ, mô-đun thu thập thông tin hệ thống. Về sau thường đóng vai trò **bàn đạp cho ransomware Ryuk và Conti**.

Đây chính là họ hiện ở demo slide 43 với mô tả *"Trojan ngân hàng dạng mô-đun; về sau đóng vai trò loader phát tán ransomware (Ryuk/Conti)"*.

> 🎤 *"Trickbot là trojan ngân hàng dạng mô-đun — lõi nhỏ rồi tải thêm plugin theo nhu cầu. Về sau chủ yếu làm bàn đạp cho ransomware."*

### RedLineStealer — ⚠️ họ khó thứ hai
**Loại:** Infostealer bán theo dạng dịch vụ · **Xuất hiện:** ~2020 · **Train/Val/Test:** 112 / 24 / 24

Chuyên **đánh cắp thông tin** rồi gửi về: mật khẩu lưu trong trình duyệt, cookie phiên đăng nhập, ví tiền mã hóa, thông tin VPN và FTP. Được bán công khai theo mô hình thuê bao nên **rất phổ biến** và có vô số biến thể.

⚠️ **F1 = 0,7347, họ khó thứ hai.** Bị nhầm với Emotet và NjRat gần như ngang nhau.

> 🎤 *"RedLineStealer chuyên ăn cắp mật khẩu trình duyệt, cookie và ví tiền mã hóa. Nó được bán theo dạng thuê bao nên rất phổ biến và nhiều biến thể."*

---

## 1.3 — Tám nhánh con RAT

**RAT = Remote Access Trojan** — công cụ cho phép kẻ tấn công **điều khiển máy nạn nhân từ xa**. Bộ tính năng gần như luôn giống nhau: xem màn hình, ghi phím gõ, bật webcam và micro, duyệt và tải file, mở cửa sổ dòng lệnh.

👉 **Chính vì tính năng giống nhau nên chúng khó phân biệt** — và cũng chính vì vậy mà việc mô hình vẫn tách được phần lớn chúng là một kết quả đáng nói.

### NjRat (còn gọi Bladabindi) — họ RAT phổ biến nhất
**Nền tảng:** .NET · **Xuất hiện:** ~2012–2013 · **Train/Val/Test:** 365 / 78 / 79

RAT lan rộng nhất trong nhóm này, đặc biệt phổ biến ở khu vực Trung Đông. Có đầy đủ bộ tính năng RAT cơ bản: ghi phím, chụp màn hình, webcam, quản lý file, dòng lệnh từ xa. **Builder được phát tán công khai và miễn phí** trên diễn đàn, nên bất kỳ ai cũng tạo được mẫu riêng — dẫn tới lượng biến thể khổng lồ.

> 🎤 *"NjRat là RAT .NET phổ biến nhất, builder phát tán công khai miễn phí nên có cực nhiều biến thể. Trong bài của nhóm, nó là họ mà Emotet hay bị nhầm sang nhất."*

### AsyncRAT
**Nền tảng:** .NET · **Xuất hiện:** 2019 · **Train/Val/Test:** 193 / 41 / 42

**Mã nguồn mở, công khai trên GitHub** với danh nghĩa "công cụ quản trị từ xa hợp pháp" — nhưng bị lạm dụng rộng rãi. Hỗ trợ xem màn hình từ xa, ghi phím, và **kênh điều khiển được mã hóa**.

⭐ **Điểm quan trọng:** AsyncRAT là **gốc của nhiều nhánh khác**, trong đó có DcRat.

### DcRat
**Nền tảng:** .NET · **Train/Val/Test:** 141 / 30 / 31

**Là một nhánh phái sinh (fork) trực tiếp từ AsyncRAT**, bổ sung kiến trúc plugin và được bán với giá rất rẻ trên diễn đàn.

> ⭐ **Đây là chi tiết đắt giá cho phần Q&A.** Slide 39 / mục 4.7.4 ghi nhận **DcRat ↔ AsyncRAT là cặp nhầm lẫn nhiều nhất** trong nhóm RAT. Điều đó **không phải lỗi mô hình** — DcRat *thật sự là* bản phái sinh của AsyncRAT, nên hai họ **dùng chung phần lớn mã nguồn**. Ảnh byte của chúng giống nhau vì code của chúng giống nhau thật.
>
> 🎤 *"Dạ cặp nhầm lẫn nhiều nhất là DcRat với AsyncRAT. Nhưng đây là kết quả hợp lý chứ không phải lỗi: DcRat là một nhánh phái sinh trực tiếp từ mã nguồn AsyncRAT, nên chúng chia sẻ phần lớn code. Ảnh byte giống nhau vì code giống nhau thật. Việc mô hình vẫn tách được phần lớn các nhánh còn lại mới là điều đáng nói."*

### Gh0stRat
**Nền tảng:** C++ · **Mã nguồn công bố:** 2008 · **Train/Val/Test:** 129 / 27 / 29

RAT có nguồn gốc Trung Quốc, mã nguồn được công bố năm 2008. **Được nhiều nhóm APT sử dụng và tùy biến** trong các chiến dịch gián điệp mạng. Cho phép điều khiển toàn diện: ghi phím, webcam, ghi âm, truyền file.

Khác biệt đáng chú ý: **viết bằng C++, không phải .NET** như phần lớn các RAT còn lại trong nhóm — nên cấu trúc file khác hẳn, và đây có thể là lý do nó ít bị nhầm với các nhánh kia.

### LimeRat
**Nền tảng:** .NET · **Train/Val/Test:** 107 / 22 / 24

Mã nguồn mở trên GitHub, thiết kế theo mô-đun — ngoài chức năng RAT cơ bản còn có các mô-đun **đánh cắp ví tiền mã hóa** và **mã hóa file đòi tiền chuộc**.

📌 **Đây là họ mô hình nhận đúng hoàn toàn: F1 = 1,0000** trên 24 mẫu test.

### XWorm
**Nền tảng:** .NET · **Xuất hiện:** ~2022 · **Train/Val/Test:** 511 / 109 / 111

RAT thương mại bán trên diễn đàn ngầm, kết hợp truy cập từ xa với **đánh cắp thông tin** và cả **mô-đun ransomware**. Là nhánh RAT có nhiều mẫu nhất trong bộ dữ liệu.

📌 **F1 = 0,9633** — cao nhất trong nhóm RAT, một trong hai con số nhóm dùng để chứng minh việc tách nhánh con là đúng.

### LiberiumRat
**Nền tảng:** .NET · **Train/Val/Test:** 488 / 104 / 106

Một builder RAT có trong Ultimate-RAT-Collection. **Tài liệu công khai về họ này rất ít** so với các nhánh trên — nó thuộc nhóm RAT thương mại quy mô nhỏ, lưu hành trong các diễn đàn ngầm.

📌 **F1 = 0,9524** — con số thứ hai nhóm dùng để chứng minh việc tách nhánh con là hợp lý.

⚠️ Ghi nhận trong mục 4.7.4: **LiberiumRat hay bị nhầm sang EagleMonitorRat**, gợi ý hai builder này có chung nguồn gốc code.

### EagleMonitorRat
**Nền tảng:** .NET · **Train/Val/Test:** 225 / 48 / 49

Cũng là một RAT thương mại quảng cáo trên diễn đàn, **ít tài liệu công khai**. Bộ tính năng tiêu chuẩn của một RAT .NET: giám sát màn hình, ghi phím, quản lý file.

> 💡 **Lưu ý trung thực:** với **LiberiumRat** và **EagleMonitorRat**, tài liệu công khai ít hơn hẳn so với NjRat hay AsyncRAT. Nếu hội đồng hỏi sâu về hai họ này, cách trả lời an toàn là: *"Dạ đây là các builder RAT thương mại quy mô nhỏ trong Ultimate-RAT-Collection, nhãn lấy theo tên thư mục builder rồi được xác minh lại qua VirusTotal. Tài liệu công khai về chúng ít hơn các họ lớn. Điều nhóm quan sát được từ dữ liệu là hai họ này hay bị nhầm lẫn với nhau, gợi ý chúng chia sẻ nguồn gốc code."*

---

## 1.4 — Bảng tra nhanh

| # | Họ | Loại | F1 | Test |
|---|---|---|---|---|
| 1 | **LimeRat** | RAT .NET mã nguồn mở, có mô-đun ví tiền ảo | **1,0000** | 24 |
| 2 | **Zeroaccess** | Rootkit + botnet P2P, gian lận quảng cáo | 0,9953 | 105 |
| 3 | **Mediyes** | Gian lận nhấp chuột, chứng chỉ đánh cắp | 0,9933 | 150 |
| 4 | **Winwebsec** | Antivirus giả, lừa tiền | 0,9901 | 150 |
| 5 | **XWorm** | RAT thương mại + stealer + ransomware | 0,9633 | 111 |
| 6 | **LiberiumRat** | RAT .NET thương mại quy mô nhỏ | 0,9524 | 106 |
| 7 | Zbot / Zeus | Trojan ngân hàng, web-inject | — | 150 |
| 8 | Trickbot | Trojan ngân hàng mô-đun → loader | — | 27 |
| 9 | NjRat | RAT .NET phổ biến nhất | — | 79 |
| 10 | AsyncRAT | RAT .NET mã nguồn mở, gốc của DcRat | — | 42 |
| 11 | DcRat | **Nhánh phái sinh của AsyncRAT** | — | 31 |
| 12 | Gh0stRat | RAT C++, dùng bởi nhóm APT | — | 29 |
| 13 | EagleMonitorRat | RAT .NET thương mại | — | 49 |
| 14 | Locker | Ransomware khóa màn hình | — | 51 |
| 15 | **RedLineStealer** | Infostealer bán theo thuê bao | **0,7347** ⚠️ | 24 |
| 16 | **Emotet** | Loader, trước là trojan ngân hàng | **0,6494** ⚠️ | 38 |

*(Ô "—" là các họ khóa luận không liệt kê F1 riêng trên slide.)*

**Ba nhóm cần nhớ:**
- **Dễ nhất:** LimeRat, Zeroaccess, Mediyes, Winwebsec — đều trên 0,99
- **Khó nhất:** Emotet (0,6494) và RedLineStealer (0,7347) — cũng là **hai họ ít dữ liệu huấn luyện nhất** trong nhóm thông thường (170 và 112 mẫu)
- **Nhầm lẫn hợp lý:** DcRat ↔ AsyncRAT (chung code), LiberiumRat → EagleMonitorRat

---
---

# PHẦN 2 — HAI THUẬT NGỮ KỸ THUẬT

<a id="cw"></a>

## 2.1 — "Áp dụng class weight để xử lý mất cân bằng" (slide 16)

### Vấn đề: mô hình có động cơ bỏ rơi lớp nhỏ

Khi huấn luyện, mô hình tìm cách **giảm tổng sai số (loss) trên toàn bộ tập train**. Nghe hợp lý — nhưng nó tạo ra một hệ quả xấu khi các lớp có kích thước rất chênh nhau.

Nhìn vào dữ liệu thật của bài toán 16 họ:

| Họ | Mẫu train | Gấp bao nhiêu lần họ nhỏ nhất |
|---|---|---|
| Mediyes / Winwebsec / Zbot | **700** | 6,5× |
| XWorm | 511 | 4,8× |
| Emotet | 170 | 1,6× |
| RedLineStealer | 112 | 1,05× |
| **LimeRat** | **107** | 1× |

Nếu mọi mẫu đóng góp như nhau vào loss, mô hình sẽ nhận ra một điều: **học tốt Mediyes có lợi gấp 6,5 lần học tốt LimeRat**. Nó sẽ dồn sức cho các họ lớn và **bỏ mặc các họ nhỏ** — vì như vậy tổng loss vẫn giảm.

Đây chính là lý do slide 16 ghi *"Apply Class Weight Adjustment"*.

### Giải pháp: nhân trọng số vào loss của từng lớp

Ý tưởng rất đơn giản: **lớp nào ít mẫu thì mỗi lần sai bị phạt nặng hơn.**

Công thức chuẩn (`class_weight='balanced'` trong scikit-learn, và cũng là cách PyTorch dùng qua tham số `weight` của `CrossEntropyLoss`):

$$w_c = \frac{N}{K \times n_c}$$

| Ký hiệu | Nghĩa | Giá trị ở bài 16 họ |
|---|---|---|
| $N$ | Tổng số mẫu train | 5.375 |
| $K$ | Số lớp | 16 |
| $n_c$ | Số mẫu của lớp $c$ | tùy lớp |
| $w_c$ | Trọng số gán cho lớp $c$ | kết quả |

**Tính thử hai lớp đối lập nhau:**

$$w_{\text{Mediyes}} = \frac{5375}{16 \times 700} = \frac{5375}{11200} = \mathbf{0{,}480}$$

$$w_{\text{LimeRat}} = \frac{5375}{16 \times 107} = \frac{5375}{1712} = \mathbf{3{,}140}$$

👉 **Mỗi lần đoán sai một mẫu LimeRat bị phạt nặng gấp 6,5 lần so với đoán sai một mẫu Mediyes** — đúng bằng tỉ lệ chênh lệch số mẫu ($3{,}140 / 0{,}480 = 6{,}54$; và $700/107 = 6{,}54$).

Nói cách khác: **mỗi lớp giờ có "tổng sức nặng" bằng nhau trong hàm loss**, bất kể nó có 107 hay 700 mẫu. Lớp nhỏ ít mẫu nhưng mỗi mẫu nặng hơn — bù trừ lại vừa đúng.

### Ba điểm cần phân biệt cho rõ

**① Class weight KHÔNG thay đổi dữ liệu.** Không nhân bản mẫu, không xóa mẫu, không sinh mẫu giả. Tập train vẫn nguyên vẹn 5.375 mẫu. **Chỉ có hàm loss được sửa.**

| Cách xử lý mất cân bằng | Làm gì | Nhược điểm |
|---|---|---|
| Oversampling | Nhân bản mẫu lớp nhỏ | Dễ overfit vì lặp lại đúng mẫu đó |
| Undersampling | Bỏ bớt mẫu lớp lớn | **Vứt đi dữ liệu thật** |
| SMOTE | Sinh mẫu tổng hợp | Với ảnh byte thì **vô nghĩa** — trung bình hai file không phải một file hợp lệ |
| **Class weight** ✅ | Sửa trọng số trong loss | Giữ nguyên toàn bộ dữ liệu, không tốn thêm chi phí |

⭐ Với bài toán này, **SMOTE và oversampling đều không phù hợp**: nội suy giữa hai ảnh byte không tạo ra một file PE hợp lệ. Class weight tránh được vấn đề đó vì nó không đụng gì tới dữ liệu.

**② Class weight và macro-F1 là một cặp ăn ý.** Cả hai đều theo cùng một triết lý — **mọi lớp quan trọng như nhau**. Class weight áp triết lý đó vào **lúc huấn luyện**; macro-F1 áp vào **lúc đánh giá**. Nếu huấn luyện có cân trọng số mà đánh giá lại dùng accuracy (thiên vị lớp lớn) thì hai bước sẽ mâu thuẫn nhau.

**③ Bài phát hiện cũng dùng nó, chỉ là mức chênh nhẹ hơn.** Tập detection có 17.969 mã độc so với 8.272 lành tính — chênh khoảng 2,2 lần, nhẹ hơn nhiều so với 6,5 lần ở bài 16 họ. Chương 4 ghi rõ mọi lần chạy đều dùng *"cross-entropy loss with automatic class weighting"*.

### Câu trả lời soạn sẵn

> 🎤 **Nếu bị hỏi "class weight là gì":**
> *"Dạ, tập dữ liệu của nhóm mất cân bằng — họ lớn nhất có 700 mẫu huấn luyện, họ nhỏ nhất chỉ 107. Nếu để mặc định, mô hình sẽ ưu tiên học các họ lớn vì như vậy tổng sai số giảm nhanh hơn, và bỏ mặc các họ nhỏ. Class weight sửa điều đó bằng cách **nhân một trọng số tỉ lệ nghịch với số mẫu vào hàm mất mát**: sai một mẫu LimeRat bị phạt nặng gấp 6,5 lần sai một mẫu Mediyes. Kết quả là mỗi lớp có tổng sức nặng bằng nhau khi huấn luyện. Nhóm không dùng oversampling hay SMOTE vì với ảnh byte thì việc nội suy giữa hai mẫu không tạo ra file PE hợp lệ — còn class weight thì không đụng gì tới dữ liệu, chỉ sửa hàm loss."*

> 🎤 **Nếu bị hỏi "có chứng minh được nó có tác dụng không":**
> *"Dạ nhóm không chạy ablation riêng cho class weight, nên em không khẳng định được mức đóng góp cụ thể của nó. Bằng chứng gián tiếp là các họ nhỏ vẫn đạt kết quả tốt — LimeRat chỉ 107 mẫu huấn luyện nhưng F1 bằng 1,0. Nhóm ghi nhận đây là một tham số thiết kế chưa được kiểm chứng bằng thí nghiệm có kiểm soát, khác với native width và độ phân giải vốn đã được quét đầy đủ."*

---

<a id="res"></a>

## 2.2 — "Phần chênh lệch — phần residual" (slide 10)

### Bối cảnh: hình bên phải slide 10

Slide 10 có một sơ đồ ở góc phải: một khối gồm ba lớp `1×1, 64` → `3×3, 64` → `1×1, 256`, và **một mũi tên cong vòng qua cả ba lớp** rồi gặp lại ở dấu ⊕ phía dưới.

Mũi tên cong đó chính là **skip connection**, và toàn bộ ý tưởng của ResNet nằm ở nó.

### 📌 Ba ký hiệu cần định nghĩa trước: x, H(x), F(x)

Trước khi vào công thức, phải nói rõ ba ký hiệu này là **cái gì**, vì chúng dễ gây rối.

**$x$ — dữ liệu đi vào khối.**
Đây **không phải một con số**. Trong CNN, $x$ là một **khối feature map 3 chiều** — ví dụ `56 × 56 × 256`, tức 256 tấm bản đồ đặc trưng, mỗi tấm 56×56 ô. Nó là kết quả mà các khối phía trước đã tính ra và truyền xuống.

**$H(x)$ — đầu ra lý tưởng mà ta MUỐN khối này tạo ra.**
Cũng là một khối feature map cùng kích thước với $x$. Chữ $H$ là *Hypothesis* — "giả thuyết", tức là ánh xạ lý tưởng mà khối nên học được. Ta **không biết trước** $H(x)$ bằng bao nhiêu — và xin lưu ý ngay: **đây không phải nhãn 0/1**, xem phần cảnh báo ngay dưới bảng.

**$F(x)$ — thứ mà ba lớp bên trong khối THỰC SỰ tính ra.**
Đây là phần có tham số học được. Cụ thể trong sơ đồ slide 10, $F(x)$ chính là kết quả sau khi $x$ đi qua lần lượt `1×1, 64` → `3×3, 64` → `1×1, 256`.

> **Cách đọc ký hiệu hàm.** Viết $F(x)$ nghĩa là *"đưa $x$ vào, ba lớp xử lý, rồi trả ra một kết quả"*. Giống như $f(x) = 2x + 1$ ở toán phổ thông — chỉ khác là ở đây đầu vào và đầu ra đều là khối số 3 chiều, và "công thức" của $F$ không do ta viết ra mà **do mạng tự học qua huấn luyện**.

| Ký hiệu | Là gì | Ai quyết định |
|---|---|---|
| $x$ | Khối feature map **đi vào** | Các khối phía trước |
| $H(x)$ | Khối feature map **lý tưởng nên có ở đầu ra** | Bài toán — ta không biết trước |
| $F(x)$ | Khối feature map do **ba lớp bên trong tính ra** | Trọng số học được của khối |

Cả ba đều **cùng kích thước** — đó là điều kiện bắt buộc để phép cộng $F(x) + x$ thực hiện được.

#### ⚠️ Đừng nhầm $H(x)$ với nhãn 0/1

**Câu hỏi rất hợp lý:** *"Bài detect chỉ có hai lớp, nhãn đúng là 0 hoặc 1 — ta biết trước rồi mà, sao lại nói không biết $H(x)$?"*

**Vì đó là hai thứ ở hai vị trí hoàn toàn khác nhau trong mạng.**

```
ảnh 3 kênh
    ↓
 [khối 1] → [khối 2] → … → [khối 16]  ←── 16 khối residual của ResNet50
    ↑           ↑                ↑
   H(x) của các khối này nằm ở đây
   → là các FEATURE MAP, KHÔNG có nhãn
    ↓
 global average pooling → lớp FC → softmax
                                     ↓
                              0 hoặc 1  ←── NHÃN nằm ở đây, và CHỈ ở đây
```

| | Nhãn 0/1 | $H(x)$ của một khối |
|---|---|---|
| Nằm ở đâu | **Cuối cùng**, sau softmax | **Giữa mạng**, sau mỗi khối residual |
| Là cái gì | Một con số: 0 hoặc 1 | Một **khối feature map** — ví dụ `14 × 14 × 1024` |
| Ta có biết không | **Có** — nằm trong tập dữ liệu | **Không** — không ai gán nhãn cho lớp giữa |
| Có bao nhiêu | Đúng một đáp án | **Vô số** cấu hình khác nhau đều dẫn tới đáp án cuối đúng |

👉 **Ta biết đích đến cuối cùng, nhưng không biết mạng nên đi qua những trạm trung gian nào.**

Cụ thể với ResNet50: mạng có **16 khối residual**. Nhãn `0/1` chỉ áp cho đầu ra sau lớp softmax cuối cùng. Còn đầu ra của khối thứ 7 chẳng hạn là một tensor `14 × 14 × 1024` — **không có nhãn nào cho nó cả**, và cũng không ai biết nó "nên" bằng bao nhiêu.

#### Vậy các lớp giữa học bằng cách nào?

Bằng **lan truyền ngược (backpropagation)**. Cơ chế là chia trách nhiệm ngược từ cuối về đầu:

```
1. Ảnh đi hết mạng → ra dự đoán, ví dụ 0,73
2. Nhãn đúng là 1 → loss = sai lệch giữa 0,73 và 1
3. Gradient truyền ngược, báo cho TỪNG trọng số:
   "chỉnh theo hướng này thì loss giảm"
4. Mọi trọng số cập nhật cùng lúc
```

Ở bước 3, **không ai nói với khối thứ 7 rằng "đầu ra của mày lẽ ra phải là tensor này"**. Nó chỉ nhận được tín hiệu *"chỉnh trọng số theo hướng này thì kết quả cuối tốt hơn"*. Đó là toàn bộ sự chỉ dẫn mà một lớp giữa nhận được.

> 💡 **Cách hình dung.** Bạn dạy một đội bóng và chỉ biết **kết quả trận đấu** (thắng hay thua) chứ không có ai chấm điểm từng đường chuyền. Bạn không thể nói với hậu vệ *"đường chuyền phút 23 lẽ ra phải đi đúng tọa độ này"* — vì bạn không biết. Bạn chỉ điều chỉnh dần dựa trên kết quả chung. Nhãn 0/1 là **tỉ số trận đấu**; $H(x)$ của khối giữa là **đường chuyền lý tưởng ở phút 23** — thứ không ai ghi lại được.

Và còn một lý do nữa khiến $H(x)$ về bản chất không xác định được: **có vô số cách biểu diễn trung gian khác nhau đều dẫn tới đáp án cuối cùng đúng**. Hai mạng huấn luyện với hai seed khác nhau sẽ có feature map giữa hoàn toàn khác nhau, mà cả hai đều đạt F1 khoảng 0,98. Nên **không tồn tại một "$H(x)$ đúng duy nhất"** để mà đi tìm.

📌 **Chốt lại:** $H(x)$ là **công cụ tư duy để phân tích gánh nặng đặt lên $F$**, không phải một mục tiêu có sẵn trong dữ liệu. Nhãn 0/1 mới là mục tiêu có sẵn — nhưng nó chỉ áp cho **đầu ra cuối cùng của cả mạng**, không áp cho bất kỳ khối trung gian nào.


### Không có skip: mỗi khối phải học "kết quả cuối cùng"

Trong một mạng thông thường, khối nhận $x$ rồi phải tự sinh ra toàn bộ đầu ra mong muốn. Nghĩa là ta ép ba lớp bên trong phải học sao cho:

$$F(x) = H(x) \qquad\Longrightarrow\qquad \text{đầu ra} = H(x)$$

Khối phải **tự dựng lại từ đầu** mọi thứ cần có ở đầu ra — kể cả những phần vốn đã có sẵn trong $x$.

### Có skip: khối chỉ học "phần chênh lệch"

ResNet nối thẳng $x$ sang đầu ra rồi cộng vào — đó chính là mũi tên cong trong sơ đồ:

$$\text{đầu ra} = F(x) + x$$

Bây giờ, để đầu ra đạt được giá trị lý tưởng $H(x)$, ta cần:

$$F(x) + x = H(x)$$

Chuyển $x$ sang vế phải:

$$F(x) = H(x) - x$$

👉 **Đây là điểm mấu chốt.** Ba lớp bên trong **không còn phải học $H(x)$ nữa** — chúng chỉ cần học **hiệu $H(x) - x$**, tức **phần chênh lệch giữa cái ta muốn có và cái đã có sẵn ở đầu vào**. Tiếng Anh gọi phần hiệu đó là *residual*, nghĩa đen là "phần dư", "phần còn lại".

| | Ba lớp bên trong phải học ra cái gì |
|---|---|
| Mạng thường | $F(x) = H(x)$ — **toàn bộ** đầu ra |
| **ResNet** | $F(x) = H(x) - x$ — **chỉ phần chênh lệch** |

Khối giờ chỉ trả lời một câu hỏi hẹp hơn nhiều: **"cần sửa thêm gì vào đầu vào?"** thay vì **"đầu ra trông như thế nào?"**

### ⚠️ Giải toả hiểu nhầm: ta KHÔNG bao giờ tính H(x)

Đây là chỗ dễ vướng nhất, nên nói thật rõ.

**Câu hỏi tự nhiên:** *"Sau khi qua ba lớp thì đã có $F(x)$ rồi. Nhưng $H(x)$ thì chưa có — vậy phải đi học $H(x)$ chứ, sao lại học $F(x)$?"*

**Trả lời: $H(x)$ không phải một đại lượng tồn tại đâu đó để ta đi tính.** Nó chỉ là **cái tên ta đặt cho "đầu ra lý tưởng"** khi phân tích trên giấy. Trong code **không có dòng nào tính $H(x)$**, và mạng cũng không bao giờ nhìn thấy nó.

Code thật của một ResNet block chỉ có đúng thế này:

```python
def forward(self, x):
    out = self.conv1(x)      # 1×1, 64
    out = self.conv2(out)    # 3×3, 64
    out = self.conv3(out)    # 1×1, 256   →  đây là F(x)
    out = out + x            # ← cộng nhánh skip
    return out
```

Không có `H`. Không có phép trừ. Chỉ có `F(x) + x`.

#### Vậy "học" nghĩa là gì?

**Thứ duy nhất có tham số học được là $F$** — cụ thể là trọng số của ba lớp conv. Cả hai kiến trúc đều chỉ chỉnh được mỗi thứ đó:

| | Công thức đầu ra | Cái duy nhất chỉnh được |
|---|---|---|
| Mạng thường | đầu ra $= F(x)$ | trọng số của $F$ |
| ResNet | đầu ra $= F(x) + x$ | trọng số của $F$ |

👉 **Không phải "học $F$ thay vì học $H$".** Cả hai đều chỉ học $F$. Khác biệt nằm ở chỗ: **với cùng một đầu ra lý tưởng, $F$ phải tạo ra cái gì.**

Quá trình huấn luyện diễn ra thế này, và **không có bước nào đụng tới $H(x)$**:

```
1. Đưa ảnh vào → mỗi khối tính F(x) bằng trọng số HIỆN TẠI
                  (lúc mới bắt đầu, trọng số ngẫu nhiên nên F(x) là rác)
2. Đầu ra cuối cùng của mạng → so với nhãn đúng → tính loss
3. Lan truyền ngược: gradient báo cho từng trọng số biết
                  "tăng hay giảm bao nhiêu để loss nhỏ lại"
4. Cập nhật trọng số → lặp lại
```

$H(x)$ chỉ xuất hiện khi ta **phân tích xem gánh nặng đặt lên $F$ nặng đến đâu**. Nó là công cụ tư duy, không phải bước tính toán.

#### Vậy phép trừ $H(x) - x$ nói lên điều gì

Nó không phải một phép tính ta thực hiện. Nó là **kết luận rút ra từ cấu trúc**.

Cứ giả sử tồn tại một đầu ra lý tưởng nào đó, gọi là $H(x)$ — ta không biết nó bằng bao nhiêu, nhưng nó tồn tại về mặt khái niệm. Khi đó:

- **Mạng thường:** đầu ra $= F(x)$. Muốn đầu ra $= H(x)$ thì $F$ **phải tự sinh ra trọn vẹn $H(x)$**.
- **ResNet:** đầu ra $= F(x) + x$. Muốn đầu ra $= H(x)$ thì chỉ cần $F(x) = H(x) - x$ — **phần $x$ đã được nhánh skip cấp miễn phí rồi.**

Nói cách khác: **nhánh skip gánh hộ phần $x$, nên $F$ chỉ còn phải lo phần thiếu.** Cùng một đích đến, nhưng $F$ đi quãng đường ngắn hơn.

#### Ví dụ làm rõ hẳn

Giả sử đầu ra lý tưởng tình cờ **đúng bằng đầu vào** — tức tầng này không cần thay đổi gì cả, chỉ cần truyền tiếp.

| | $F$ phải học ra cái gì | Khó hay dễ |
|---|---|---|
| Mạng thường | $F(x) = x$ — **sao chép chính xác** từng con số trong khối `56×56×256` | **Rất khó.** Ba lớp conv với trọng số ngẫu nhiên phải hội tụ về đúng phép ánh xạ đồng nhất |
| **ResNet** | $F(x) = 0$ — **không làm gì** | **Rất dễ.** Chỉ cần đẩy trọng số về gần 0 |

Đây chính là lý do thật sự khiến thiết kế này hiệu quả. Trong một mạng 50 lớp, **rất nhiều khối chỉ cần tinh chỉnh nhẹ** đầu vào chứ không cần biến đổi mạnh. Với ResNet, "tinh chỉnh nhẹ" nghĩa là $F(x)$ nhỏ — dễ học. Với mạng thường, ngay cả "không đổi gì" cũng bắt $F$ phải làm việc nặng.

> 🎤 **Nếu hội đồng hỏi đúng câu này:**
> *"Dạ $H(x)$ không phải thứ ta tính ra — nó chỉ là ký hiệu cho đầu ra lý tưởng khi phân tích. Trong code chỉ có `out = F(x) + x`, không có phép trừ nào. Thứ duy nhất học được là trọng số của $F$, và điều đó đúng cho cả hai kiến trúc. Khác biệt là **với cùng một đầu ra lý tưởng, $F$ phải tạo ra bao nhiêu**: mạng thường bắt $F$ sinh trọn vẹn đầu ra, còn ResNet đã có sẵn $x$ từ nhánh skip nên $F$ chỉ cần bù phần thiếu. Rõ nhất là trường hợp tầng đó không cần đổi gì: ResNet chỉ cần đẩy $F$ về 0, còn mạng thường phải học được phép sao chép y nguyên — khó hơn nhiều."*

### Vì sao học phần chênh lệch lại dễ hơn

**Cách hình dung: sửa bản nháp so với viết lại từ đầu.**

Bạn có một bản nháp khá ổn, cần chỉnh cho hoàn thiện.

| | Không có skip | Có skip |
|---|---|---|
| Nhiệm vụ | **Chép lại toàn bộ bản nháp** rồi sửa vài chỗ | Chỉ ghi ra **những chỗ cần sửa** |
| Nếu bản nháp đã đủ tốt | Vẫn phải chép lại y nguyên — dễ sai sót | Ghi **"không sửa gì"** — cực dễ |

Đây chính là mấu chốt: **nếu tầng này không cần thay đổi gì, mạng chỉ cần đẩy $F(x)$ về 0** — mà đưa trọng số về gần 0 là việc dễ nhất mà một mạng nơ-ron có thể làm. Khi đó $\text{đầu ra} = 0 + x = x$, tức là **giữ nguyên đầu vào**.

Ngược lại, không có skip thì để giữ nguyên đầu vào, khối phải học được **phép ánh xạ đồng nhất** — sao chép chính xác từng con số — và đó lại là việc **khó bất ngờ** với các lớp tích chập.

### Lợi ích thứ hai: gradient có đường đi thẳng

Khi lan truyền ngược, đạo hàm của đầu ra theo đầu vào là:

$$\frac{\partial (F(x) + x)}{\partial x} = \frac{\partial F(x)}{\partial x} + 1$$

**Con số $+1$ đó là điểm quyết định.** Nó đến từ nhánh skip, và nó **luôn có mặt**.

Trong mạng sâu không có skip, gradient phải nhân qua hàng chục lớp liên tiếp. Mỗi lớp nhân một hệ số nhỏ hơn 1, và sau 50 lớp thì tích các hệ số đó **tiến về 0** — các lớp đầu gần như không nhận được tín hiệu học nào. Đây gọi là **vanishing gradient** (gradient triệt tiêu).

Với skip connection, dù $\partial F/\partial x$ có nhỏ tới đâu thì **vẫn còn số 1 cộng vào**, nên gradient luôn có một **đường cao tốc** đi thẳng về các lớp đầu.

⭐ **Đây chính là lý do ResNet xếp chồng được 50 lớp mà vẫn huấn luyện được.** Trước ResNet, mạng sâu hơn khoảng 20 lớp thường cho kết quả *tệ hơn* mạng nông — không phải vì overfit, mà vì **không huấn luyện nổi**.

### Ví dụ bằng số

Giả sử tại một vị trí, đầu vào là $x = 5{,}0$ và giá trị lý tưởng cần có ở đầu ra là $H(x) = 5{,}3$.

| | Khối phải học ra số nào |
|---|---|
| Không có skip | $H(x) = \mathbf{5{,}3}$ — phải tự sinh ra cả 5,0 lẫn 0,3 |
| **Có skip** | $F(x) = 5{,}3 - 5{,}0 = \mathbf{0{,}3}$ — chỉ cần phần chênh lệch |

Và nếu giá trị lý tưởng đúng bằng đầu vào ($H(x) = 5{,}0$):

| | Khối phải học ra số nào |
|---|---|
| Không có skip | $5{,}0$ — phải sao chép chính xác |
| **Có skip** | $\mathbf{0}$ — chỉ cần "không làm gì" |

### Ba lớp trong khối làm gì

Nhìn lại sơ đồ `1×1, 64` → `3×3, 64` → `1×1, 256` — đây gọi là **bottleneck block**, thiết kế để tiết kiệm tính toán:

| Lớp | Vai trò |
|---|---|
| `1×1, 64` | **Nén** số kênh từ 256 xuống 64 — cho rẻ |
| `3×3, 64` | Làm phần việc thật: quét không gian, học đặc trưng — nhưng chỉ trên 64 kênh |
| `1×1, 256` | **Nở lại** về 256 kênh để cộng được với nhánh skip |

Lớp `3×3` là lớp tốn kém nhất, nên đặt nó ở chỗ số kênh ít nhất. Con số 256 ở cuối phải khớp với số kênh của $x$ thì phép cộng $F(x) + x$ mới thực hiện được.

### Câu trả lời soạn sẵn

> 🎤 **Nếu bị hỏi "residual là gì":**
> *"Dạ, trong mạng thường mỗi khối phải tự sinh ra toàn bộ đầu ra mong muốn. ResNet nối thẳng đầu vào sang đầu ra rồi cộng lại, nên đầu ra bằng F(x) cộng x. Nghĩa là khối bên trong **chỉ cần học phần chênh lệch** giữa cái ta muốn và cái đã có sẵn — đó là phần residual.*
>
> *Điều này dễ học hơn nhiều. Nếu tầng đó không cần thay đổi gì, mạng chỉ cần đẩy F(x) về 0 — việc dễ nhất mà mạng làm được. Còn không có skip thì để giữ nguyên đầu vào, khối phải học được phép ánh xạ đồng nhất, mà đó lại là việc rất khó.*
>
> *Lợi ích thứ hai nằm ở lan truyền ngược: đạo hàm của F(x) cộng x theo x bằng đạo hàm F cộng thêm 1. Số 1 đó đến từ nhánh skip và luôn có mặt, nên gradient luôn có đường đi thẳng về các lớp đầu, không bị triệt tiêu. Đó là lý do ResNet xếp chồng được 50 lớp mà vẫn huấn luyện được."*

> 🎤 **Nếu bị hỏi "vì sao ResNet50 mà không phải mạng sâu hơn":**
> *"Dạ mục tiêu của khóa luận là **so sánh cách biểu diễn ảnh**, nên backbone cần là loại đã được kiểm chứng, có pretrained weight ổn định, để loại bỏ nhiễu do kiến trúc. ResNet50 được chọn làm backbone cho toàn bộ lưới ablation vì nó **tốn ít bộ nhớ GPU nhất** trong ba mô hình — 1.722 MB so với 2.169 MB của DenseNet121 — mà lưới ablation ở độ phân giải 448 thì bộ nhớ là ràng buộc cứng, GPU chỉ có 8 GB."*

---

# CHECKLIST NHANH

| Câu hỏi | Trả lời một dòng |
|---|---|
| NjRat là gì? | RAT .NET phổ biến nhất, builder phát tán công khai nên cực nhiều biến thể |
| Emotet là gì? | Trojan ngân hàng 2014, sau chuyển thành loader phát tán ransomware cho nhóm khác |
| Vì sao Emotet khó nhất? | F1 0,6494 · nhầm với NjRat qua **cả hai** ranh giới repository và hành vi · chỉ 170 mẫu train |
| Vì sao DcRat nhầm với AsyncRAT? | **DcRat là nhánh phái sinh trực tiếp của AsyncRAT** — chung code thật |
| Họ nào tốt nhất? | LimeRat F1 = 1,0000 (24 mẫu test) |
| Class weight là gì? | Nhân trọng số tỉ lệ nghịch số mẫu vào loss · LimeRat nặng gấp **6,5×** Mediyes · **không đụng vào dữ liệu** |
| Vì sao không dùng SMOTE? | Nội suy giữa hai ảnh byte **không tạo ra file PE hợp lệ** |
| Residual là gì? | Khối chỉ học **phần chênh lệch** F(x) = H(x) − x, thay vì học lại toàn bộ đầu ra |
| Lợi ích của skip connection? | ① Học "không đổi" = đẩy F(x) về 0, rất dễ · ② Đạo hàm có **+1**, gradient không triệt tiêu |

---

*Tài liệu bổ sung cho `SCRIPT_BAO_VE.md` — số liệu họ mã độc từ Thesis_Report.pdf Bảng 4.9 và mục 4.7.4.*
