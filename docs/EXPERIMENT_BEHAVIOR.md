# Thiết kế phân loại theo HÀNH VI (multi-label) — quyết định đã chốt

> Tài liệu ghi lại các quyết định cho bài **phân loại hành vi malware** (tách riêng khỏi bài phân loại họ 16 lớp). Cập nhật: 2026-08-02.

## 1. Mục tiêu & định vị

- Bài **mới, độc lập** với phân loại họ 16 lớp: dự đoán **hành vi** của malware từ ảnh byte 3 kênh.
- **Multi-label**: một mẫu có thể mang nhiều hành vi cùng lúc (vd XWorm = backdoor + stealer + ransomware + worm).
- Đóng khung như **câu hỏi nghiên cứu**: *"Bao nhiêu phần hành vi malware suy được từ biểu diễn ảnh byte TĨNH?"* — kết quả per-label sẽ chỉ ra hành vi nào ảnh học tốt, hành vi nào không.

## 2. Nguồn dữ liệu — CHỐT: thuần MalwareBazaar

- Dựng **dataset mới hoàn toàn từ MalwareBazaar**, không trộn với figshare/RAT-collection.
- Lý do: dataset hiện tại trộn nguồn → chỉ phần Bazaar mới có nhãn hành vi; thuần Bazaar thì **mọi mẫu đều có tag + thường có report Triage** → nhãn đồng đều.

## 3. Taxonomy hành vi — CHỐT: 6 nhãn

Chọn các hành vi **được nhiều họ chia sẻ** (để có tín hiệu multi-label thật, tránh model đi tắt theo họ). 5 nhãn đầu dồi dào trên Bazaar; worm thêm để **bám sát các họ figshare** (LimeRat/XWorm lan USB):

| # | Hành vi | Độ sẵn có Bazaar | Ghi chú |
|---|---------|------------------|---------|
| 1 | **backdoor** (RAT) | dồi dào | tín hiệu mạnh nhất, rất nhiều họ |
| 2 | **stealer** | dồi dào | RedLine, AgentTesla, Formbook, Vidar, Raccoon... |
| 3 | **loader** | dồi dào | Emotet, SmokeLoader, GuLoader, IcedID... |
| 4 | **ransomware** | dồi dào | LockBit, Phobos, Makop, StopCrypt, Conti... |
| 5 | **banking-trojan** | dồi dào | TrickBot, Zloader, Qbot, Dridex... |
| 6 | **worm** *(thêm 2026-08-02)* | trung bình | tự lan (USB/mạng): Phorpiex, Gamarue, XWorm, LimeRat... |

**Đã BỎ adware (2026-08-02):** MalwareBazaar **cố ý loại adware/PUA** theo chính sách submit ("Adware is not malware... refrain from submitting Adware" — FAQ). Nên adware **không lấy được từ nguồn thuần Bazaar**; giữ nó buộc phải trộn nguồn figshare → phá vỡ nguyên tắc "thuần Bazaar". → taxonomy còn **6 nhãn**.

**Lý do KHÔNG dùng nguyên 5 hành vi figshare** (scareware, rootkit, click-fraud, adware): thuộc thời kỳ cũ (~2012) hoặc bị Bazaar loại, **rất ít/không có trên Bazaar**. Ta giữ tinh thần figshare qua **worm** thay vì toàn bộ.

**Lưu ý mất cân bằng nguồn — ĐẶT MỤC TIÊU MẪU LINH HOẠT:**
- backdoor/stealer/loader/ransomware/banking: mục tiêu ~**1000/nhãn**.
- **worm**: ít hơn → ~300–500.
- **KHÔNG cap** số mẫu (cap khó cho multi-label: một file nhiều nhãn, bỏ để cap nhãn này sẽ kéo tụt nhãn khác). Giữ toàn bộ; xử lý mất cân bằng ở **loss** bằng `pos_weight` per-label trong `BCEWithLogitsLoss`. Mức lệch ~2:1 là nhẹ.

## 4. Nguồn nhãn hành vi — 4 NGUỒN (cập nhật 2026-08-03)

Kết hợp 4 nguồn per-sample, bổ sung nhau. Nhãn train dùng ở mức **6 vai trò** (backdoor/stealer/loader/ransomware/banking/worm).

| Nguồn | Bản chất | Vai trò trong đồ án | Script | Chạy ở |
|-------|----------|---------------------|--------|--------|
| **ClarAVy (BEH tag)** | đồng thuận AV per-sample, chuẩn hóa từ VirusTotal | **NHÃN CHÍNH** — BEH map ~1:1 sang 6 vai trò | `vt_cache_to_jsonl.py` → `claravy` → `parse_claravy.py` | host |
| **Capa** | năng lực TĨNH từ byte (ATT&CK technique) | **bằng chứng tĩnh** — xác thực, cùng nguồn tĩnh với model ảnh | `run_capa_labels.py` | Kali |
| **Triage/ATT&CK động** | sandbox ĐỘNG trên cloud (tria.ge) | **tầng động** — ATT&CK quan sát khi chạy (phủ một phần) | `fetch_triage.py` | host |
| **VirusTotal** | đồng thuận đa-AV | **xác nhận là malware** + là đầu vào cho ClarAVy | `scan_malwarebazaar_vt.py` | host |
| Bảng họ→vai trò | giả định theo họ | **neo/đối chiếu**, phủ 100% khi nguồn khác trống | `behavior_family_map.csv` | host |

**Vì sao ClarAVy làm nhãn chính (thay cách map họ):** per-sample, khớp 6 vai trò, dùng lại dữ liệu VT sẵn có, **không mù .NET/packed** như Capa. Vẫn là silver-standard (đồng thuận AV) → nêu rõ hạn chế; đặt ngưỡng **≥5 phiếu AV** cho BEH tag để lọc nhiễu.

**Mức ATT&CK:** Capa cho technique (Txxxx), Triage cũng technique → khi cần gom về **TACTIC** cho phân tích (technique quá thưa cho ảnh).

**Chạy song song (host 16GB — chỉ Capa nặng):** Capa trong **Kali**; VT + ClarAVy + Triage đều nhẹ (API/hash) chạy trên **host**. Cấu hình Kali: 6 vCPU, 6–8GB RAM, 60GB disk (Capa `--workers 4`). Xem `docs/ENVIRONMENT.md`.

**Giới hạn phải nêu:** ClarAVy/VT = ý kiến AV (silver, nhãn thiếu); Capa mù .NET/packed; Triage phủ một phần (không mẫu nào cũng có report). → dùng làm **bằng chứng khẳng định**, không phủ định/loại mẫu.

## 5. Chiến lược lấy mẫu — CHỐT

- **Đa dạng theo họ**: mỗi hành vi lấy từ **nhiều họ khác nhau** (vd stealer gộp 5 họ × ~200) → buộc model học *đặc trưng hành vi*, không đi tắt theo họ. Đây là điểm cốt lõi khiến đây là *bài hành vi thật*.
- Mục tiêu ~**1000 mẫu/hành vi** (worm có thể ít hơn). API Bazaar trả tối đa 1000/lượt.
- **CHỈ file PE (exe/dll)** — `--file-types exe,dll`. MalwareBazaar có nhiều mẫu .vbs/.js/.hta/.doc (nhất là AsyncRAT/njrat là script dropper); phải lọc bỏ để đồng nhất với pipeline ảnh-byte và so sánh được với detect/family (vốn toàn PE). Trộn PE + script → model học "PE vs script" thay vì hành vi.
  > Hệ quả: tỉ lệ PE mỗi họ khác nhau → đặt `--per-signature` cao hơn (vd 500) để bù các họ nhiều script. Log in "(Y là PE)" mỗi họ để theo dõi.
- **Dedup theo SHA-256**; một file trùng ở nhiều hành vi → giữ 1 file, gán **nhiều nhãn** (đúng multi-label).
- Kéo trong **Kali cô lập**, query theo tag/họ, không upload file; chỉ ảnh PNG + metadata rời VM.

## 6. Mô hình & đánh giá

- Đầu ra **sigmoid + BCEWithLogitsLoss** (mỗi hành vi một nơ-ron nhị phân), ngưỡng riêng từng nhãn.
- Chia tập bằng **iterative stratification** (phân tầng cho multi-label).
- Metrics: **per-label F1, macro-F1, mAP, per-label AUC**; mất cân bằng dùng `pos_weight`.
- Tái dùng pipeline ảnh 3 kênh + backbone hiện có; thêm chế độ `--multilabel` vào `train_family.py`.

## 7. Tập demo (holdout)

- Chừa ra **6 mẫu** (một mẫu/hành vi, mỗi mẫu một họ khác nhau), **loại khỏi train/val/test**, ghi `demo_holdout_behavior.csv`.
- Giữ PE thô trong Kali; demo bằng **ảnh** trên host hoặc chạy **full trong VM**. KHÔNG đưa PE thô lên host.

## 8. Hạn chế phải nêu trong báo cáo (trung thực)

1. **Nhãn thiếu (incomplete multi-label)**: vắng một tag ≠ không có hành vi đó → đánh giá có thể phạt oan; nêu rõ.
2. **Trần tĩnh→động**: ảnh byte tĩnh khó suy các hành vi runtime (C2, kỹ thuật lúc chạy). Một số hành vi có dấu tĩnh (đóng gói→entropy, chuỗi→ASCII) học được, số khác không.
3. **Nhãn silver-standard**: dựa đồng thuận AV/tag/sandbox, không phải chân lý xác minh tuyệt đối; tránh vòng lặp train↔eval cùng nguồn nhãn.
4. **RAT collection là builder**: nếu về sau trộn, hành vi builder khác payload.

## 9. Trình tự thực hiện

> **Trạng thái thực tế xem §10** (kế hoạch dưới đây đã điều chỉnh: nhãn chính thành **ClarAVy**, Triage lấy qua **MB get_info** thay vì tria.ge do bị Cloudflare chặn).

1. Chốt taxonomy 6 hành vi (đã xong) + soạn bảng *behavior → tập họ/tag*.
2. Thêm chế độ `--tags` (get_taginfo) cho `collect_malwarebazaar.py`.
3. Kéo mẫu trong Kali (đa dạng theo họ) + lấy `vendor_intel`/Triage.
4. Gán nhãn multi-label + dedup + tách 6 mẫu demo.
5. `make_behavior_split.py` (iterative stratified) + `channel_stats`.
6. Train `--multilabel` + báo cáo per-label + phân tích hành vi nào ảnh tĩnh đoán được.

## 10. TRẠNG THÁI & SỐ LIỆU CHÍNH THỨC — trước khi tạo ảnh (cập nhật 2026-08-06)

### 10.1. Số liệu dataset
- **Tổng mẫu PE (unique, đã dedup):** **9.384** (thuần MalwareBazaar, chỉ exe/dll).
- **Split multi-label (iterative stratified, seed 42):** train **6.561** · val **1.378** · test **1.445** — **mọi vai trò đều 70/15/15**.
- **Nhãn cuối `behavior_labels.csv` — nguồn nhãn:** claravy **8.124** (86.6%) · triage_vitag **938** (10.0%) · family_fallback **322** (3.4%) · **không nhãn: 0** (phủ 100%).
- **Phân bố 6 vai trò (multi-label):** loader **3.393** · ransomware **2.941** · backdoor **2.771** · stealer **2.530** · banking **978** · worm **592**. Mất cân bằng ~5.7:1 (loader/worm) → xử lý `pos_weight`, **không cap**.

### 10.2. Độ phủ 4 nguồn nhãn/bằng chứng (mỗi nguồn / 9.384)
| Nguồn | Phủ | Ghi chú |
|-------|-----|---------|
| **VT verdict** (`vt_behavior.csv`) | 9.384 (100%) | đã gộp phần thành viên quét (part2 = 5.392, mới 4.404) |
| **ClarAVy** (`behavior_claravy.csv`) | 9.384 (43 empty) | nhãn CHÍNH; gộp 2 cache VT (bạn 592MB + thành viên 276MB); `-bt 2` |
| **MB Triage `vi_tags`** (`bazaar_intel.csv`) | 8.299 có tag | qua `get_info` (né tria.ge/Cloudflare) |
| **Capa** (`capa_results.csv`) | 9.055 ok · 8.998 có capability · 8.609 có ATT&CK | bằng chứng tĩnh (266 timeout, 63 fail = packed/.NET) |

### 10.3. Danh sách file (quy hoạch)
**Dữ liệu — `data/interim/`:** `behavior_hashlist.csv` (9.384) · `behavior_labels.csv` (nhãn cuối) · `behavior_split_{train,val,test}.csv` · `behavior_confidence.csv` (độ tin 3 nguồn) · `behavior_claravy.csv` · `bazaar_intel.csv` · `capa_results.csv` · `vt_behavior.csv` · `behavior_vt.jsonl` + `claravy_out.txt` (trung gian ClarAVy) · `vt_cache.json`+`vt_cache_teammate.json` (raw VT, **KHÔNG commit**).
**Dữ liệu — `data/external/`:** `behavior_family_map.csv` (signature → vai trò, có 13 họ ransomware bổ sung).
**Dữ liệu thô — Kali:** `data/raw/behavior_dataset/<signature>/<sha>.exe` (PE thô, **chỉ ở Kali**).
**Script — `scripts/`:** `collect_malwarebazaar.py` (kéo mẫu: lọc PE, retry, dừng khi ratelimit, fallback 7z) · `make_behavior_hashlist.py` · `scan_malwarebazaar_vt.py`+`verify_virustotal.py` · `vt_cache_to_jsonl.py` (đa-cache) · `parse_claravy.py` · `fetch_bazaar_intel.py` (Triage qua MB) · `fetch_triage.py` (tria.ge — chưa dùng, Cloudflare) · `run_capa_labels.py` (Capa, `--workers`/`--max-mb`) · `make_behavior_labels.py` · `make_behavior_split.py` · `make_verification_table.py` · `make_behavior_confidence.py` (bảng độ tin 3 nguồn).
**Môi trường:** `claravy-env` (venv Python 3.11 riêng cho ClarAVy) + shim `UltraDict.py`.
**Bàn giao:** `vt_scan_handoff.zip` (gói nhờ thành viên quét VT).

### 10.4. Còn lại để TRAIN (chưa làm)
1. **Sinh ảnh 3 kênh** cho `behavior_dataset` (Kali `preprocess.py`) → `data/processed_behavior/224/…`, scp sang host.
2. **`channel_stats_behavior.json`** trên tập train ảnh mới.
3. **Chế độ `--multilabel`** cho `train_family.py` (sigmoid + BCEWithLogitsLoss + `pos_weight` + metrics per-label/macro-F1/mAP) + config `behavior_*`.
4. Train + báo cáo per-label + đối chiếu Capa (`make_verification_table.py`).

## 11. Đồng thuận nguồn & ĐỘ TIN CẬY nhãn (cập nhật 2026-08-06)

### 11.1. BEH tag vs BEH map (làm rõ)
- **BEH tag** = tag *category* thô ClarAVy xuất (vd `BEH:ransom|15`) — taxonomy riêng của ClarAVy, hàng chục giá trị.
- **BEH map** (`BEH2ROLE` trong `parse_claravy.py`) = bảng quy đổi BEH tag → **6 vai trò đồ án**: gộp đồng nghĩa (`spyware/keylogger/infostealer→stealer`, `downloader/dropper→loader`), sửa tên lệch (`ransom→ransomware`, `rat→backdoor`), bỏ tag ngoài phạm vi (`autorun/exploit/virus...`). → Bắt buộc, để nhãn khớp đúng 6 vai trò đã chốt thay vì mớ tag lộn xộn.

### 11.2. Đính chính vai trò 3 nguồn (KHÔNG phải "chồng phiếu")
Ba nguồn **đo 3 thứ khác nhau**, nên bất đồng là bình thường: **ClarAVy** = *AV gọi tên gì*; **Triage** = *chạy làm gì (động)*; **Capa** = *code có thể làm gì (tĩnh)*. Vd loader-thả-stealer: ClarAVy→loader, Triage→stealer, Capa→injection — cả ba đúng ở khía cạnh khác nhau. → Dùng: **ClarAVy = nhãn CHÍNH**; Capa/Triage = **(a) đo độ tin (đồng thuận), (b) bù coverage, (c) soi khía cạnh khác** — KHÔNG cộng 3 nguồn ra nhãn.

### 11.3. Số liệu đồng thuận (thực đo)
- **ClarAVy ↔ Triage:** trùng khớp hoàn toàn tập vai trò chỉ **23%**; Jaccard per-role 20–45% (backdoor 45%, ransomware 40%, stealer/loader 30%, worm 29%, banking 20%). → nhãn **silver, nhiễu** — ghi rõ ở threats-to-validity.
- **Độ tin 3 nguồn** (`make_behavior_confidence.py` → `behavior_confidence.csv`): mỗi mẫu × vai trò đếm số nguồn đồng ý (0–3).
  - **High (≥2 nguồn đồng ý ≥1 vai trò): 6.123 mẫu (65%)** · low 3.114 (33%) · none 147.
  - %≥2 nguồn theo vai trò: backdoor 44 · stealer 42 · ransomware 41 · loader 40 · banking 20 · **worm 11** (worm gần như chỉ 1 nguồn).
  - Cả 3 nguồn cùng đồng ý: hiếm (cao nhất backdoor 1.119, worm 19).

### 11.4. Cách dùng độ tin
- **Train chính:** dùng nhãn `behavior_labels.csv` (ClarAVy→vitag→signature) trên toàn bộ + `pos_weight`.
- **Bản "sạch" (tùy chọn):** train/đánh giá thêm trên **tập high-confidence** (`roles_ge2` ≥2 nguồn) → so kết quả với bản full để cho thấy nhãn tin cậy hơn → model tốt hơn.
- **Báo cáo:** nêu 23% đồng thuận + 65% high-confidence như bằng chứng *minh bạch về chất lượng nhãn* (điểm cộng học thuật, không giấu).
