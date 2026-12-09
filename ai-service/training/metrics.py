"""Metrik klasifikasi & field-level accuracy (PRD §11)."""
from __future__ import annotations

import json
import re
from pathlib import Path


def classification_report(y_true: list[str], y_pred: list[str], labels: list[str]) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

    present = [l for l in labels if l in set(y_true) | set(y_pred)]
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=present, zero_division=0)
    macro = precision_recall_fscore_support(y_true, y_pred, labels=present, average="macro", zero_division=0)
    weighted = precision_recall_fscore_support(y_true, y_pred, labels=present, average="weighted", zero_division=0)
    return {
        "n": len(y_true),
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "macro": {"precision": round(macro[0], 4), "recall": round(macro[1], 4), "f1": round(macro[2], 4)},
        "weighted": {"precision": round(weighted[0], 4), "recall": round(weighted[1], 4), "f1": round(weighted[2], 4)},
        "per_class": {
            lab: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4), "f1": round(float(f[i]), 4), "support": int(s[i])}
            for i, lab in enumerate(present)
        },
        "labels": present,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=present).tolist(),
    }


def plot_confusion(report: dict, path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    cm = np.array(report["confusion_matrix"])
    labels = report["labels"]
    size = max(6, len(labels) * 0.55)
    fig, ax = plt.subplots(figsize=(size + 2, size))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=60, ha="right", fontsize=8)
    ax.set_yticks(range(len(labels)), labels, fontsize=8)
    ax.set_xlabel("Prediksi")
    ax.set_ylabel("Aktual")
    ax.set_title(title)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7,
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _norm(field: str, value: str | None) -> str:
    v = (value or "").strip()
    if field == "perihal":
        return re.sub(r"\s+", " ", v).lower()
    if field == "nomor_dokumen":
        return re.sub(r"\s+", "", v).upper()
    return v


def field_correct(field: str, gt: str, pred: dict) -> bool:
    """Benar jika: GT kosong & pred not_available, atau nilai sama setelah normalisasi."""
    if not gt.strip():
        return pred["status"] == "not_available"
    return pred["status"] == "ok" and _norm(field, pred["value"]) == _norm(field, gt)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
