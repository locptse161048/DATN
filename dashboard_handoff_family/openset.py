# -*- coding: utf-8 -*-
"""
openset.py — thêm ô "Others" (họ lạ) vào kết quả phân loại 16 họ.

VÌ SAO CẦN: model 16 lớp dùng softmax = TẬP ĐÓNG. 16 xác suất luôn cộng lại
bằng 1, không có ô "không thuộc họ nào". Đưa vào một mẫu thuộc họ thứ 17
(chưa từng thấy lúc train) thì model vẫn ép nó vào 1 trong 16 họ, và thường
là RẤT TỰ TIN — đo trên dữ liệu đồ án: 31,7% mẫu họ lạ được softmax tin
trên 99%, 13,0% được tin trên 99,9%.

CÁCH LÀM (không train lại gì cả):
  1. Lấy embedding 1024 chiều ở lớp áp chót của chính model đã có.
  2. Tính khoảng cách Mahalanobis tới centroid lớp gần nhất (16 centroid +
     ma trận precision dùng chung, lưu sẵn trong openset_family.npz).
  3. Quy đổi khoảng cách sang % bằng hàm hiệu chỉnh logistic.
  4. Co 16 xác suất họ lại theo hệ số (1 - P_others) để 17 ô cộng = 100%.

CẦN FILE: openset_family.npz (đi kèm bộ bàn giao này, ~3,9 MB)

CẢNH BÁO: đọc kỹ phần "GIỚI HẠN" ở cuối file trước khi hiển thị lên giao diện.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F

__all__ = ["OpenSetScorer", "WARN_THRESHOLD"]

# Ngưỡng khuyến nghị để BẬT CẢNH BÁO trên giao diện (không phải để tự động từ chối).
# Tại mức này: bắt được ~92,5% mẫu họ lạ, đổi lại ~19,9% mẫu họ quen bị gắn cờ oan.
WARN_THRESHOLD = 0.50


class OpenSetScorer:
    """Chấm điểm "lạ" cho một mẫu, dựa trên embedding của model họ đã train.

    Ví dụ dùng:
        scorer = OpenSetScorer("openset_family.npz")
        result = scorer.predict(model, x)     # x: tensor 1x3x224x224 đã normalize
        # result["items"] = 17 ô đã sắp xếp giảm dần, cộng lại = 100%
    """

    def __init__(self, npz_path: str | Path = "openset_family.npz"):
        p = Path(npz_path)
        if not p.exists():
            raise FileNotFoundError(
                f"Không tìm thấy {p}. File này đi kèm bộ bàn giao "
                f"dashboard_handoff_family/."
            )
        d = np.load(p, allow_pickle=True)
        self.centroids = d["centroids"].astype(np.float64)     # (16, 1024)
        self.precision = d["precision"].astype(np.float64)     # (1024, 1024)
        self.w = float(d["calib_w"])                           # hệ số hiệu chỉnh
        self.b = float(d["calib_b"])
        self.thr_fpr95 = float(d["thr_fpr95"])                 # 1010,77 (tham khảo)
        self.classes = [str(c) for c in d["classes"]]

    # ---------------------------------------------------------------- lõi
    def embed(self, model, x: torch.Tensor) -> np.ndarray:
        """Trích embedding 1024-d ở lớp áp chót của DenseNet121.

        PHẢI khớp đúng cách trích lúc chạy thí nghiệm, nếu không khoảng cách
        sẽ vô nghĩa: features -> ReLU -> global average pool.
        """
        with torch.no_grad():
            f = model.features(x)
            f = F.relu(f, inplace=True)
            f = F.adaptive_avg_pool2d(f, 1).flatten(1)
        return f.cpu().numpy().astype(np.float64)

    def distance(self, feat: np.ndarray) -> np.ndarray:
        """Khoảng cách Mahalanobis tới centroid GẦN NHẤT. feat: (N, 1024) -> (N,)"""
        feat = np.atleast_2d(feat)
        out = np.empty((len(feat), len(self.centroids)))
        for c, mu in enumerate(self.centroids):
            z = feat - mu
            out[:, c] = np.einsum("ij,jk,ik->i", z, self.precision, z)
        return out.min(axis=1)

    def prob_others(self, dist) -> np.ndarray:
        """Quy đổi khoảng cách -> P(others) trong [0,1] bằng hiệu chỉnh logistic.

        P(others) = sigmoid(w * ln(d) + b)
        Điểm hòa vốn P = 50% rơi vào d ~ 1042, gần trùng ngưỡng FPR@95TPR
        (1010,77) của thí nghiệm gốc — hai cách tiếp cận độc lập cho cùng mốc.
        """
        d = np.maximum(np.atleast_1d(np.asarray(dist, dtype=np.float64)), 1e-9)
        return 1.0 / (1.0 + np.exp(-(self.w * np.log(d) + self.b)))

    # ------------------------------------------------------------- công khai
    def predict(self, model, x: torch.Tensor) -> dict[str, Any]:
        """Trả về kết quả 17 ô (16 họ + Others) đã chuẩn hóa cộng = 100%.

        model : DenseNet121 16 lớp đã nạp trọng số, đã .eval()
        x     : tensor 1x3x224x224 đã normalize bằng channel_stats_family.json
        """
        if x.dim() == 3:
            x = x.unsqueeze(0)
        if x.shape[0] != 1:
            raise ValueError(
                "predict() nhận đúng 1 mẫu; dùng predict_batch() cho nhiều mẫu."
            )

        feat = self.embed(model, x)
        with torch.no_grad():
            logits = model.classifier(torch.from_numpy(feat).float().to(x.device))
            probs = torch.softmax(logits, dim=1)[0].cpu().numpy()

        dist = float(self.distance(feat)[0])
        p_others = float(self.prob_others(dist)[0])

        # co 16 xác suất họ lại để tổng 17 ô = 1
        scaled = probs * (1.0 - p_others)
        items = [{"label": n, "percent": round(float(v) * 100, 2), "is_others": False}
                 for n, v in zip(self.classes, scaled)]
        items.append({"label": "Others (không thuộc 16 họ)",
                      "percent": round(p_others * 100, 2), "is_others": True})
        items.sort(key=lambda it: -it["percent"])

        return {
            "items": items,                       # 17 ô, đã sắp xếp, cộng = 100%
            "top_family": self.classes[int(np.argmax(probs))],
            "top_family_raw_percent": round(float(probs.max()) * 100, 2),
            "others_percent": round(p_others * 100, 2),
            "maha_distance": round(dist, 1),      # để log / debug
            "warn": p_others >= WARN_THRESHOLD,
            "warn_message": (
                "Mẫu này không giống bất kỳ họ nào trong 16 họ đã học — "
                "cần người phân tích xem lại."
            ) if p_others >= WARN_THRESHOLD else None,
        }

    def predict_batch(self, model, x: torch.Tensor) -> list[dict[str, Any]]:
        """Như predict() nhưng cho nhiều mẫu cùng lúc (x: N x 3 x 224 x 224)."""
        return [self.predict(model, x[i:i + 1]) for i in range(len(x))]


# ============================================================================
# GIỚI HẠN — BẮT BUỘC ĐỌC TRƯỚC KHI ĐƯA LÊN GIAO DIỆN
# ============================================================================
#
# 1. ĐÂY KHÔNG PHẢI XÁC SUẤT THẬT.
#    Model chưa bao giờ được huấn luyện trên lớp "others". Con số này là ĐIỂM
#    TIN CẬY ĐÃ HIỆU CHỈNH, không cùng bản chất với 16 xác suất softmax.
#    Trên giao diện nên đặt tên "Độ lạ" hoặc "Không thuộc 16 họ (ước lượng)",
#    và tô màu / nhóm tách khỏi 16 ô kia.
#
# 2. HAI PHÂN BỐ CHỒNG LẤN NHIỀU (AUROC ~ 0,894).
#    Đo trên tập đánh giá độc lập:
#       - Mẫu họ QUEN : %others trung vị 5,1%  — nhưng phân vị 75 đã là 34,3%
#       - Mẫu họ LẠ   : %others trung vị 81,2% — phân vị 25 là 69,5%
#    Nghĩa là khoảng 1/4 mẫu hoàn toàn bình thường vẫn hiện Others trên 34%.
#    Đừng để người dùng hiểu "Others 30%" là dấu hiệu bất thường.
#
# 3. CHỈ DÙNG LÀM CẢNH BÁO, KHÔNG TỰ ĐỘNG TỪ CHỐI.
#    Ở ngưỡng WARN_THRESHOLD = 0,50: bắt được ~92,5% họ lạ nhưng ~19,9% mẫu
#    họ quen bị gắn cờ oan (cứ 5 mẫu bình thường thì 1 mẫu báo nhầm).
#
# 4. HỆ SỐ HIỆU CHỈNH FIT TỪ 4 HỌ CỤ THỂ.
#    w, b được ước lượng từ 293 mẫu của Formbook / SnakeKeylogger / AgentTesla /
#    RemcosRAT. Một họ thứ 17 khác hẳn có thể rơi vào dải điểm khác, khiến %
#    lệch đi. Nếu sau này thu thập được họ lạ mới, nên fit lại w, b.
#
# 5. PHẢI DÙNG ĐÚNG BỘ TIỀN XỬ LÝ.
#    Ảnh phải qua đúng pipeline: bytes -> ảnh xám width 448 -> 3 kênh composite
#    -> resize 224 -> normalize bằng channel_stats_family.json. Sai một bước là
#    embedding lệch, khoảng cách vô nghĩa.
