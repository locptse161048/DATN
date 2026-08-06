# Nhờ quét VirusTotal hộ — dataset hành vi (DATN)

Bạn chỉ cần **quét VirusTotal theo HASH** (không có file malware nào ở đây, chỉ danh sách sha256 — hoàn toàn an toàn). Kết quả gửi lại để mình gán nhãn.

## Cần chuẩn bị

1. **Python 3.10+**, cài thư viện:
   ```
   pip install requests pyyaml
   ```
2. **API key VirusTotal của BẠN** (free tại https://www.virustotal.com → Profile → API Key).
   - Free ≈ **500 lượt/ngày** (giới hạn theo IP). Nếu có nhiều key thì thêm hết, phẩy ngăn cách.

## Chạy (trong thư mục này)

Windows PowerShell:
```powershell
$env:VT_API_KEYS="key1,key2"     # hoặc 1 key
python scripts\scan_malwarebazaar_vt.py `
  --labels data\interim\behavior_hashlist.csv `
  --source behavior_bazaar `
  --report data\interim\vt_behavior.csv `
  --cache  data\interim\vt_cache.json `
  --limit 500
```

Linux/Mac:
```bash
export VT_API_KEYS="key1,key2"
python3 scripts/scan_malwarebazaar_vt.py \
  --labels data/interim/behavior_hashlist.csv \
  --source behavior_bazaar \
  --report data/interim/vt_behavior.csv \
  --cache  data/interim/vt_cache.json \
  --limit 500
```

- **Chạy MỖI NGÀY** cho tới khi in ra `con lai (chua tra): 0`. Script **tự resume**, ngắt giữa chừng chạy lại vẫn tiếp.
- `vt_behavior.csv` đi kèm đã chứa ~2.069 mẫu mình quét rồi → script **tự bỏ qua**, bạn chỉ quét phần còn lại (~7.315).
- Hết quota trong ngày nó sẽ dừng và báo — hôm sau chạy lại.

## Gửi lại cho mình (QUAN TRỌNG)

Sau khi `con lai = 0` (hoặc bất cứ lúc nào muốn gửi tạm), nén và gửi lại **2 file**:

- `data/interim/vt_cache.json`   ← **BẮT BUỘC** (chứa kết quả VT thô, mình cần cái này để gán nhãn)
- `data/interim/vt_behavior.csv` ← bảng tóm tắt

> Chỉ cần 2 file trên. Không cần gửi gì khác.

## An toàn

- Script **chỉ gửi mã băm sha256** lên VirusTotal để tra, **KHÔNG upload/không tải file** nào.
- Không có mẫu malware trong gói này.

Cảm ơn nhiều! 🙏
