"""Evaluasi akhir pada DATA UJI (PRD §11).

1. Klasifikasi IndoBERT: accuracy, precision/recall/F1 (per kelas, macro, weighted),
   confusion matrix.
2. Ekstraksi atribut: field-level accuracy per field & keseluruhan + daftar kesalahan
   untuk analisis error.

Output: reports/indobert_metrics.json, reports/indobert_confusion.png,
        reports/field_accuracy.json, reports/field_errors.csv, reports/evaluation.md
Jalankan: python -m training.evaluate [--split test]
"""
from __future__ import annotations

import argparse

from app.extract import extract_fields

from .common import FIELDS, REPORTS, load_labels, load_split, model_text, raw_text_path, write_csv
from .metrics import classification_report, field_correct, plot_confusion, write_json


def eval_fields(rows: list[dict]) -> tuple[dict, list[dict]]:
    correct = {f: 0 for f in FIELDS}
    errors = []
    for r in rows:
        pred = extract_fields(raw_text_path(r["doc_id"]).read_text(encoding="utf-8"))
        for f in FIELDS:
            gt = r.get(f"gt_{f}", "")
            if field_correct(f, gt, pred[f]):
                correct[f] += 1
            else:
                errors.append({"doc_id": r["doc_id"], "field": f, "ground_truth": gt or "(not_available)",
                               "predicted": pred[f]["value"] or "", "status": pred[f]["status"], "penyebab": ""})
    n = len(rows)
    total = sum(correct.values())
    return {
        "n_documents": n,
        "per_field": {f: {"correct": correct[f], "total": n, "accuracy": round(correct[f] / n, 4) if n else 0} for f in FIELDS},
        "overall": {"correct": total, "total": n * len(FIELDS), "accuracy": round(total / (n * len(FIELDS)), 4) if n else 0},
    }, errors


def eval_classifier(rows: list[dict], labels: list[str]) -> dict | None:
    from app.classify import classifier

    if not classifier.available:
        print("Model IndoBERT belum ada, evaluasi klasifikasi dilewati.")
        return None
    y_true = [r["label"] for r in rows]
    y_pred = [classifier.predict(model_text(r["doc_id"]))["label"] for r in rows]
    return classification_report(y_true, y_pred, labels)


def write_markdown(split: str, cls: dict | None, fields: dict | None) -> None:
    lines = [f"# Laporan Evaluasi ({split})", ""]
    if fields:
        lines += ["## Ekstraksi Atribut (field-level accuracy)", "", "| Field | Benar | Total | Akurasi |", "|---|---|---|---|"]
        for f, v in fields["per_field"].items():
            lines.append(f"| {f} | {v['correct']} | {v['total']} | {v['accuracy']:.2%} |")
        o = fields["overall"]
        lines += [f"| **Keseluruhan** | {o['correct']} | {o['total']} | **{o['accuracy']:.2%}** |", "",
                  "Daftar kesalahan: `field_errors.csv` (isi kolom `penyebab`: OCR salah baca / pola tidak dikenali / salah kandidat).", ""]
    else:
        lines += ["_Field-level accuracy dilewati: dataset belum memiliki ground truth nomor/tanggal/perihal._", ""]
    if cls:
        lines += ["## Klasifikasi IndoBERT", "",
                  f"- Accuracy: **{cls['accuracy']:.4f}**",
                  f"- Macro P/R/F1: {cls['macro']['precision']:.4f} / {cls['macro']['recall']:.4f} / **{cls['macro']['f1']:.4f}**",
                  f"- Weighted P/R/F1: {cls['weighted']['precision']:.4f} / {cls['weighted']['recall']:.4f} / {cls['weighted']['f1']:.4f}",
                  "", "![Confusion matrix](indobert_confusion.png)", "",
                  "| Kategori | Precision | Recall | F1 | Support |", "|---|---|---|---|---|"]
        for lab, m in cls["per_class"].items():
            lines.append(f"| {lab} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | {m['support']} |")
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "evaluation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["val", "test"])
    ap.add_argument("--skip-fields", action="store_true",
                    help="lewati field-level accuracy (dataset tanpa ground truth gt_*)")
    args = ap.parse_args()

    rows = load_split(args.split)
    if not rows:
        raise SystemExit("Split kosong. Jalankan training.split dulu.")

    fields = None
    if not args.skip_fields:
        fields, errors = eval_fields(rows)
        write_json(REPORTS / "field_accuracy.json", fields)
        write_csv(REPORTS / "field_errors.csv", errors, ["doc_id", "field", "ground_truth", "predicted", "status", "penyebab"])
        print(f"Field accuracy keseluruhan: {fields['overall']['accuracy']:.2%}")

    cls = eval_classifier(rows, load_labels())
    if cls:
        write_json(REPORTS / "indobert_metrics.json", cls)
        plot_confusion(cls, REPORTS / "indobert_confusion.png", f"Confusion Matrix: IndoBERT ({args.split})")
        print(f"IndoBERT accuracy={cls['accuracy']} macro-F1={cls['macro']['f1']}")

    write_markdown(args.split, cls, fields)
    print(f"Laporan: {REPORTS / 'evaluation.md'}")


if __name__ == "__main__":
    main()
