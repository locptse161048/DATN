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
| `openset.py` | **(MỚI)** Thêm ô **Others** — phát hiện mẫu KHÔNG thuộc 16 họ. Xem §Ô "Others". |
| `openset_family.npz` | **(MỚI)** 16 centroid + ma trận precision + hệ số hiệu chỉnh cho `openset.py` (3,9 MB). |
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

## Ô "Others" — khi mẫu không thuộc họ nào trong 16 họ

Model 16 lớp dùng softmax nên là **tập đóng**: 16 xác suất luôn cộng bằng 1, không có ô "không thuộc họ nào". Đưa vào một mẫu thuộc **họ thứ 17** thì model vẫn ép nó vào 1 trong 16 họ, thường là rất tự tin — đo trên dữ liệu đồ án: **31,7%** mẫu họ lạ được softmax tin **trên 99%**.

`openset.py` bù đúng chỗ đó, **không cần train lại**: lấy embedding 1024 chiều ở lớp áp chót, tính khoảng cách Mahalanobis tới centroid gần nhất, rồi quy đổi sang phần trăm.

```python
from openset import OpenSetScorer

scorer = OpenSetScorer("openset_family.npz")   # nạp 1 lần khi khởi động server
result = scorer.predict(model, x)              # x: tensor 1x3x224x224 đã normalize

for it in result["items"]:                     # 17 ô, đã sắp xếp, cộng = 100%
    print(f'{it["label"]:32s} {it["percent"]:5.1f}%')

if result["warn"]:
    show_banner(result["warn_message"])
```

Kết quả trả về:

| Khoá | Ý nghĩa |
|------|---------|
| `items` | 17 ô (16 họ + Others), đã sắp xếp giảm dần, tổng = 100%. Mỗi ô có `label`, `percent`, `is_others`. |
| `top_family` | Họ khả dĩ nhất **trong 16 họ** (bỏ qua Others). |
| `top_family_raw_percent` | Softmax gốc của họ đó, **trước** khi co theo Others. |
| `others_percent` | % Others. |
| `maha_distance` | Khoảng cách thô — để ghi log, không hiển thị cho người dùng. |
| `warn` / `warn_message` | `True` khi `others_percent ≥ 50%`, kèm câu cảnh báo tiếng Việt sẵn dùng. |

Ví dụ chạy thật:

```
HỌ QUEN   d=  614.7   others= 17.6%   AsyncRAT 82.4%   (không cảnh báo)
HỌ LẠ     d= 2942.5   others= 95.4%   Others 95.4% · Emotet 2.0%   [CẢNH BÁO]
```

### Bốn điều phải nhớ khi lên giao diện

1. **Đừng gọi là "xác suất".** Model chưa từng học lớp "others" — đây là **điểm tin cậy đã hiệu chỉnh**. Nên đặt nhãn "Độ lạ" hoặc "Không thuộc 16 họ (ước lượng)", tô màu và tách nhóm khỏi 16 ô kia.

2. **Hai phân bố chồng lấn khá nhiều** (AUROC ≈ 0,894). Mẫu họ quen có `others` trung vị 5,1% nhưng **phân vị 75 đã là 34,3%** — tức khoảng 1/4 mẫu hoàn toàn bình thường vẫn hiện Others trên 34%. Đừng để người dùng hiểu "Others 30%" là bất thường.

3. **Chỉ là cảnh báo, không tự động từ chối.** Ở ngưỡng 50%: bắt được ~92,5% họ lạ nhưng ~19,9% mẫu họ quen bị gắn cờ oan.

4. **Tổng có thể ra 99,99%** do làm tròn 2 chữ số. Nếu giao diện cần đúng 100%, dồn phần dư vào ô lớn nhất.

## 3 điều BẮT BUỘC nhớ

1. **Dùng đúng `channel_stats_family.json`** cho model này — khác stats của model phát hiện. Dùng nhầm → kết quả sai.
2. **Thứ tự lớp cố định theo `family_map.json`** — đừng tự sort lại; output chỉ số `i` ↔ `classes[i]`.
3. **Ô Others dùng CHUNG embedding** với model họ — nếu đổi checkpoint thì phải dựng lại `openset_family.npz`, không dùng lại file cũ.
4. **Tiền xử lý ảnh phải y hệt lúc train** (3 kênh byte, resize 224, normalize per-channel bằng stats train) — KHÔNG dùng `preprocess_input`/stat ImageNet. Chỉ đọc byte, KHÔNG chạy file.

## Chất lượng (test, 16 lớp)

macro-F1 **0.8954** · weighted-F1 0.9357 · accuracy 0.9357 · top-3 0.9674.
Nhầm lẫn chủ yếu giữa các sub-family RAT gần nhau (xem `metrics/confusion_family.png`, `per_class.csv`).
