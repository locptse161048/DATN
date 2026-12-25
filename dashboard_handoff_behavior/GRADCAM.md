# Grad-CAM — heatmap phủ lên ảnh byte (dùng chung cho CẢ 3 model)

`gradcam.py` sinh **biểu đồ nhiệt** chỉ vùng byte model dựa vào để quyết định, phủ lên ảnh.
Dashboard hiển thị **3 tấm Grad-CAM** — một cho mỗi model (detect / family / behavior) trên **cùng một mẫu**.

## Cách dùng (CLI)

```bash
python gradcam.py \
  --ckpt <best.pt của model> \
  --model-name densenet121 \
  --num-classes <2 detect | 16 family | 6 behavior> \
  --channel-stats <channel_stats tương ứng model> \
  --image <ảnh byte 3 kênh .png của mẫu> \
  --target auto \
  --out cam.png
```

Ba lệnh cho 3 model (cùng một mẫu → 3 heatmap):

| Model | --num-classes | --channel-stats | --ckpt |
|-------|:-------------:|-----------------|--------|
| detect | 2 | `channel_stats.json` (gói detect) | `densenet121_clean_best.pt` |
| family | 16 | `channel_stats_family.json` (gói family) | `family_densenet121_best.pt` |
| behavior | 6 | `channel_stats_behavior.json` (gói này) | `behavior_densenet121_best.pt` |

- **`--target auto`**: giải thích nhãn model dự đoán mạnh nhất (argmax logit). Muốn soi một nhãn cụ thể (vd hành vi "stealer" = chỉ số 1 của behavior) thì `--target 1`.
- Thứ tự nhãn behavior: `roles.json` → `[backdoor, stealer, loader, ransomware, banking, worm]`.
- Ảnh đầu vào là **ảnh byte 3 kênh** (chính ảnh đưa vào model), KHÔNG phải file PE thô.

### Kiểu hiển thị heatmap
- **`--mode red`** (MẶC ĐỊNH): nền **ảnh xám**, chỉ **tô đỏ vùng model chú ý cao**, phần còn lại giữ nguyên xám. Dễ đọc, đúng kiểu "chấm nóng".
- **`--mode jet`**: phủ màu cầu vồng toàn ảnh (xanh→đỏ).
- **`--threshold 0.4`**: ngưỡng bắt đầu tô đỏ (mode red). Tăng (0.5–0.6) → ít đỏ hơn; giảm (0.3) → nhiều đỏ hơn.
- **`--alpha 0.6`**: độ đậm màu đỏ (0.4 nhạt … 0.8 đậm).

## Gọi trong dashboard (import)

```python
from gradcam import load_model, preprocess, GradCAM, target_layer, make_overlay
model = load_model("behavior_densenet121_best.pt", "densenet121", 6)
x, base = preprocess("sha.png", "channel_stats_behavior.json")
gc = GradCAM(model, target_layer(model, "densenet121"))
cam, tgt = gc(x, "auto")
overlay = make_overlay(cam, base)     # PIL.Image để hiển thị
```

Lưu ý: mỗi model dùng **đúng `channel_stats` của nó** (3 file khác nhau). Grad-CAM tĩnh, chỉ đọc byte, không chạy file.
