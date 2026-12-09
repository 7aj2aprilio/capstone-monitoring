# AI Service: OCR Tesseract + IndoBERT

Layanan REST (FastAPI) yang dipanggil aplikasi Laravel **Monitoring Dokumen** saat
lampiran diunggah di halaman Input Dokumen. Layanan ini membaca lampiran (OCR),
mengekstraksi **nomor dokumen, tanggal, perihal**, dan mengklasifikasikan **jenis dokumen**
(19 kategori) dengan IndoBERT hasil fine-tuning. Spesifikasi lengkap: [`../docs/PRD.md`](../docs/PRD.md).

> AI hanya **mengusulkan** isi formulir. Pengguna tetap meninjau dan menyimpan sendiri.
> Jika layanan ini mati, form Laravel tetap bisa diisi manual.

## Arsitektur

```
Browser ──fetch──► Laravel POST /documents/ai-extract ──HTTP──► FastAPI POST /extract
                   (AiExtractionService)                         │
                                                                 ├─ 1. deteksi format (PDF/JPG/PNG)
                                                                 ├─ 2. PDF → citra per halaman (PyMuPDF 300 DPI)
                                                                 ├─ 3. pra-proses OpenCV (orientasi, deskew, denoise, CLAHE)
                                                                 ├─ 4. OCR Tesseract (lang=ind), gabung per halaman
                                                                 ├─ 5. pembersihan minimal (raw & clean terpisah)
                                                                 ├─ 6. ekstraksi atribut (regex + aturan)
                                                                 └─ 7. IndoBERT (softmax → argmax + top-k)
```

| Modul | Isi |
|---|---|
| `app/main.py` | Endpoint `/health`, `/extract`, penanganan error |
| `app/ocr.py` | Deteksi format, render PDF, OCR Tesseract |
| `app/preprocess.py` | Pra-proses citra |
| `app/cleaning.py` | Pembersihan teks minimal (tanpa stemming/stopword) |
| `app/extract.py` | Ekstraksi nomor/tanggal/perihal + status `ok`/`not_available`/`failed` |
| `app/anonymize.py` | Penyamaran data sensitif (dipakai sama di latih & inferensi) |
| `app/classify.py` | Pemuatan & prediksi IndoBERT |
| `training/` | Skrip CRISP-DM: data prep, OCR, split, baseline, fine-tuning, evaluasi |
| `models/labels.json` | 19 label, **harus sama persis** dengan tabel `document_types` di Laravel |

## Menjalankan layanan

### Opsi A: Docker (disarankan)
```bash
cd ai-service
docker build -t monitoring-ai .
docker run -p 8001:8001 -e AI_SERVICE_KEY=change-me -v "$PWD/models:/srv/models" monitoring-ai
```

### Opsi B: Lokal (Windows)
1. Install **Tesseract 5** (UB Mannheim installer), centang bahasa *Indonesian* dan *OSD*.
   Atau salin `ind.traineddata` + `osd.traineddata` ke folder `tessdata`.
2. Python **3.11** (torch belum tentu tersedia untuk versi Python terbaru):
   ```powershell
   cd ai-service
   py -3.11 -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   $env:AI_SERVICE_KEY="change-me"
   $env:TESSERACT_CMD="C:\Program Files\Tesseract-OCR\tesseract.exe"
   .venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8001
   ```
3. Cek: `curl http://127.0.0.1:8001/health`

Selama model IndoBERT belum dilatih (`models/indobert/` belum ada), `/extract` tetap
mengembalikan hasil ekstraksi atribut dengan `classification: null`.

### Hubungkan ke Laravel
Di `.env` Laravel:
```
AI_SERVICE_URL=http://127.0.0.1:8001
AI_SERVICE_KEY=change-me
AI_SERVICE_TIMEOUT=60
```
Lalu `php artisan config:clear` dan `php artisan migrate` (kolom `document_date` + koreksi label).

### Variabel lingkungan

| Variabel | Default | Keterangan |
|---|---|---|
| `AI_SERVICE_KEY` | (kosong) | Jika diisi, wajib dikirim di header `X-API-Key` |
| `MODEL_ZIP` | `../model.zip` | Zip model; dibaca langsung & diekstrak otomatis ke `models/_zip_cache/` (prioritas di atas `MODEL_DIR`) |
| `MODEL_DIR` | `models/indobert` | Folder model, dipakai bila `MODEL_ZIP` kosong/tidak ada |
| `TESSERACT_CMD` | (PATH) | Path `tesseract.exe` di Windows |
| `TESSERACT_LANG` | `ind` | Bahasa Tesseract |
| `TESSERACT_CONFIG` | `--oem 1 --psm 3` | Opsi Tesseract |
| `USE_PDF_TEXT_LAYER` | `true` | Pakai teks bawaan PDF digital bila ada (lebih cepat) |
| `MAX_PAGES` | `10` | Batas halaman yang di-OCR |
| `PROCESS_TIMEOUT` | `55` | Batas waktu proses (detik) |

## Kontrak API

`POST /extract` (multipart, field `file`), respons:
```json
{
  "document_id": "uuid",
  "model_version": "indobert-r3-20261201",
  "pages_processed": 2,
  "fields": {
    "nomor_dokumen": {"value": "123/HK.810/GSD-R3/XI/2026", "status": "ok"},
    "tanggal":       {"value": "2026-11-17", "status": "ok"},
    "perihal":       {"value": null, "status": "not_available"}
  },
  "classification": {"label": "SPH", "confidence": 0.91,
                     "top_k": [{"label": "SPH", "score": 0.91}]},
  "ocr_text_raw": "...",
  "ocr_text_clean": "..."
}
```
Error: `{"error": {"code": "...", "message": "..."}}` dengan kode `unsupported_format` (400),
`corrupt_file` (400), `unauthorized` (401), `file_too_large` (413), `no_text` (422),
`model_error` (500), `timeout` (504).

## Melatih ulang model (CRISP-DM)

### Cara utama: satu notebook di Google Colab
1. Buka [colab.research.google.com](https://colab.research.google.com) → **Upload** →
   pilih [`notebooks/train_colab_standalone.ipynb`](notebooks/train_colab_standalone.ipynb).
2. **Runtime → Change runtime type → T4 GPU**, lalu **Runtime → Run all**.
3. Saat diminta, upload `dataset.zip` (format dijelaskan di sel pertama notebook):
   - **A:** `labels.csv` + `raw/`, lengkap dengan ground truth nomor/tanggal/perihal.
   - **B:** `raw/<nama_label>/...` (folder per label), hanya untuk klasifikasi.
4. Di akhir, browser mengunduh dua file:
   - `indobert-model.zip`: **satu-satunya yang dibutuhkan aplikasi.** Ekstrak ke `ai-service/models/indobert/`.
   - `laporan-evaluasi.zip`: metrik, confusion matrix, split, manifest, alasan data dibuang, dan versi library.

Folder `ai-service` tidak perlu di-upload. Seluruh kode pipeline sudah tertanam di notebook dan
**dibuat otomatis dari file di repo ini**, sehingga pemrosesan saat training identik dengan aplikasi.
Setiap kali kode di `app/` atau `training/` diubah, bangun ulang notebook-nya:
```bash
python notebooks/build_notebook.py
```

### Cara manual (lokal / langkah per langkah)
Gunakan `requirements-train.txt`. Semua skrip dijalankan dari folder `ai-service/`.

1. **Siapkan data** (folder `data/` tidak di-commit, karena berisi dokumen perusahaan):
   - Taruh lampiran di `data/raw/` (boleh bersubfolder).
   - Buat `data/labels.csv`:
     ```csv
     file,label,gt_nomor_dokumen,gt_tanggal,gt_perihal
     sph/sph_001.pdf,SPH,123/HK.810/GSD-R3/XI/2026,2026-11-17,Penawaran Harga Pemeliharaan AC
     lain/brosur.pdf,OUT_OF_SCOPE,,,
     ```
     `label` harus salah satu dari `models/labels.json` (atau `OUT_OF_SCOPE`).
     Kosongkan `gt_*` bila informasi memang tidak ada di dokumen.
2. `python -m training.prepare_data`: ID unik, buang file rusak/di luar cakupan/duplikat persis, hasilnya `manifest.csv` + `excluded.csv`.
3. `python -m training.run_ocr --no-text-layer`: OCR dengan pipeline produksi, teks raw & clean, grup near-duplicate.
4. `python -m training.split`: split 80:10:10 per grup, terstratifikasi, seed tercatat di `data/splits/split_meta.json`.
5. `python -m training.train_baseline`: TF-IDF + LR (pembanding).
6. `python -m training.train_indobert --epochs 8 --lr 3e-5 --batch 8`: hasilnya di `models/indobert/`.
7. `python -m training.evaluate --split test`: laporan di `reports/evaluation.md` + confusion matrix + `field_errors.csv`.
8. (Bab 3) `python -m training.compare_ocr`: Tesseract vs PaddleOCR pada `data/ocr_sample.csv`.

Salin `models/indobert/` ke server layanan lalu restart. Bobot model tidak di-commit (ukurannya ±500 MB).

## Pengujian
```bash
pip install -r requirements-train.txt
python -m pytest -q
```
Test memakai mock untuk OCR/model, jadi Tesseract dan torch tidak wajib terpasang.
Test black-box end-to-end: [`../docs/blackbox-test.md`](../docs/blackbox-test.md).
