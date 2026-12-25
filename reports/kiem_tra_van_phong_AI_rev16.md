# Kiểm tra văn phong AI (lần 2) — Thesis Report SU26IA09_rev16.docx

**Ngày kiểm tra:** 19/08/2026 · So sánh trực tiếp với rev15 theo checklist trong `kiem_tra_van_phong_AI_rev15.md`.

---

## 1. Kết luận

Rev16 là một bước tiến lớn. Các lỗi nghiêm trọng nhất đã được xử lý, những phần rủi ro cao (Chương 1.4, 2.2, 2.3, 3.3.2, 3.4, mở đầu Chương 6) đã được viết lại thành văn xuôi tự nhiên và giờ cùng giọng với phần thực nghiệm. Mức rủi ro tổng thể giảm từ "cao ở nhiều chương" xuống **thấp–trung bình toàn văn bản**. Còn lại một lỗi kỹ thuật bắt buộc phải sửa (mục lục chưa cập nhật) và một nhóm chi tiết nhỏ nên dọn nốt.

## 2. Đối chiếu checklist rev15 — những gì ĐÃ sửa tốt

Đoạn hướng dẫn template sót ở đầu Chương 4 đã được xóa hoàn toàn. Tiêu đề 5.1 trong thân bài đã đổi thành "The Research Problem in Brief". Các bullet "Nhãn In Đậm: giải thích" ở §1.4, §2.2, §2.3 và §3.4 đã chuyển thành đoạn văn liền mạch, đọc tự nhiên hơn hẳn (ví dụ "The first gap is representational…", "The dashboard also lets SOC teams tune the decision threshold…"). §3.3.2 bỏ được các thuật ngữ tự chế: "co-aligned 3-channel composite spatial tensor" → "a three-channel image whose channels are aligned pixel by pixel"; "necessitates substantial hardware assets" và "maximum file ingestion ceiling" đã thay bằng cách nói thường. Mở đầu Chương 6 không còn "synthesizes the overarching conclusions… ever-evolving cybersecurity landscape".

Về tần suất từ ngữ: *honest* giảm từ 9 xuống 3 (giữ đúng chỗ đắt: tiêu đề 6.1.4 và §5.1.2 — hợp lý); *rather than* giảm từ 50 xuống 33; *utilize/utilized* giảm từ nhiều chỗ xuống còn 3. Chính tả đã thống nhất British English gần như toàn bộ: behavior 14→1, labeled 2→0, organization→0, artifact→0. Dấu câu đã chuyển nhất quán sang en-dash (101 chỗ). Các cross-reference hỏng đã sửa: bỏ tham chiếu "(§3.4)" sai, bỏ "Table 3.7" không tồn tại, "Table 3.9" đổi thành "Table 4.14".

## 3. Việc BẮT BUỘC còn lại: cập nhật mục lục

Thân bài đã đổi nhưng **TOC vẫn là bản cũ**: còn ghi "4.10. Summary of Results 51" (thân bài thực tế là 4.10 Comparison with Established Detection Methods + 4.11 Summary of Results, với 9 tiểu mục 4.10.1–4.10.9 chưa có trong TOC) và còn ghi "5.1 Restate the Research Problem or Objectives" (thân bài đã đổi tên). Số trang từ Chương 4 trở đi cũng lệch. Đây chính là loại lỗi khiến người chấm nghi văn bản không được rà soát.

Cách sửa trong Word: click vào mục lục → **F9** (hoặc References → Update Table) → chọn **"Update entire table"**. Làm tương tự với List of Tables và List of Equations nếu chúng cũng là field.

## 4. Chi tiết nhỏ nên dọn nốt (không khẩn cấp)

**Chính tả Anh-Mỹ còn sót 6 chỗ:** "model behavior" trong bảng Thesis Structure (Table 1, dòng Chapter 5); "normalize" ở §2.1.6 và "normalized" ở §3.3.2 (→ normalise/normalised); "utilization" ở §1.3.2, "Utilizes" ở §2.1.4 (mục VGG16), "Utilizing" ở §3.3.2 (→ usage / Uses / Using).

**Dấu gạch còn sót:** khoảng 10 chỗ trong văn xuôi vẫn dùng hyphen có khoảng trắng " - " thay vì en-dash "–" (ví dụ §4.3.1 "four of the five metrics - accuracy…", §4.9 "…a human should review it” - and not…", §5.1.2 và §5.3.4 dạng "…help? - build…"), cùng 2 dòng TOC "Finding 1 - / Finding 2 -". Sáu em-dash "—" còn lại nằm trong bảng và References — chấp nhận được.

**Cụm "must be stated" (4 lần) + "stated plainly/openly/clearly" (5 lần) chưa giảm.** Đây là dấu vết giọng lặp còn rõ nhất trong rev16. Gợi ý thay ở khoảng một nửa số chỗ: "One qualification must be stated" → "One caveat applies"; "must be stated openly" → "is worth acknowledging directly"; "It should be stated clearly that…" → bỏ hẳn phần đệm, vào thẳng nội dung.

**Lặp nội dung giữa các chương vẫn còn:** đoạn giải thích MalImg/BIG2015 không phù hợp vẫn xuất hiện ba lần gần nguyên văn (§1.2, §2.1.6, §3.2.1) và cụm "packing, encryption, polymorphism, and metamorphism" vẫn hai lần (§1.1, §2.1.1). Ở §3.2.1 chỉ cần rút còn một câu dẫn chiếu về §2.1.6; ở §1.2 rút ngắn còn 1–2 câu vì Chương 2 mới là nơi phân tích đầy đủ.

**§1.2 vẫn giữ 5 tiêu đề nhãn** ("The Limitations of Single-Channel Grayscale Representations:", "The Absence of a Suitable Public Image Dataset:"…). Vì đây là mục Problem Statement có cấu trúc 5 khía cạnh được giới thiệu trước nên chấp nhận được; nếu muốn triệt để thì đổi thành câu mở đoạn ("The first issue concerns the representation itself.") giống cách §2.2 đã được sửa.

## 5. Đánh giá rủi ro sau rev16

| Phần | rev15 | rev16 |
|---|---|---|
| Chương 1 | Cao | Trung bình (còn lặp nội dung + nhãn §1.2) |
| Chương 2 | Cao | Thấp–Trung bình |
| Chương 3 | Cao (3.3.2, 3.4) | Thấp |
| Chương 4–5 | Thấp | Thấp |
| Chương 6 | Trung bình–Cao | Thấp |
| Lỗi kỹ thuật | Template sót + TOC lệch | **Chỉ còn TOC lệch** |

Thứ tự làm nốt: (1) update mục lục — 1 phút, bắt buộc; (2) find-replace 6 chỗ chính tả; (3) thay một nửa số "must be stated / stated openly"; (4) gỡ lặp MalImg/BIG2015. Sau bốn việc đó, văn bản ở trạng thái mà mình đánh giá là an toàn để nộp xét về mặt văn phong.
