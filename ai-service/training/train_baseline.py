"""Baseline klasifikasi: TF-IDF + Logistic Regression (pembanding IndoBERT).

Penanganan imbalance HANYA di data latih (class_weight='balanced').
Konfigurasi C dipilih dengan macro-F1 data validasi; data uji hanya evaluasi akhir.

Output: reports/baseline_metrics.json, reports/baseline_confusion.png
Jalankan: python -m training.train_baseline
"""
from __future__ import annotations

from .common import REPORTS, SEED, load_labels, load_split, model_text, set_seed
from .metrics import classification_report, plot_confusion, write_json


def main() -> None:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score
    from sklearn.pipeline import make_pipeline

    set_seed()
    labels = load_labels()
    data = {name: load_split(name) for name in ("train", "val", "test")}
    X = {k: [model_text(r["doc_id"]) for r in v] for k, v in data.items()}
    y = {k: [r["label"] for r in v] for k, v in data.items()}

    best, best_f1, tuning = None, -1.0, []
    for C in (0.1, 1.0, 10.0):
        pipe = make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=50000),
            LogisticRegression(C=C, max_iter=2000, class_weight="balanced", random_state=SEED),
        )
        pipe.fit(X["train"], y["train"])
        f1 = f1_score(y["val"], pipe.predict(X["val"]), average="macro", zero_division=0) if X["val"] else 0.0
        tuning.append({"C": C, "val_macro_f1": round(f1, 4)})
        if f1 > best_f1:
            best, best_f1 = pipe, f1

    report = classification_report(y["test"], list(best.predict(X["test"])), labels)
    report["tuning"] = tuning
    write_json(REPORTS / "baseline_metrics.json", report)
    plot_confusion(report, REPORTS / "baseline_confusion.png", "Confusion Matrix: TF-IDF + LR (test)")
    print(f"Baseline test accuracy={report['accuracy']} macro-F1={report['macro']['f1']}")


if __name__ == "__main__":
    main()
