# LABEL_VERIFICATION.md — Kiểm chứng & làm sạch nhãn (S6.3)

> Tài liệu ghi lại toàn bộ quá trình **kiểm chứng nhãn độc lập** cho dataset và **làm sạch** các nhãn sai. Đây là một đóng góp phương pháp luận chính của đồ án. Cập nhật: 2026-07-27. Liên quan: `docs/DATASET_PIPELINE.md` (thu thập/gán nhãn gốc), `docs/BACKLOG.md` S6.3.

---

## 0. Vì sao phải kiểm chứng nhãn

Phân tích lỗi (S6.2/S6.3) trên 4 model phát hiện cho thấy nhóm **RAT** tụt **8–9 điểm % accuracy** so với tổng thể, **nhất quán trên cả 4 kiến trúc**. Đào sâu bằng VirusTotal cho các mẫu RAT model bỏ sót: nhiều mẫu **VirusTotal báo SẠCH (0 engine)**. Giả thuyết: kho **Ultimate-RAT-Collection gán nhãn theo TÊN THƯ MỤC** → mọi file trong thư mục builder (kể cả DLL phụ trợ, builder GUI .NET sạch) đều bị gán "malware". Cần kiểm chứng lại **toàn bộ** nhãn bằng nguồn độc lập.

---

## 1. Phương pháp

### 1.1 VirusTotal theo HASH (an toàn)
Chỉ gửi **SHA-256** đi hỏi VirusTotal ("VT biết gì về file có vân tay này?"), **KHÔNG upload file**. Không mẫu PE nào rời VM cô lập → giữ nguyên nguyên tắc an toàn của đồ án. VT đã có sẵn các mẫu này (người khác nộp trước) nên tra ra ngay.

Hạ tầng (`scripts/verify_virustotal.py`):
- **Xoay nhiều API key** (`KeyPool`): mỗi Gmail = 1 key (4 req/phút, ~500/ngày). *Lưu ý thực tế: VirusTotal giới hạn theo IP, nên nhiều key trên cùng máy KHÔNG nhân quota tuyến tính.*
- **Cache chung** `vt_cache.json`: hash đã tra không hỏi lại (miễn phí khi chạy lại).
- **Resumable + dừng sạch khi hết quota**: chạy lại lệnh cũ là cộng dồn.
- Hàng đợi **xáo trộn (seed 42)** → dừng giữa chừng vẫn ước lượng không thiên lệch.

### 1.2 ClamAV cục bộ (nguồn thứ hai, cho benign)
`scripts/vm_verify_files_kali.py` chạy **trong Kali**: quét ClamAV theo lô (CSDL nạp 1 lần/lô) + đọc chữ ký số Authenticode + đặc trưng PE (.NET/GUI). Chỉ đọc bytes, không thực thi. File PE Windows **không chạy được trên Linux** → an toàn tuyệt đối.

### 1.3 Quy tắc phán định (áp CHUNG mọi nguồn, HAI CHIỀU)
`scripts/make_clean_labels.py`:

| Dòng | Điều kiện VT | Hành động |
| :---- | :---- | :---- |
| **malware** (label=1) | 0 engine | → chuyển **benign** (nhãn sai) |
| | 1–4 engine hoặc not_found | → **loại** (vùng xám) |
| | ≥5 engine | giữ malware (đúng) |
| **benign** (label=0) | >2 engine | → **loại** (thực ra là malware — nguy hiểm) |
| | ≤2 engine / not_found / chưa tra | giữ benign |

Ngưỡng: `DROP_MAX=4`, `KEEP_MIN=5`, `BENIGN_MAX=2`.

---

## 2. Độ phủ — 100% dataset

| Nguồn | Số mẫu | Đã tra VT | Công cụ |
| :---- | ----: | ----: | :---- |
| RAT (Ultimate-RAT-Collection) | 11.506 | 100% | `vt_rat_full.csv` |
| figshare (malware + benign) | 9.940 | 100% | `vt_figshare.csv` |
| benign hệ thống/tool | 4.859 | 100% | `vt_benign.csv` (+ ClamAV) |
| MalwareBazaar | 1.035 | 100% | `vt_malwarebazaar.csv` |
| **TỔNG** | **27.340** | **100%** | |

---

## 3. Phát hiện chính

### 3.1 RAT — nhãn bẩn LỚN (~17–21%)
- **2.447 mẫu (21,3%)** VT báo 0 engine → **nhãn sai**, chuyển sang benign.
- **~1.091 mẫu** vùng xám (1–4 engine / not_found) → loại.
- Nhãn bẩn **rải khắp các thư mục builder** (không gom cụm) → phải lọc từng file, không thể bỏ theo thư mục.
- Đối chiếu: mẫu RAT-payload thật từ **MalwareBazaar (njrat, RemcosRAT) recall 100%**, chỉ mẫu từ kho builder mới lọt → khẳng định vấn đề là **cách gán nhãn**, không phải mã độc.

### 3.2 MalwareBazaar — sạch gần tuyệt đối
- **99,6% confirmed_malware** (≥5 engine), 0 mẫu 0-engine, 0 not_found. Chỉ 4 mẫu vùng xám bị loại. → nhãn nguồn này **đáng tin**, không cần sửa.

### 3.3 figshare — dataset học thuật, nhãn tốt
- Phía **malware (8.970): 100% confirmed_malware** — không mẫu nào sai.
- Phía **benign (970): 928 sạch, 40 ở 1–2 engine (vẫn sạch), 2 mẫu >2 engine** → 2 benign thực ra là malware, đã loại.

### 3.4 benign hệ thống/tool
- **VirusTotal:** 4.802/4.859 confirmed_clean, 45 not_found (file Windows hiếm), 10 ở 1–2 engine, **2 mẫu `nircmd`** bị gắn **PUA/Riskware** (NirCmd là công cụ NirSoft hợp lệ nhưng lưỡng dụng — KHÔNG phải malware thật; loại bảo thủ).
- **ClamAV (Kali, 5.829 benign):** 5.828 sạch, **1 mẫu bị gắn cờ** → xử lý riêng.

---

## 4. Dataset sạch cuối

`make_clean_labels.py` sinh (KHÔNG ghi đè bản gốc):

| File | Trước | Sau |
| :---- | ----: | ----: |
| `labels_clean.csv` | 27.340 | **26.241** (8.272 benign + 17.969 malware) |
| `split_clean_{train,val,test}.csv` | — | 10.090 / 2.166 / 2.163 (~1,4:1) |
| `sweep_clean_{train,val,test}.csv` | — | 5.450 / 1.170 / 1.176 (~2,57:1) |

Tổng thay đổi ở labels: **2.447 malware→benign · 1.095 malware loại · 4 benign loại** (2 figshare malware thật + 2 nircmd PUA).

Mẫu malware→benign gắn `family = benign_from_<họ cũ>` → đồng thời **đa dạng hoá lớp benign** (thêm nguồn builder .NET) → **giảm bias nguồn**.

---

## 5. Bộ script

| Script | Vai trò |
| :---- | :---- |
| `verify_virustotal.py` | Engine tra VT (KeyPool, cache, resumable); chế độ `--hashes` |
| `scan_malwarebazaar_vt.py` | Kiểm chứng MalwareBazaar (xác nhận malware) |
| `scan_figshare_vt.py` | Kiểm chứng figshare (2 chiều, ưu tiên benign) |
| `scan_benign_vt.py` | Kiểm chứng benign còn lại (2 chiều) |
| `vm_verify_files_kali.py` | ClamAV + chữ ký + PE trên file thật (Kali) |
| `make_clean_labels.py` | Áp quyết định → labels_clean + split_clean + sweep_clean |
| `error_analysis.py` | Phân tích lỗi FP/FN, recall theo họ, sweep ngưỡng |

---

## 6. Giới hạn đã biết

- **Nhãn builder RAT (621 thư mục)** không tin cậy (theo tên thư mục); đồ án gộp RAT thành 1 lớp — xem `docs/EXPERIMENT_FAMILY.md`.
- **2 mẫu nircmd bị loại KHÔNG phải malware** — là công cụ hợp lệ bị AV gắn PUA; loại để nhất quán quy tắc, không nên hiểu là "benign chứa mã độc".
- **Kiểm tra temporal không khả thi** — `first_seen` trong `labels.csv` rỗng 100%. *(Cột `first_submission` trong các file `vt_*.csv` CÓ dữ liệu → có thể khôi phục mốc thời gian để làm temporal về sau — hướng mở.)*
- **ClamAV cho malware là cross-check yếu** (bỏ sót mẫu né tránh); VirusTotal là nguồn chính.

---

## 7. Câu cho báo cáo

> *"Toàn bộ 27.340 mẫu được kiểm chứng nhãn độc lập bằng VirusTotal (theo SHA-256, không upload file), bổ sung ClamAV cục bộ cho lớp benign. Phát hiện chính: ~17–21% nhãn ở kho RAT sai do gán theo tên thư mục (2.447 mẫu thực ra sạch, đã chuyển sang benign); các nguồn còn lại có nhãn tin cậy cao (MalwareBazaar 99,6%, figshare 100% phía malware). Dataset sạch cuối: 26.241 mẫu. Mọi model được huấn luyện lại trên nhãn sạch (`*_clean.csv`)."*
