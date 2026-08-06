# Bàn giao model PHÂN LOẠI HỌ (family classification) — cho dashboard

Bổ sung cho bản bàn giao phát hiện (`dashboard_handoff`). Dashboard chạy **2 model nối tiếp**:
1. **Phát hiện** (bản trước): benign vs malware → `% là mã độc`.
2. **Phân loại họ** (bản này): nếu là malware → `% thuộc từng họ` (16 lớp) → suy ra `% hành vi`.

## Nội dung thư mục

| File | Vai trò |
|------|---------|
| `family_densenet121_best.pt` | Checkpoint DenseNet121, 16 lớp (run tốt nhất, seed 2026, macro-F1 0.8954). |
| `channel_stats_family.json` | mean/std per-channel để normalize — **KHÁC** stats của model phát hiện, phải dùng đúng bản này. |
| `family_map.json` | Tên 16 lớp; `classes[i]` = tên của chỉ số lớp `i` (0..15). Thứ tự này = thứ tự output. |
| `family_behavior.csv` | Bảng họ → hành vi (đủ 16 lớp) để suy ra `% hành vi`. |
| `model_config_family.json` | Cấu hình + metrics test. |
| `metrics/` | `family_metrics.json`, `per_class.csv` (P/R/F1 từng lớp), `confusion_family.png`. |
| `src_models/factory.py` | Hàm dựng model (giống bản phát hiện). |
| `src_preprocessing/` | `channels.py`, `bytes_to_image.py` — sinh ảnh 3 kênh từ byte (GIỐNG HỆT bản phát hiện). |

## Cách nạp & chạy (PyTorch)

```python
import json, torch
from src_models.factory import build_model
from src_preprocessing.bytes_to_image import bytes_to_image  # trả ảnh 3xHxW

# 1) Tên lớp
classes = json.load(open("family_map.json"))["classes"]   # 16 tên, đúng thứ tự output

# 2) Dựng model + nạp trọng số
model = build_model("densenet121", num_classes=16, in_chans=3, pretrained=False)
ckpt = torch.load("family_densenet121_best.pt", map_location="cpu")
model.load_state_dict(ckpt["model"] if "model" in ckpt else ckpt)
model.eval()

# 3) Tiền xử lý ĐÚNG như lúc train: ảnh 3 kênh (gray+entropy+ascii), resize 224,
#    normalize bằng channel_stats_family.json (KHÔNG dùng stat ImageNet).
st = json.load(open("channel_stats_family.json"))
# ... dựng tensor 1x3x224x224 đã normalize theo st["mean"], st["std"] ...

# 4) Suy luận
with torch.no_grad():
    probs = torch.softmax(model(x), dim=1)[0]     # 16 xác suất
top = probs.argmax().item()
print("Họ dự đoán:", classes[top], f"{probs[top]*100:.1f}%")
```

## Suy ra `% hành vi` từ xác suất họ

Cộng dồn xác suất các họ có cùng hành vi (dựa `family_behavior.csv`, cột `behavior`):

```python
import csv
beh = {r["family"]: r["behavior"] for r in csv.DictReader(open("family_behavior.csv"))}
agg = {}
for i, name in enumerate(classes):
    agg[beh[name]] = agg.get(beh[name], 0.0) + float(probs[i])
# agg = {"backdoor": 0.72, "stealer": 0.15, ...} → liệt kê % từng hành vi
```

## 3 điều BẮT BUỘC nhớ

1. **Dùng đúng `channel_stats_family.json`** cho model này — khác stats của model phát hiện. Dùng nhầm → kết quả sai.
2. **Thứ tự lớp cố định theo `family_map.json`** — đừng tự sort lại; output chỉ số `i` ↔ `classes[i]`.
3. **Tiền xử lý ảnh phải y hệt lúc train** (3 kênh byte, resize 224, normalize per-channel bằng stats train) — KHÔNG dùng `preprocess_input`/stat ImageNet. Chỉ đọc byte, KHÔNG chạy file.

## Chất lượng (test, 16 lớp)

macro-F1 **0.8954** · weighted-F1 0.9357 · accuracy 0.9357 · top-3 0.9674.
Nhầm lẫn chủ yếu giữa các sub-family RAT gần nhau (xem `metrics/confusion_family.png`, `per_class.csv`).
