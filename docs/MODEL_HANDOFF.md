# Bàn giao Model — hướng dẫn tích hợp cho dashboard

> Tài liệu cho **thành viên tích hợp best model** vào dashboard. Mục tiêu: nạp model + tiền xử lý đúng để inference và (tùy chọn) Grad-CAM. **Điểm cốt lõi:** model chỉ chạy đúng nếu đi kèm ĐÚNG bộ tiền xử lý — thiếu một mảnh là input sai, kết quả rác.

---

## 1. Bộ file cần nhận (checklist)

| File | Vai trò | Bắt buộc |
| :---- | :---- | :----: |
| `best.pt` | Trọng số + config của model (checkpoint PyTorch) | ✅ |
| `src/models/factory.py` | Hàm `build_model()` dựng lại kiến trúc | ✅ |
| `src/preprocessing/bytes_to_image.py` | Đọc bytes PE → ảnh xám (width 448) | ✅ |
| `src/preprocessing/channels.py` | Ảnh xám → 3 kênh composite (gray+entropy+ascii) | ✅ |
| `channel_stats.json` | mean/std per-channel để chuẩn hoá (KHÔNG dùng stat ImageNet) | ✅ |
| `results/calibration/temperature.json` | 6 hệ số hiệu chỉnh độ tin cậy cho model **hành vi** (xem §7) | ✅ (nếu dùng model hành vi) |
| Tài liệu này | Đặc tả I/O + code mẫu | ✅ |

Model đề xuất phục vụ: **DenseNet121** (chính xác nhất + nhẹ nhất, `best.pt` ~28 MB).

Cần cài: `torch`, `torchvision`, `timm` (nếu dùng ConvNeXt), `numpy`, `Pillow`. Cho Grad-CAM: `grad-cam` (pip `grad-cam`).

---

## 2. Đặc tả Input / Output

**Input model:** tensor `1 × 3 × 224 × 224`, float32, đã chuẩn hoá per-channel.
Thứ tự kênh **cố định**: `[0]=grayscale, [1]=entropy-byte, [2]=ascii-ratio`.

**Output model:** logits `1 × 2`. Quy ước lớp: **`0 = benign`, `1 = malware`**.
Xác suất malware = `softmax(logits)[0, 1]`. Ngưỡng mặc định 0.5 (xem §5 về việc chỉnh ngưỡng).

**Pipeline biến file → input (phải theo ĐÚNG thứ tự):**

1. Đọc bytes PE thô (KHÔNG thực thi), cuộn thành ảnh xám **width = 448** (`convert_file`).
2. Sinh 3 kênh composite từ ảnh xám (`make_composite`, `use_entropy=True, use_ascii=True`).
3. Resize về **224 × 224** (BILINEAR).
4. Chia 255 → [0,1], rồi chuẩn hoá `(x - mean) / std` với mean/std từ `channel_stats.json`.

> Các hằng số: `width=448`, `min_bytes=4096`, `max_bytes=31457280`, `img_size=224`. Đừng đổi — model đã học trên đúng quy ước này.

---

## 3. Code nạp model + inference (tối thiểu, tự chứa)

```python
import json
import numpy as np
import torch
from PIL import Image

# import từ code đồ án (thêm src/ vào sys.path nếu cần)
from models.factory import build_model
from preprocessing.bytes_to_image import convert_file
from preprocessing.channels import make_composite

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
IMG_SIZE = 224
WIDTH = 448
CLASS_NAMES = ("benign", "malware")


def load_model(ckpt_path):
    ckpt = torch.load(ckpt_path, map_location=DEVICE, weights_only=False)
    cfg = ckpt["config"]                                  # config đầy đủ đã lưu kèm
    model = build_model(cfg["model"]["name"], num_classes=2,
                        pretrained=False, in_chans=cfg["model"].get("in_chans", 3))
    model.load_state_dict(ckpt["model_state"])
    model.eval().to(DEVICE)
    return model


def load_norm(stats_path):
    s = json.load(open(stats_path, encoding="utf-8"))
    mean = torch.tensor(s["mean"]).view(3, 1, 1)
    std = torch.tensor(s["std"]).view(3, 1, 1)
    return mean, std


def file_to_tensor(pe_path, mean, std):
    """File PE thô -> tensor 1x3x224x224 (chuan hoa). CHI DOC BYTES, khong thuc thi."""
    gray = convert_file(pe_path, width=WIDTH, min_bytes=4096, max_bytes=31457280)
    comp = make_composite(np.asarray(gray), use_entropy=True, use_ascii=True)   # HxWx3 uint8
    img = Image.fromarray(comp, "RGB").resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR)
    x = torch.from_numpy(np.asarray(img)).float().permute(2, 0, 1) / 255.0       # 3xHxW in [0,1]
    x = (x - mean) / std
    return x.unsqueeze(0).to(DEVICE)


@torch.no_grad()
def predict(model, x):
    prob_mal = torch.softmax(model(x), dim=1)[0, 1].item()
    return {"label": CLASS_NAMES[int(prob_mal >= 0.5)],
            "prob_malware": round(prob_mal, 4)}


# ---- dùng ----
model = load_model("best.pt")
mean, std = load_norm("channel_stats.json")
x = file_to_tensor("duong/dan/file_upload.exe", mean, std)
print(predict(model, x))     # {'label': 'malware', 'prob_malware': 0.98}
```

> Tham chiếu chuẩn: `scripts/evaluate.py` (hàm `load_run`, `build_test_loader`, `predict`) là bản chạy thật đầy đủ — đọc để đối chiếu.

---

## 4. Ảnh 1 (grayscale) và Ảnh 2 (Grad-CAM) cho dashboard

**Ảnh 1 — grayscale gốc:** chính là kênh 0 của composite. Lấy trực tiếp:

```python
gray = convert_file(pe_path, width=WIDTH, min_bytes=4096, max_bytes=31457280)  # PIL 'L'
gray.save("anh_gray.png")
```

Lưu ý chú thích đúng: đây là *file trông như thế nào dưới dạng ảnh byte*, KHÔNG phải cái model dùng để quyết định (model nhìn 3 kênh).

**Ảnh 2 — Grad-CAM (khoanh đỏ vùng quyết định):** dùng thư viện `grad-cam`.

```python
from pytorch_grad_cam import GradCAM              # pip install grad-cam
from pytorch_grad_cam.utils.image import show_cam_on_image

target_layers = [TARGET_LAYER[cfg["model"]["name"]]]   # bảng dưới
cam = GradCAM(model=model, target_layers=target_layers)
grayscale_cam = cam(input_tensor=x)[0]                 # bản đồ nhiệt 0..1, cùng HxW
# phủ lên ảnh (dùng ảnh composite hiển thị 0..1)
rgb = np.asarray(Image.fromarray(comp, "RGB").resize((IMG_SIZE, IMG_SIZE))) / 255.0
overlay = show_cam_on_image(rgb, grayscale_cam, use_rgb=True)   # vùng đỏ = ảnh hưởng mạnh
```

**Target layer theo model:**

| Model | `target_layer` |
| :---- | :---- |
| densenet121 | `model.features.norm5` (hoặc `model.features[-1]`) |
| resnet50 | `model.layer4[-1]` |
| vgg16 | `model.features[-1]` |
| convnext_tiny | `model.features[-1][-1]` |

**Hai lưu ý trung thực khi trình bày ảnh 2:**

- Grad-CAM giải thích quyết định **benign vs malware** (model hiện tại), **KHÔNG** giải thích "vì sao family X" — muốn theo family cần model **phân loại họ** (chưa train). Trước mắt ghi "vùng khiến model coi là mã độc".
- Grad-CAM là **minh hoạ tương quan**, không phải bằng chứng. Nên gọi "vùng model chú ý", đừng khẳng định "đây là đoạn mã độc".
- **Điểm cộng:** map vùng đỏ (hàng y) về offset byte ≈ `y × 448` → suy ra section PE (header/.text/.rsrc/vùng packed). Giải thích theo offset thuyết phục hơn nhiều so với chỉ hiện đốm đỏ.

---

## 5. Lưu ý vận hành & an toàn

- **KHÔNG BAO GIỜ thực thi file upload.** Chỉ đọc bytes. Xử lý trong bộ nhớ/temp, xoá ngay sau khi dự đoán; giới hạn kích thước upload (model chỉ đọc tối đa 30 MB đầu).
- **Ngưỡng quyết định:** 0.5 là mặc định. Bối cảnh an ninh có thể hạ ngưỡng để tăng recall (bắt được nhiều malware hơn, đổi lấy vài báo động giả) — bàn với nhóm khi chọn điểm vận hành.
- **Chạy CPU được:** DenseNet121 ~28M tham số, inference 1 file dưới 1 giây trên CPU. Không bắt buộc GPU cho dashboard.
- **File nhỏ (<4 KB):** `convert_file` sẽ báo `FileTooSmall` — bắt exception, trả thông báo "file quá nhỏ để phân tích".

---

## 6. Quan trọng — dùng đúng bản model

`best.pt` giao cho thành viên phải là bản **huấn luyện trên nhãn đã làm sạch** (sau khi kiểm chứng VirusTotal/ClamAV). Bản cũ (nhãn bẩn) chỉ để thử pipeline, KHÔNG đưa vào dashboard cuối. Khi có `best.pt` mới, thay file là xong — code nạp không đổi.

---

## 7. Hiệu chỉnh độ tin cậy cho model HÀNH VI (bắt buộc nếu hiển thị %)

Model hành vi **quá tự tin**: độ tin cậy trung bình 0,9678 nhưng độ chính xác thực chỉ 0,9170
(ECE = 0,0508). Nếu dashboard hiển thị thẳng `sigmoid(logit)`, con số phần trăm sẽ **sai lệch ~5 điểm**.

Đã fit sẵn **6 hệ số nhiệt độ** (một cho mỗi nhãn) trong `results/calibration/temperature.json`:

| Nhãn | T | | Nhãn | T |
|---|---:|---|---|---:|
| backdoor | 2,166 | | ransomware | 1,816 |
| stealer | 2,436 | | banking | 1,646 |
| loader | 2,052 | | worm | 1,173 |

**Cách áp dụng — chia logit cho T TRƯỚC khi qua sigmoid:**

```python
import json, numpy as np
T = json.load(open("results/calibration/temperature.json"))["temperature"]
roles = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]
t = np.array([T[r] for r in roles])

logits = model(x)[0].detach().cpu().numpy()   # KHÔNG sigmoid ở bước này
probs  = 1 / (1 + np.exp(-logits / t))        # % ĐÃ hiệu chỉnh → dùng để hiển thị
flags  = probs >= 0.5                          # kết quả gắn cờ: GIỮ NGUYÊN như trước
```

**Vì sao an toàn tuyệt đối:** chia cho `T > 0` không đổi dấu của logit, nên
`sigmoid(z/T) ≥ 0,5 ⟺ z ≥ 0` — **mọi quyết định ở ngưỡng 0,5 giữ nguyên y hệt**, macro-F1 không đổi
(0,8383 trước và sau). Chỉ có con số % hiển thị trở nên trung thực: ECE giảm **76,4%** (0,0508 → 0,0120).

**Ba điều bắt buộc nhớ:** (1) thứ tự 6 nhãn cố định như trên — trùng `roles.json`; (2) chia T **trước**
sigmoid; (3) T fit cho checkpoint seed 42 (`behavior_densenet121_best.pt`), đổi checkpoint thì phải fit lại.

> Model **phát hiện** và **phân loại họ** chưa hiệu chỉnh. Nếu cần, dùng cùng phương pháp nhưng với
> softmax đơn nhãn thì chỉ cần **một T chung**, không phải per-label. Chi tiết: `docs/EXPERIMENT_CALIBRATION.md`.
