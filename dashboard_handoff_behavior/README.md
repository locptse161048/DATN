# Bàn giao model PHÂN LOẠI HÀNH VI (multi-label) — cho dashboard

Model thứ 3 của dashboard. Luồng: **phát hiện** → nếu malware → **họ (16 lớp)** + **hành vi (6 nhãn, multi-label)**.
Khác 2 model kia: đây là **multi-label** — một mẫu có thể mang **nhiều hành vi cùng lúc** (sigmoid, KHÔNG softmax).

## Nội dung

| File | Vai trò |
|------|---------|
| `behavior_densenet121_best.pt` | DenseNet121, **6 đầu ra sigmoid** (seed 42). |
| `channel_stats_behavior.json` | mean/std normalize — **KHÁC** stats detect & family, phải dùng đúng bản này. |
| `roles.json` | 6 hành vi theo **đúng thứ tự output** (index 0..5). |
| `model_config_behavior.json` | cấu hình + metrics test. |
| `metrics/` | `behavior_metrics.json`, `per_role.csv` (P/R/F1/AUC/AP mỗi hành vi), `behavior_per_role.png`. |
| `src_models/factory.py` · `src_preprocessing/` | dựng model + sinh ảnh 3 kênh (GIỐNG HỆT 2 model kia). |

## 6 hành vi (thứ tự output cố định)
`["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]`

## Cách nạp & chạy (PyTorch)

```python
import json, torch
from src_models.factory import build_model
# roles đúng thứ tự
roles = json.load(open("roles.json"))["roles"]   # 6 hành vi

model = build_model("densenet121", num_classes=6, in_chans=3, pretrained=False)
ck = torch.load("behavior_densenet121_best.pt", map_location="cpu")
model.load_state_dict(ck["model_state"] if "model_state" in ck else ck)
model.eval()

# Tiền xử lý ĐÚNG như train: ảnh 3 kênh (gray+entropy+ascii), resize 224,
# normalize bằng channel_stats_behavior.json (KHÔNG dùng stat ImageNet). Dựng x: 1x3x224x224.

with torch.no_grad():
    probs = torch.sigmoid(model(x))[0]     # 6 XÁC SUẤT ĐỘC LẬP, mỗi cái ∈ [0,1]

# Hiển thị % từng hành vi + đánh dấu hành vi có prob >= ngưỡng
for i, r in enumerate(roles):
    print(f"{r}: {probs[i]*100:.1f}%  {'●' if probs[i]>=0.5 else ''}")
```

## KHÁC BIỆT CỐT LÕI so với 2 model kia

- **Multi-label:** dùng **`torch.sigmoid`**, KHÔNG `softmax`. 6 xác suất **độc lập**, KHÔNG cộng lại = 1.
- Dashboard **liệt kê % CẢ 6 hành vi**; hành vi nào ≥ ngưỡng (mặc định **0.5**) thì tô đậm/đánh dấu.
- Có thể chỉnh **ngưỡng riêng từng hành vi** (xem `per_role.csv` để cân P/R) nếu muốn.

## 3 điều BẮT BUỘC nhớ
1. **`torch.sigmoid`** (không softmax) — sai cái này thì % vô nghĩa.
2. Dùng **đúng `channel_stats_behavior.json`** — khác stats của model detect/family.
3. Tiền xử lý ảnh **y hệt lúc train** (3 kênh byte, resize 224, normalize per-channel bằng stats train). Chỉ đọc byte, KHÔNG chạy file.

## Chất lượng (test, 6 nhãn, multi-label)

macro-F1 **0.838** · micro-F1 0.822 · **mAP 0.904** · macro-AUC **0.951** · subset-acc 0.679.
Per-role F1: worm 0.967 · ransomware 0.889 · backdoor 0.817 · loader 0.804 · banking 0.799 · stealer 0.754.

> **Lưu ý trung thực (nêu nếu cần):** nhãn hành vi là **silver** (từ ClarAVy/Triage/Capa, đồng thuận ~65% high-confidence) — model học nhãn silver, không phải chân lý tuyệt đối. Xem `docs/EXPERIMENT_BEHAVIOR.md`.
