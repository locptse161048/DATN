# Thí nghiệm HIỆU CHỈNH ĐỘ TIN CẬY (Calibration) — model PHÂN LOẠI HÀNH VI

> Trạng thái: **ĐÃ CHẠY (2026-08-09)**.
> Script: `scripts/dump_behavior_logits.py`, `scripts/fit_temperature.py`
> Kết quả: `results/calibration/` (`temperature.json`, `behavior_logits_{val,test}.{npz,csv}`)

## 1. Vấn đề

Model hành vi xuất ra 6 xác suất sigmoid, và **dashboard hiển thị các con số phần trăm này cho người
dùng**. Nhưng mạng nơ-ron sâu nổi tiếng là **quá tự tin** (*overconfident*): con số 97% hiển thị ra
không có nghĩa là "đúng 97% số lần".

Đo trên tập test của đồ án, khoảng cách này là thật:

| | Giá trị |
|---|---:|
| Độ tin cậy trung bình model tự nhận | **0,9678** |
| Độ chính xác thực tế | **0,9170** |
| **ECE** (Expected Calibration Error) | **0,0508** |

Tức dashboard đang nói "96,8% chắc chắn" trong khi thực tế chỉ đúng **91,7%** — chênh hơn 5 điểm phần trăm.
Với một công cụ an ninh, con số tin cậy sai lệch có thể dẫn tới quyết định sai của người phân tích.

## 2. Phương pháp — Temperature scaling theo từng nhãn

**Temperature scaling** là kỹ thuật hiệu chỉnh hậu kỳ (*post-hoc*) đơn giản nhất: chia logit cho một
hằng số **T** trước khi qua sigmoid.

```
p_hiệu_chỉnh = sigmoid(logit / T)
```

- `T > 1` → kéo xác suất về giữa (chữa **quá tự tin**)
- `T < 1` → đẩy xác suất ra biên (chữa **thiếu tự tin**)

**Điểm mấu chốt cho bài multi-label:** vì 6 nhãn dùng sigmoid **độc lập**, phải fit **6 giá trị T riêng**
(một cho mỗi nhãn), **KHÔNG** dùng một T chung như công thức softmax đơn nhãn.

**Quy trình:** fit T trên tập **validation** (tối thiểu hóa BCE bằng golden-section search),
rồi **báo cáo trên tập test** — tuyệt đối không fit trên test.

## 3. Kết quả

### 3.1. Nhiệt độ T (fit trên val, n = 1.378)

| Nhãn | T | Diễn giải |
|---|---:|---|
| stealer | **2,436** | lệch nhiều nhất |
| backdoor | 2,166 | |
| loader | 2,052 | |
| ransomware | 1,816 | |
| banking | 1,646 | |
| worm | **1,173** | gần chuẩn nhất |

**Cả 6 nhãn đều T > 1** → model quá tự tin ở **mọi** hành vi. `stealer` lệch nhất, khớp với việc nó cũng
là nhãn có F1 thấp nhất (0,754) — model vừa kém chính xác vừa tự tin thái quá ở nhãn này.

### 3.2. Đánh giá trên tập test (n = 1.444, không dùng để fit)

| Chỉ số | Trước | Sau | Thay đổi |
|---|---:|---:|---:|
| **ECE** (càng thấp càng tốt) | 0,0508 | **0,0120** | **−76,4%** |
| Brier score | 0,0665 | 0,0606 | −8,9% |
| **macro-F1 @0,5** | 0,8383 | 0,8383 | **±0,0000** |
| Độ tin cậy trung bình | 0,9678 | 0,9205 | — |
| Độ chính xác trung bình | 0,9170 | 0,9170 | — |

### 3.3. Tính chất quan trọng — không đổi một dự đoán nào

**macro-F1 giữ nguyên tuyệt đối.** Đây không phải trùng hợp mà là **tính chất toán học**: với `T > 0`,

```
sigmoid(z/T) ≥ 0,5  ⟺  z/T ≥ 0  ⟺  z ≥ 0
```

Nên **mọi quyết định ở ngưỡng 0,5 giữ nguyên y hệt**. Temperature scaling chỉ làm **con số phần trăm
hiển thị trung thực hơn**, không đổi hành vi nào được gắn cờ.

> **Hệ quả thực tiễn:** áp dụng vào dashboard là **hoàn toàn an toàn** — không có rủi ro làm hỏng kết quả
> phân loại đã được đánh giá, mà chỉ cải thiện chất lượng thông tin hiển thị. Sau hiệu chỉnh, độ tin cậy
> trung bình (0,9205) khớp sát độ chính xác thực (0,9170).

## 4. Cách chạy lại

```bash
# Bước 1 — xuất logits (TRƯỚC sigmoid) của tập val + test
python scripts/dump_behavior_logits.py \
    --ckpt experiments/behavior_densenet121_224_s42_1785994456/best.pt \
    --model-name densenet121

# Bước 2 — fit T trên val, đánh giá trên test  (chỉ cần numpy, không cần GPU)
python scripts/fit_temperature.py
```

`dump_behavior_logits.py` tái dùng thẳng `BehaviorDataset` của `train_behavior.py` nên tiền xử lý
**giống hệt lúc train** — logits khớp chính xác với model đang phục vụ.

## 5. Cách dùng trong dashboard

```python
import json, numpy as np
T = json.load(open("results/calibration/temperature.json"))["temperature"]
roles = ["backdoor", "stealer", "loader", "ransomware", "banking", "worm"]
t = np.array([T[r] for r in roles])

logits = model(x)[0].detach().cpu().numpy()   # KHÔNG sigmoid ở bước này
probs  = 1 / (1 + np.exp(-logits / t))        # xác suất ĐÃ hiệu chỉnh → hiển thị
flags  = probs >= 0.5                          # giống hệt kết quả trước khi hiệu chỉnh
```

**Ba điều bắt buộc nhớ:**

1. Thứ tự 6 nhãn **cố định**: `["backdoor","stealer","loader","ransomware","banking","worm"]` — trùng
   `roles.json` trong gói bàn giao. Đảo thứ tự là sai toàn bộ.
2. Chia cho T **trước** khi qua sigmoid, không phải sau.
3. Dùng đúng checkpoint đã fit: `behavior_densenet121_224_s42` (seed 42) — khớp
   `dashboard_handoff_behavior/behavior_densenet121_best.pt`.

## 6. Giới hạn

- Chỉ mới hiệu chỉnh cho **model hành vi**. Model **phát hiện** và **phân loại họ** chưa làm — có thể
  áp dụng cùng phương pháp (với softmax đơn nhãn thì dùng **một T chung**, không phải per-label).
- Temperature scaling là hiệu chỉnh **một tham số**, giữ nguyên thứ tự xếp hạng. Nếu cần hiệu chỉnh
  mạnh hơn có thể dùng Platt scaling hoặc isotonic regression, đổi lại rủi ro overfit tập val cao hơn.
- T được fit trên phân bố dữ liệu hiện tại; nếu phân bố mã độc thay đổi theo thời gian (*concept drift*),
  cần fit lại trên tập validation mới.

## 7. Cơ sở tài liệu

- **Guo et al. 2017 — "On Calibration of Modern Neural Networks" (ICML):** công trình nền tảng chỉ ra
  mạng nơ-ron hiện đại **quá tự tin có hệ thống**, và **temperature scaling** — dù chỉ một tham số — là
  phương pháp hiệu chỉnh hậu kỳ hiệu quả nhất trong các phương pháp so sánh.
- **Naeini et al. 2015:** giới thiệu **ECE** (Expected Calibration Error) — chỉ số chuẩn đo sai lệch giữa
  độ tin cậy và độ chính xác, dùng làm chỉ số chính của thí nghiệm này.
- **Brier 1950:** Brier score — chỉ số bổ trợ đo đồng thời độ chính xác và chất lượng hiệu chỉnh.
