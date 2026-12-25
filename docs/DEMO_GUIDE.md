# Hướng dẫn chạy demo MalVision Lab trên Kali

Ghi lại quy trình chạy backend + frontend để demo trực tiếp cho hội đồng bảo vệ DATN. IP Kali VM cố định (không dùng DHCP): `192.168.61.131`.

## 0. Yêu cầu một lần (đã setup xong, không cần lặp lại)

- `~/DATN/malvision-backend/venv` — virtualenv Python đã cài `requirements.txt` (gồm `python-dotenv`).
- `~/DATN/malvision-frontend/node_modules` — đã chạy `npm install` (Node.js cài qua NodeSource, không dùng apt repo Kali).
- `~/DATN/malvision-backend/.env`:
  ```
  MAX_UPLOAD_BYTES=31457280
  ARTIFACT_TTL_SECONDS=86400
  CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://192.168.61.131:5173
  ```
- `~/DATN/malvision-frontend/.env`:
  ```
  VITE_BACKEND_URL=http://192.168.61.131:8000
  ```

## 1. Chạy Backend (Terminal 1)

```bash
cd ~/DATN/malvision-backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Đợi thấy dòng:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Giữ terminal này **mở suốt buổi demo** — không đóng, không Ctrl+C.

Cảnh báo `NNPACK.cpp:56] Could not initialize NNPACK! Reason: Unsupported hardware.` khi phân tích file là **bình thường** — do CPU ảo hóa trong VM không hỗ trợ tập lệnh tăng tốc, PyTorch tự fallback về CPU chuẩn. Không ảnh hưởng kết quả.

Kiểm tra nhanh backend sống chưa: mở trình duyệt `http://192.168.61.131:8000/api/health`, phải thấy `"status": "ready"`.

## 2. Chạy Frontend (Terminal 2 — mở terminal mới)

```bash
cd ~/DATN/malvision-frontend
npm run dev -- --host
```

Đợi thấy dòng dạng:
```
➜  Network: http://192.168.61.131:5173/
```

## 3. Mở giao diện demo

Trình duyệt trên Kali → `http://192.168.61.131:5173`

**Lưu ý:** phải dùng địa chỉ IP `192.168.61.131`, không dùng `localhost` — vì `.env` frontend trỏ thẳng backend theo IP, và CORS backend chỉ whitelist đúng IP này.

Từ giao diện **Analyze Sample**: kéo thả hoặc chọn file PE (`.exe`/`.dll`), bấm **Run analysis**. Kết quả trả về gồm:
- Ảnh grayscale / entropy / ASCII-ratio / composite (3 kênh)
- Điểm detector (malware_score) + ngưỡng
- Top family (16 lớp, closed-set)
- Behavior multi-label (6 nhãn, sigmoid)
- Grad-CAM cho cả 3 model (nếu detector vượt threshold)

## 4. Tắt sau khi demo xong

- Terminal 1: `Ctrl+C` để dừng uvicorn, rồi `deactivate` để thoát venv.
- Terminal 2: `Ctrl+C` để dừng Vite dev server.

## Xử lý sự cố thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Frontend báo "The analysis service could not be reached" | Backend chưa chạy / đã tắt | Kiểm tra Terminal 1 còn dòng `Uvicorn running` không, chạy lại nếu cần |
| Console báo `CORS Missing Allow Origin` | Origin frontend không khớp `CORS_ALLOWED_ORIGINS` trong `.env` backend | Sửa `.env`, **khởi động lại uvicorn** (không chỉ reload trang) |
| `npm install` báo lỗi 404 tải `nodejs`/`node-*` từ `http.kali.org` | Mirror Kali lệch, gói `.deb` chưa đồng bộ | Cài Node.js qua NodeSource thay vì apt của Kali (xem `docs/ENVIRONMENT.md` nếu cần lại lệnh) |
| Sửa `.env` xong nhưng lỗi CORS vẫn còn | `.env` chỉ được đọc lúc **khởi động** process (qua `python-dotenv`, thêm ở `app/config.py`) | Luôn restart uvicorn sau khi sửa `.env`, không đủ nếu chỉ F5 trình duyệt |
| IP Kali đổi (nếu sau này chuyển sang DHCP) | Origin/URL hard-code theo IP cũ | Cập nhật lại `CORS_ALLOWED_ORIGINS` (backend `.env`) và `VITE_BACKEND_URL` (frontend `.env`), restart cả hai |

## Ghi chú kỹ thuật

- Cả 3 model (`detector`, `family`, `behavior`) dùng kiến trúc DenseNet121, load từ `models/*/*.pt`.
- Pipeline gated: `family` và `behavior` chỉ chạy khi `detector.malware_score >= threshold` (mặc định 0.5).
- Ảnh byte dùng width cố định 448, resize về 224×224 khi đưa vào model.
- File không bao giờ được thực thi — chỉ đọc bytes tĩnh (static analysis).
