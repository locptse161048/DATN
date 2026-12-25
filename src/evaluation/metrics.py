"""
metrics.py — Giai đoạn 6 (S6.1)
--------------------------------
Module đánh giá dùng chung: tính metrics (Acc/P/R/F1/ROC-AUC/confusion) và
xuất biểu đồ (confusion matrix, ROC curve, PR curve) ra file ảnh.

Dùng cho cả val trong lúc train (train.py) lẫn test cuối cùng (evaluate.py).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")  # không cần display, chỉ lưu file
import matplotlib.pyplot as plt

from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, roc_curve, precision_recall_curve,
    average_precision_score, precision_recall_fscore_support, top_k_accuracy_score,
)

CLASS_NAMES = ("benign", "malware")


def compute_metrics(y_true, y_pred, y_prob) -> dict:
    """Acc, Precision, Recall, F1, ROC-AUC, confusion matrix.

    Nhị phân (mặc định, bài toán phát hiện): y_prob 1D = P(class=1).
    Đa lớp (phân loại họ, S5.4): y_prob 2D (N, C) = softmax mỗi lớp — tự nhận diện
    qua shape, trả thêm *_macro/*_weighted/top3_acc; đồng thời alias
    f1/precision/recall/roc_auc = bản macro để code cũ (vd chọn best.pt theo val_f1)
    dùng được nguyên vẹn cho cả 2 bài toán.
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    y_prob = np.asarray(y_prob)
    multiclass = y_prob.ndim == 2 and y_prob.shape[1] > 2

    if not multiclass:
        m = {
            "acc": float(accuracy_score(y_true, y_pred)),
            "precision": float(precision_score(y_true, y_pred, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        }
        try:
            m["roc_auc"] = float(roc_auc_score(y_true, y_prob))
        except ValueError:
            m["roc_auc"] = float("nan")
        m["confusion"] = confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist()
        return m

    n_classes = y_prob.shape[1]
    labels = list(range(n_classes))
    m = {
        "acc": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "precision_weighted": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall_weighted": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }
    try:
        m["top3_acc"] = float(top_k_accuracy_score(y_true, y_prob, k=min(3, n_classes), labels=labels))
    except ValueError:
        m["top3_acc"] = float("nan")
    try:
        m["roc_auc_ovr"] = float(roc_auc_score(y_true, y_prob, multi_class="ovr",
                                               average="macro", labels=labels))
    except ValueError:
        m["roc_auc_ovr"] = float("nan")
    m["confusion"] = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    # alias — để code nhị phân cũ (đọc "f1"/"precision"/"recall"/"roc_auc") chạy được nguyên vẹn
    m["f1"] = m["f1_macro"]
    m["precision"] = m["precision_macro"]
    m["recall"] = m["recall_macro"]
    m["roc_auc"] = m["roc_auc_ovr"]
    return m


def per_class_report(y_true, y_pred, class_names) -> list[dict]:
    """Precision/Recall/F1/support từng lớp (S5.4d — đa lớp)."""
    labels = list(range(len(class_names)))
    p, r, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0)
    return [
        {"class": class_names[i], "precision": float(p[i]), "recall": float(r[i]),
         "f1": float(f1[i]), "support": int(support[i])}
        for i in range(len(class_names))
    ]


def plot_confusion_matrix(y_true, y_pred, out_path,
                          class_names=CLASS_NAMES, normalize: bool = False) -> None:
    n = len(class_names)
    labels = list(range(n))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    row_sums = cm.sum(axis=1, keepdims=True)
    disp = (np.divide(cm, row_sums, out=np.zeros_like(cm, dtype=float), where=row_sums > 0)
            if normalize else cm)

    big = n > 4   # đa lớp (vd 16 họ) — cần hình lớn hơn, xoay nhãn, bớt annotate ô 0
    figsize = (max(9, n * 0.55), max(8, n * 0.55)) if big else (4.5, 4)
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(disp, cmap="Blues")
    ax.set_xticks(range(n))
    ax.set_xticklabels(class_names, rotation=60 if big else 0,
                       ha="right" if big else "center", fontsize=7 if big else 10)
    ax.set_yticks(range(n))
    ax.set_yticklabels(class_names, fontsize=7 if big else 10)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Confusion Matrix" + (" (normalized)" if normalize else ""))

    thresh = disp.max() / 2 if disp.max() > 0 else 0.5
    for i in range(n):
        for j in range(n):
            if big and cm[i, j] == 0:
                continue  # ma trận lớn: chỉ hiện số ở ô có giá trị, đỡ rối
            label = f"{disp[i, j]:.2f}" if normalize else str(cm[i, j])
            ax.text(j, i, label, ha="center", va="center", fontsize=6 if big else 10,
                    color="white" if disp[i, j] > thresh else "black")

    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_roc_curve(y_true, y_prob, out_path) -> None:
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    auc = roc_auc_score(y_true, y_prob)

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot(fpr, tpr, label=f"AUC = {auc:.4f}", color="C0", linewidth=2)
    ax.plot([0, 1], [0, 1], "--", color="gray", linewidth=1, label="Random")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curve")
    ax.legend(loc="lower right")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_pr_curve(y_true, y_prob, out_path) -> None:
    precision, recall, _ = precision_recall_curve(y_true, y_prob)
    ap = average_precision_score(y_true, y_prob)

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot(recall, precision, label=f"AP = {ap:.4f}", color="C1", linewidth=2)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall Curve")
    ax.legend(loc="lower left")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_training_curves(history: list[dict], out_path) -> None:
    """history: list các dict {epoch, loss, val_acc, val_f1, val_auc} theo epoch."""
    epochs = [h["epoch"] for h in history]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(epochs, [h["loss"] for h in history], color="C3")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Train loss")
    axes[0].set_title("Loss theo epoch")

    axes[1].plot(epochs, [h["val_f1"] for h in history], label="val F1", color="C0")
    axes[1].plot(epochs, [h["val_auc"] for h in history], label="val ROC-AUC", color="C2")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Score")
    axes[1].set_title("Val F1 / ROC-AUC theo epoch")
    axes[1].legend()

    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def save_evaluation_report(y_true, y_pred, y_prob, out_dir,
                           prefix: str = "test", class_names=CLASS_NAMES) -> dict:
    """Tính metrics + lưu JSON + biểu đồ.

    Nhị phân (len(class_names)==2): confusion matrix + ROC curve + PR curve (như cũ).
    Đa lớp (S5.4, vd 16 họ): confusion matrix (normalized, NxN) + bảng per-class
    precision/recall/F1/support — KHÔNG vẽ ROC/PR (công thức đó là nhị phân, không
    tổng quát hoá tự nhiên cho nhiều lớp; xem `docs/EXPERIMENT_FAMILY.md` §8).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    metrics = compute_metrics(y_true, y_pred, y_prob)
    (out_dir / f"{prefix}_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False))

    multiclass = len(class_names) > 2
    plot_confusion_matrix(y_true, y_pred, out_dir / f"{prefix}_confusion_matrix.png",
                          class_names=class_names, normalize=multiclass)

    if multiclass:
        report = per_class_report(y_true, y_pred, class_names)
        (out_dir / f"{prefix}_per_class.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False))
        with open(out_dir / f"{prefix}_per_class.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["class", "precision", "recall", "f1", "support"])
            w.writeheader()
            w.writerows(report)
    else:
        plot_roc_curve(y_true, y_prob, out_dir / f"{prefix}_roc_curve.png")
        plot_pr_curve(y_true, y_prob, out_dir / f"{prefix}_pr_curve.png")

    return metrics


__all__ = [
    "compute_metrics", "per_class_report", "plot_confusion_matrix", "plot_roc_curve",
    "plot_pr_curve", "plot_training_curves", "save_evaluation_report",
    "CLASS_NAMES",
]
