# Kiểm tra văn phong AI — Thesis Report SU26IA09_rev15.docx

**Ngày kiểm tra:** 19/08/2026 · **Phạm vi:** toàn bộ nội dung chữ (Abstract → References), không đánh giá hình/bảng dạng ảnh.

---

## 1. Kết luận tổng quan

Báo cáo có **hai "giọng văn" khác nhau rõ rệt**. Phần lõi thực nghiệm (Chương 4 §4.3–4.10 và Chương 5 §5.3) viết chắc tay, lập luận nhân quả cụ thể, dám báo cáo kết quả bất lợi — đây là phần đọc "người" nhất và khó bị nghi ngờ nhất. Ngược lại, **Chương 1, 2, phần 3.3.2–3.4 và phần mở đầu Chương 6 mang nhiều dấu hiệu văn phong AI điển hình**: bullet dạng "nhãn in đậm + hai chấm", danh từ hóa cầu kỳ, câu ba nhịp đều tăm tắp, và lặp nguyên văn giữa các chương.

Mức rủi ro bị nhận diện theo từng phần:

| Phần | Mức rủi ro | Lý do chính |
|---|---|---|
| Abstract, Acknowledgement | Thấp–Trung bình | Trang trọng kiểu mẫu chuẩn luận văn, chấp nhận được |
| Chương 1 (1.2–1.4) | **Cao** | Bullet bold-label hàng loạt, từ ngữ khuếch trương |
| Chương 2 (2.2–2.3) | **Cao** | Cùng khuôn bullet, lặp nội dung Chương 1 gần nguyên văn |
| Chương 3 (3.3.2, 3.4) | **Cao** | Thuật ngữ tự chế đao to búa lớn, khác hẳn giọng 3.1–3.2 |
| Chương 4 (4.3–4.11) | Thấp | Số liệu cụ thể, phân tích bất đối xứng, có kết quả âm tính |
| Chương 5 (5.3) | Thấp | Giải thích cơ chế, đối chiếu văn liệu thực chất |
| Chương 6 (đoạn mở đầu, 6.2) | Trung bình–Cao | Mở đầu khoa trương kiểu AI; 6.2 ổn hơn |

---

## 2. Lỗi nghiêm trọng cần sửa NGAY (bị nghi trước cả khi xét văn phong)

**2.1. Sót nguyên văn hướng dẫn template ở đầu Chương 4.** Ngay dưới tiêu đề "CHAPTER 4 EXPERIMENTAL AND RESULTS" còn nguyên đoạn:

> *"Provide a concise and precise description of the experimental results, their interpretation as well as the experimental conclusions that can be drawn. You should discuss the results and how they can be interpreted in perspective of previous studies and of the working hypotheses."*

Đây là câu chỉ dẫn của template (giọng "You should…"), người chấm đọc vào sẽ hiểu ngay là văn bản chưa được rà — hoặc tệ hơn, tưởng là prompt AI còn sót. **Xóa toàn bộ đoạn này.**

**2.2. Tiêu đề mục 5.1 vẫn là tên chỉ dẫn template:** "5.1 Restate the Research Problem or Objectives" — "Restate" là động từ mệnh lệnh của khung mẫu, không phải tiêu đề nội dung. Đổi thành ví dụ: *"5.1 Research Problem and Objectives Revisited"* hoặc *"5.1 The Research Problem in Brief"*.

**2.3. Mục lục lệch so với thân bài.** TOC ghi "4.10. Summary of Results 51" và Chương 5 bắt đầu trang 52, nhưng thân bài thực tế có §4.10 "Comparison with Established Detection Methods" (9 tiểu mục) và §4.11 "Summary of Results". Cần update field mục lục (F9 trong Word) và rà lại số trang.

**2.4. Đánh số mục nhảy cóc:** trong TOC Chương 3 có "3.2.1" rồi nhảy sang "3.2.3" (thiếu 3.2.2 Data Sources dù thân bài có); §3.1.2 tham chiếu "split the data with a grouped, leakage-free strategy (§3.4)" nhưng §3.4 lại là "Limitations of the Methodology". Rà lại toàn bộ cross-reference (Table 3.7, Table 3.9 được nhắc ở Chương 4 — kiểm tra chúng thực sự tồn tại trong Chương 3).

---

## 3. Dấu hiệu văn phong AI cụ thể

**3.1. Bullet "Nhãn In Đậm: câu giải thích" lặp hàng loạt.** Đây là khuôn dễ nhận diện nhất của văn AI. Xuất hiện dày đặc ở §1.2 ("The Limitations of Single-Channel Grayscale Representations:", "The Absence of a Suitable Public Image Dataset:"…), §1.3.2, §1.4 ("Novel Multi-Channel Byte Representation:", "Lightweight and Efficient Deployment:", "Actionable Security Operations Tooling:"…), §2.2, §2.3 và §3.4. Cách sửa: giữ tối đa một cụm như vậy mỗi chương; các cụm còn lại chuyển thành đoạn văn liền mạch, để tên ý nằm trong câu thay vì tách nhãn. Ví dụ thay vì "*Adaptable Decision Thresholds: The dashboard incorporates tunable…*" viết "*The dashboard also lets SOC teams tune the decision threshold, trading fewer missed detections against more false alarms as the situation demands.*"

**3.2. Từ ngữ khuếch trương / danh từ hóa cầu kỳ ở §3.3.2–3.4 và mở đầu Chương 6.** Các cụm sau lệch hẳn giọng của phần còn lại:

| Cụm hiện tại | Gợi ý thay |
|---|---|
| "co-aligned, 3-channel composite spatial tensor" | "a three-channel image whose channels are aligned pixel by pixel" |
| "Grayscale Native Structural Texture" / "Printable ASCII Density Profile" | "Channel 1: raw bytes as grayscale" / "Channel 3: printable-ASCII ratio" |
| "necessitates substantial hardware assets" | "requires significant GPU memory" |
| "maximum file ingestion ceiling" | "a 30 MB size cap" |
| "synthesizes the overarching conclusions… asserts the core value of the thesis" | "summarises the main conclusions and contributions" |
| "a comprehensive extended research roadmap to respond to an ever-evolving cybersecurity landscape" | "directions for future work" |

"Ever-evolving landscape" nói riêng là cụm gần như chữ ký của văn AI — nên bỏ hẳn.

**3.3. Điệp khúc "honest" và "must be stated".** Từ *honest/honesty/honestly* xuất hiện **9 lần** ("the honest interpretation", "the honest conclusion", "Honest Evaluation as a Contribution", "an honest negative result", "the honest number"…), cùng họ với "must be stated" (4 lần) và "stated plainly / openly / clearly" (5 lần). Từng câu đều ổn, nhưng gộp lại tạo thành một giọng đơn điệu rất dễ nhận ra là một nguồn sinh duy nhất. Giữ lại 2–3 chỗ đắt nhất (ví dụ tiêu đề 6.1.4), các chỗ khác thay bằng: "a more defensible reading is…", "to be precise…", "we note that…", hoặc đơn giản là bỏ từ đệm và nói thẳng nội dung.

**3.4. Cấu trúc tương phản "X rather than Y" dùng 50 lần.** "measured rather than assumed away", "by evidence rather than intuition", "chosen by convention rather than empirical evidence"… Đây là tic câu rất đặc trưng. Không cần bỏ hết — nhưng nên giảm còn dưới ~20 lần bằng cách đảo cấu trúc: "instead of…", "not by convention but by measurement", hoặc tách thành hai câu.

**3.5. Lặp nội dung gần nguyên văn giữa các chương.** Cụm "packing, encryption, polymorphism, and metamorphism" xuất hiện y hệt ở §1.1 và §2.1.1; đoạn giải thích MalImg/BIG2015 không phù hợp được lặp gần nguyên văn tới **ba lần** (§1.2, §2.1.6, §3.2.1). Người viết tay hiếm khi lặp nguyên câu; mô hình sinh từng chương độc lập thì rất hay. Ở §3.2.1 chỉ cần một câu dẫn chiếu: "For the reasons detailed in §2.1.6, neither MalImg nor BIG2015 can support binary detection; a custom dataset was therefore built."

**3.6. Trộn chính tả Anh-Anh và Anh-Mỹ.** *behaviour* (55) lẫn *behavior* (14), *labelled* (11) lẫn *labeled* (2), "Experimental Rigour" (heading 2.1.7) nhưng "Statistical Rigor" (§1.4), *organisation/organization*, *normalisation*… Trộn chuẩn chính tả là dấu hiệu văn bản ghép từ nhiều nguồn. Chọn một chuẩn (khuyến nghị British English vì đang chiếm đa số) rồi find-replace toàn văn: behavior→behaviour, labeled→labelled, rigor→rigour, organization→organisation, normalization→normalisation (chú ý giữ nguyên tên riêng/trích dẫn).

**3.7. Dấu gạch ngang không nhất quán.** Em-dash "—" (36 lần), en-dash "–" và hyphen "-" dùng lẫn lộn cho cùng một chức năng ngắt câu ("regions that are packed or encrypted, and the regions that contain readable text - all at the same time"). Em-dash dày đặc là một tell nhẹ của văn AI; quan trọng hơn là sự thiếu nhất quán. Chọn một ký tự (khuyến nghị en-dash có khoảng trắng, hoặc em-dash không khoảng trắng) và thống nhất toàn văn.

**3.8. Câu ba nhịp (rule of three) mật độ cao.** "verified labels, leakage-free splitting, and per-source error reporting"; "grouped leakage-free splitting, multi-source benign data, per-source error reporting…"; "the same repositories, the same collection period, a similar mix…". Từng câu tốt, nhưng khi 3–4 câu liên tiếp đều ba nhịp thì văn bản có "nhịp máy". Thỉnh thoảng phá nhịp bằng câu hai vế hoặc câu ngắn 5–7 từ.

---

## 4. Những phần KHÔNG giống AI — nên giữ nguyên

Phần phân tích §4.3–4.10 và §5.3 là tài sản của báo cáo: có số liệu bám sát bảng ("its advantage… is about seven times the standard deviation across seeds, so it is not seed noise"), có nhận định bất đối xứng ("Going narrower costs nothing statistically; going wider costs both accuracy and computation"), có kết quả âm tính được phân tích thay vì giấu (RAT bias, ConnectWise, entropy shortcut §4.10.6), và có những câu ngắn dứt khoát ("The cost picture is decisive."). Văn AI thuần túy hiếm khi tự nhận "this risk could not be measured" kèm đề xuất hai thí nghiệm kiểm chứng cụ thể. **Không cần sửa văn phong các phần này** — chỉ cần kéo phần đầu báo cáo lên cùng chất lượng với chúng.

---

## 5. Checklist sửa theo thứ tự ưu tiên

1. Xóa đoạn template sót đầu Chương 4 (§2.1 ở trên) — 2 phút, quan trọng nhất.
2. Đổi tiêu đề 5.1; update mục lục và cross-reference (§2.2–2.4).
3. Thống nhất chính tả British English và dấu gạch ngang (§3.6–3.7) — find-replace.
4. Chuyển bớt bullet bold-label ở Chương 1–2 thành đoạn văn (§3.1).
5. Viết lại §3.3.2, §3.4 và đoạn mở đầu Chương 6 bằng giọng của Chương 4 (§3.2).
6. Giảm "honest" xuống 2–3 lần, "rather than" xuống ~20 lần (§3.3–3.4).
7. Gỡ lặp nguyên văn giữa Chương 1/2/3 bằng câu dẫn chiếu (§3.5).

Lưu ý cuối: các công cụ "AI detector" (GPTZero, Turnitin AI…) cho kết quả không ổn định và không nên coi là chuẩn. Thứ thực sự khiến hội đồng nghi ngờ là các lỗi ở Mục 2 (template sót, mục lục lệch) và sự chênh giọng giữa các chương — sửa được hai thứ đó thì báo cáo an toàn hơn nhiều so với việc chạy qua bất kỳ máy dò nào.
