"""Perbandingan OCR Tesseract vs PaddleOCR pada SAMPEL kecil (justifikasi Bab 3).

Metrik: CER, WER (terhadap transkripsi manual), field-level accuracy, dan waktu
per halaman. Kedua mesin memakai pra-proses yang sama. Text layer PDF dimatikan.

Input : data/ocr_sample.csv  kolom: doc_id  (subset dari manifest, ±30 dokumen beragam)
        data/ocr_gt/<doc_id>.txt  transkripsi manual (opsional, untuk CER/WER)
Output: reports/ocr_comparison.json, reports/ocr_comparison.md

Butuh: pip install paddleocr paddlepaddle jiwer
Jalankan: python -m training.compare_ocr
"""
from __future__ import annotations

import time

import cv2
import numpy as np

from app.cleaning import clean_text
from app.extract import extract_fields
from app.ocr import PAGE_JOIN, ocr_image
from app.preprocess import preprocess
from app.config import settings

from .common import DATA, FIELDS, MANIFEST, RAW_DIR, REPORTS, read_csv
from .metrics import field_correct, write_json


def pages_of(path):
    if path.suffix.lower() == ".pdf":
        import pymupdf

        zoom = settings.render_dpi / 72
        with pymupdf.open(path) as doc:
            for i, page in enumerate(doc):
                if i >= settings.max_pages:
                    break
                pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY, alpha=False)
                yield np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width).copy()
    else:
        yield cv2.imread(str(path), cv2.IMREAD_COLOR)


def tesseract_engine(img):
    return ocr_image(img)


def paddle_engine_factory():
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(use_angle_cls=True, lang="id", show_log=False)

    def run(img):
        processed = cv2.cvtColor(preprocess(img), cv2.COLOR_GRAY2BGR)
        result = ocr.ocr(processed, cls=True) or []
        lines = []
        for page in result:
            # urutkan per baris: y lalu x
            for box, (text, _conf) in sorted(page or [], key=lambda it: (round(it[0][0][1] / 15), it[0][0][0])):
                lines.append(text)
        return "\n".join(lines)

    return run


def main() -> None:
    import jiwer

    sample_ids = {r["doc_id"] for r in read_csv(DATA / "ocr_sample.csv")}
    rows = [r for r in read_csv(MANIFEST) if r["doc_id"] in sample_ids]
    if not rows:
        raise SystemExit("data/ocr_sample.csv kosong / tidak cocok dengan manifest.")

    engines = {"tesseract": tesseract_engine}
    try:
        engines["paddleocr"] = paddle_engine_factory()
    except Exception as exc:
        print(f"PaddleOCR tidak tersedia ({exc}); hanya Tesseract yang diukur.")

    results = {}
    for name, engine in engines.items():
        cer, wer, secs, pages, correct = [], [], 0.0, 0, {f: 0 for f in FIELDS}
        for r in rows:
            texts = []
            for img in pages_of(RAW_DIR / r["file"]):
                t0 = time.perf_counter()
                texts.append(engine(img))
                secs += time.perf_counter() - t0
                pages += 1
            raw = PAGE_JOIN.join(texts)
            gt_path = DATA / "ocr_gt" / f"{r['doc_id']}.txt"
            if gt_path.exists():
                ref = clean_text(gt_path.read_text(encoding="utf-8"))
                hyp = clean_text(raw)
                cer.append(jiwer.cer(ref, hyp))
                wer.append(jiwer.wer(ref, hyp))
            pred = extract_fields(raw)
            for f in FIELDS:
                correct[f] += field_correct(f, r.get(f"gt_{f}", ""), pred[f])
        n = len(rows)
        results[name] = {
            "documents": n,
            "pages": pages,
            "sec_per_page": round(secs / pages, 3) if pages else None,
            "cer": round(float(np.mean(cer)), 4) if cer else None,
            "wer": round(float(np.mean(wer)), 4) if wer else None,
            "field_accuracy": {f: round(correct[f] / n, 4) for f in FIELDS},
            "field_accuracy_overall": round(sum(correct.values()) / (n * len(FIELDS)), 4),
        }
        print(name, results[name])

    write_json(REPORTS / "ocr_comparison.json", results)
    lines = ["# Perbandingan Mesin OCR (sampel)", "",
             "| Mesin | Dok | Hal | CER ↓ | WER ↓ | Field acc ↑ | detik/hal ↓ |", "|---|---|---|---|---|---|---|"]
    for name, v in results.items():
        lines.append(f"| {name} | {v['documents']} | {v['pages']} | {v['cer']} | {v['wer']} | "
                     f"{v['field_accuracy_overall']:.2%} | {v['sec_per_page']} |")
    lines += ["", "## Keputusan", "",
              "Tesseract (`ind`) dipakai sebagai mesin produksi kecuali tabel di atas menunjukkan selisih akurasi "
              "yang signifikan. Tuliskan alasan akhir di sini (akurasi, kecepatan CPU, ukuran instalasi, kemudahan deploy).", ""]
    (REPORTS / "ocr_comparison.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
