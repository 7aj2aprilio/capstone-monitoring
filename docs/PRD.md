# PRD: Otomatisasi Input Dokumen Berbasis OCR & IndoBERT

| | |
|---|---|
| **Produk** | Website Monitoring Dokumen, Telkom Property (PT Graha Sarana Duta) Regional III |
| **Fitur** | Ekstraksi atribut dengan OCR (Tesseract) dan klasifikasi jenis dokumen (IndoBERT) |
| **Konteks akademik** | Capstone Design & Project, S1 Sistem Informasi, Universitas Telkom Surabaya, 2026 (lihat `KONTEKS_CAPSTONE.md`) |
| **Status** | Draf v1, 17 Nov 2026 |
| **Metodologi** | CRISP-DM |

---

## 1. Ringkasan & Latar Belakang

Aplikasi Monitoring Dokumen (Laravel 12) sudah menangani pencatatan, disposisi, konfirmasi penerimaan, Approved/Return/Rejected/Done, perhitungan aging, dan riwayat dokumen. Masalahnya ada pada **input**. Staf harus membaca lampiran, mengetik ulang nomor, tanggal, dan perihal, lalu memilih sendiri jenis dokumen dari 19 kategori. Karena volume dokumen per bulan tinggi, cara ini lambat, rawan salah ketik, dan kategorinya sering tidak konsisten.

**Solusi:** begitu lampiran diunggah di halaman Input Dokumen, layanan AI terpisah (FastAPI) menjalankan OCR, mengekstraksi atribut, lalu mengklasifikasikan jenis dokumen dengan IndoBERT hasil fine-tuning. Hasilnya **mengusulkan** isi form. Pengguna tetap meninjau, boleh mengedit, lalu menyimpan sendiri.

### Tujuan & metrik keberhasilan

| ID | Tujuan | Metrik | Target* |
|---|---|---|---|
| G1 | Otomatisasi pengisian atribut dari lampiran | Field-level accuracy (nomor, tanggal, perihal) pada data uji | ≥ 80% keseluruhan |
| G2 | Otomatisasi klasifikasi jenis dokumen | Macro F1-score pada data uji | ≥ 0,80 |
| G3 | Integrasi tidak mengganggu sistem | Semua test case black-box lulus, alur lama tetap berjalan saat layanan AI mati | 100% |
| G4 | Respons cukup cepat untuk dipakai | Waktu proses per dokumen (≤ 5 halaman, CPU) | ≤ 30 detik (p90) |

\* Target masih **asumsi** dan perlu dikonfirmasi tim atau dosen pembimbing.

---

## 2. Ruang Lingkup

**Masuk cakupan**
- Halaman **Input Dokumen** (`documents.create`) saja.
- Lampiran PDF (teks maupun hasil scan), JPG, dan PNG yang berbahasa Indonesia.
- Ekstraksi: nomor dokumen, tanggal dokumen, perihal.
- Klasifikasi: 19 jenis dokumen, satu label per dokumen.
- Layanan AI terpisah (Python/FastAPI), skrip/notebook pelatihan, laporan evaluasi, dan test case black-box.

**Di luar cakupan**
- LLM generatif atau API AI pihak ketiga (OpenAI, Google Vision, dll.).
- Perubahan logika workflow, status, aging, hak akses, halaman monitoring, atau halaman detail.
- Auto-fill di halaman Edit Dokumen.
- Ekstraksi unit pengirim, PIC, dan catatan. Unit pengirim sudah otomatis diambil dari unit user login (`DocumentController::store`), sedangkan PIC dan catatan tetap diisi manual.
- Dokumen berbahasa selain Indonesia, dan multi-label.

---

## 3. Pengguna & User Story

**Persona:** staf administrasi pada unit kerja (misalnya BSRM) yang menerima dan meregistrasi dokumen.

| ID | User story | Kriteria penerimaan |
|---|---|---|
| US-1 | Sebagai staf, saya ingin nomor, tanggal, dan perihal terisi otomatis setelah upload, supaya tidak perlu mengetik ulang. | Setelah upload, field terisi dalam ≤ 30 detik dan ditandai "Diisi AI". |
| US-2 | Sebagai staf, saya ingin jenis dokumen disarankan sistem beserta tingkat keyakinannya. | Dropdown jenis terpilih otomatis, confidence (%) dan 3 alternatif teratas ditampilkan. |
| US-3 | Sebagai staf, saya ingin tetap bisa mengoreksi hasil AI. | Semua field bisa diedit. Tidak ada penyimpanan sebelum saya menekan Simpan. |
| US-4 | Sebagai staf, saya ingin tetap bisa input manual jika AI gagal. | Saat layanan AI error atau timeout, muncul pesan yang jelas dan form tetap bisa dipakai seperti biasa. |
| US-5 | Sebagai staf, saya ingin tahu field mana yang memang tidak ada di dokumen. | Field `not_available` atau `failed` dibiarkan kosong dengan keterangan masing-masing. |

---

## 4. Kebutuhan Fungsional

| ID | Kebutuhan |
|---|---|
| FR-1 | Saat pengguna memilih file pada input lampiran, browser mengirim **file pertama** (atau file yang dipilih pengguna sebagai "dokumen utama") ke endpoint Laravel `POST /documents/ai-extract`. |
| FR-2 | Selama proses berjalan, form menampilkan indikator (spinner + teks "Membaca dokumen…"). Tombol Simpan tetap aktif, jadi pengguna tidak dipaksa menunggu. |
| FR-3 | Laravel meneruskan file ke layanan AI `POST {AI_SERVICE_URL}/extract`, lalu memetakan `classification.label` ke `document_type_id` berdasarkan **nama** di tabel `document_types`. |
| FR-4 | Field yang berstatus `ok` diisi otomatis: `document_number`, `document_date` (field baru), `subject`, `document_type_id`. Field yang sudah diketik pengguna **tidak ditimpa** kecuali pengguna menekan "Terapkan saran AI". |
| FR-5 | Setiap field yang diisi AI diberi penanda visual "Diisi AI". Penanda hilang begitu pengguna mengedit field tersebut. |
| FR-6 | Klasifikasi menampilkan label terpilih, confidence (%), dan top-3. Jika confidence < 0,50, tampil peringatan "Keyakinan rendah, mohon periksa jenis dokumen". |
| FR-7 | Field berstatus `not_available` dibiarkan kosong dengan keterangan "Tidak ditemukan di dokumen". Field berstatus `failed` dibiarkan kosong dengan keterangan "Gagal dibaca, isi manual". |
| FR-8 | Jika layanan AI tidak tersedia, timeout, atau mengembalikan error, tampilkan pesan non-blocking dan form tetap bisa diisi manual. |
| FR-9 | Penyimpanan memakai alur `DocumentController::store` yang sudah ada. Workflow awal tetap `ON_PROCESS` (direction `CREATED`). Tidak ada penyimpanan otomatis. |
| FR-10 | `received_at` (tanggal masuk) tetap terisi otomatis seperti sekarang dan **tidak** diisi dari OCR. Tanggal hasil OCR masuk ke kolom baru `document_date`. |

---

## 5. Kebutuhan Non-Fungsional

| ID | Kebutuhan |
|---|---|
| NFR-1 | Timeout panggilan Laravel → AI: 60 detik (bisa diatur lewat `.env` `AI_SERVICE_TIMEOUT`). |
| NFR-2 | Ukuran file maksimal 10 MB (sama dengan validasi `attachments.*` saat ini). Maksimal halaman yang diproses: 10 (bisa diatur), sisanya diabaikan untuk OCR. |
| NFR-3 | Privasi: layanan AI memproses file di memori atau folder sementara, lalu langsung menghapusnya. Tidak ada penyimpanan permanen dan tidak ada log isi dokumen. |
| NFR-4 | Keamanan: endpoint Laravel memerlukan login (middleware `auth`) dan CSRF. Layanan AI hanya berjalan di jaringan internal/localhost dan memeriksa header `X-API-Key` yang nilainya sama dengan `.env` `AI_SERVICE_KEY`. |
| NFR-5 | Layanan AI berjalan di CPU. GPU hanya dibutuhkan untuk fine-tuning (boleh di Google Colab). |
| NFR-6 | Kegagalan layanan AI tidak boleh menyebabkan error 500 di halaman Input Dokumen. |
| NFR-7 | Reproducible: versi dependensi dipin, random seed dicatat, dan model diberi versi (`model_version` di respons). |

---

## 6. Arsitektur

```
Browser (create.blade.php)
   │  pilih file → fetch() multipart + CSRF
   ▼
Laravel  POST /documents/ai-extract   (DocumentController@aiExtract, auth)
   │  App\Services\AiExtractionService
   │    Http::timeout(..)->withHeaders(X-API-Key)->attach('file', ..)
   │    ->post(config('services.ai.url').'/extract')
   │  map label → document_type_id (by name)
   ▼
AI Service (FastAPI, folder ai-service/)
   1. validasi & deteksi format
   2. PDF → citra per halaman (PyMuPDF, 300 DPI, urutan tetap)
   3. pra-proses OpenCV (orientasi, deskew, denoise, kontras)
   4. OCR Tesseract (lang=ind) per halaman → gabung
   5. pembersihan teks minimal (raw & clean terpisah)
   6. ekstraksi atribut (regex + aturan)
   7. klasifikasi IndoBERT (softmax → argmax, top_k)
   ▼
JSON → Laravel → JSON ke browser → JS isi form → user review → Simpan (store lama)
```

**Konfigurasi Laravel** (`.env` / `.env.example`, dibaca di `config/services.php`):
```
AI_SERVICE_URL=http://127.0.0.1:8001
AI_SERVICE_KEY=change-me
AI_SERVICE_TIMEOUT=60
```

---

## 7. Pipeline AI (detail)

### 7.1 Input & konversi
- Format diterima: `application/pdf`, `image/jpeg`, `image/png`. Format lain ditolak dengan `unsupported_format`.
- PDF dirender per halaman ke citra 300 DPI dengan **PyMuPDF**. Urutan halaman dipertahankan.
- Optimasi: jika halaman PDF punya text layer yang layak (≥ 50 karakter alfanumerik), teks itu boleh dipakai langsung. Pengaturan ini dikontrol flag `USE_PDF_TEXT_LAYER` dan **dinonaktifkan saat evaluasi OCR**.

### 7.2 Pra-proses citra (OpenCV)
Pra-proses diterapkan sesuai kondisi citra dan tidak boleh memotong teks:
1. Koreksi orientasi (rotasi 90/180/270) memakai Tesseract OSD (`--psm 0`).
2. Konversi ke grayscale, lalu deskew (estimasi sudut dari `minAreaRect` atau Hough). Koreksi hanya dilakukan jika |sudut| > 0,5°.
3. Pengurangan noise (`fastNlMeansDenoising` / median blur) hanya untuk citra hasil scan atau foto.
4. Penyesuaian kontras dengan CLAHE, lalu binarisasi adaptif (opsional, dipilih berdasarkan hasil uji sampel).
5. Tidak ada cropping agresif. Padding putih ditambahkan agar teks di tepi tidak terpotong.

### 7.3 OCR
- **Mesin produksi: Tesseract 5** dengan `lang=ind` (traineddata `ind`, opsional `ind+eng`), `--oem 1 --psm 3` (dapat disetel).
- Teks semua halaman digabung dengan penanda `\n\f\n` antar halaman.
- **Justifikasi mesin (untuk Bab 3):** PaddleOCR dibandingkan pada sampel kecil (±30 dokumen beragam: digital, scan, foto) dengan metrik CER/WER, field-level accuracy, dan waktu proses per halaman. Hasil dan alasan pemilihan dicatat di `ai-service/reports/ocr_comparison.md`. Tesseract dipilih kecuali hasil uji menunjukkan selisih akurasi yang signifikan.

### 7.4 Pembersihan teks minimal
- Dilakukan: membuang karakter kontrol atau simbol tak bermakna, menormalisasi spasi berlebih, menyambung kata yang terputus tanda hubung di akhir baris, dan menyatukan pemutusan baris di tengah kalimat.
- **Tidak dilakukan:** stemming, penghapusan stopword, lowercasing paksa, atau penghapusan angka dan tanda baca.
- Yang dipertahankan: nomor dokumen (`/`, `.`, `-`), tanggal, tanda baca bermakna, dan istilah kategori (SPH, BAKN, BAST, dll.).
- `ocr_text_raw` dan `ocr_text_clean` **disimpan terpisah**, baik di respons API maupun di dataset.

### 7.5 Ekstraksi atribut (berbasis aturan)

| Field | Pendekatan | Normalisasi |
|---|---|---|
| `nomor_dokumen` | Cari label `Nomor`/`No.`/`Nomor Surat` diikuti `:`, lalu pola nomor surat (mengandung `/` atau `-` dan angka, mis. `123/HK.810/GSD-R3/XI/2026`). Fallback ke pola nomor di area kop surat. | Hapus spasi di sekitar `/` dan `.`, trim. |
| `tanggal` | Pola tanggal Indonesia (`17 November 2026`, `17-11-2026`, `17/11/2026`, `Surabaya, 17 Nov 2026`). Prioritas: tanggal di dekat kota atau tanda tangan, lalu tanggal pertama di halaman 1. | `YYYY-MM-DD`, bulan Indonesia dipetakan ke angka. |
| `perihal` | Label `Perihal`/`Hal`/`Subject`/`Tentang` diikuti `:`, ambil sampai akhir baris (boleh lanjut 1 baris jika terpotong). Fallback ke judul dokumen (baris berhuruf kapital di atas). | Trim, rapikan spasi, maksimal 255 karakter. |

**Status per field:**
- `ok`: nilai ditemukan dan lolos validasi format.
- `not_available`: teks OCR terbaca baik (cukup karakter), tetapi tidak ada label atau pola untuk field tersebut. Artinya informasi memang tidak tercantum di dokumen.
- `failed`: OCR gagal atau teks terlalu sedikit/rusak, atau kandidat ditemukan tetapi tidak valid (mis. tanggal 31-02).

### 7.6 Klasifikasi IndoBERT
- Model dasar: `indobenchmark/indobert-base-p1` yang di-fine-tune untuk sequence classification (19 kelas, softmax).
- Input: `ocr_text_clean`. Tokenizer IndoBERT dengan `max_length=512` dan truncation. Strategi chunking (head 512 token, atau head+tail) dipilih berdasarkan data validasi.
- Output: `label = argmax`, `confidence = p(label)`, `top_k` = 3 skor teratas.
- Label model diambil dari `labels.json` yang **diekspor dari tabel `document_types`** (nama persis).

### 7.7 Label (sumber kebenaran: tabel `document_types`)

```
SPPH/Undangan · SPH · BAKN · MOM · KONTRAK · SPK/FPB/PO · Justifikasi Kebutuhan ·
Justifikasi Pengadaan · Kajian Bisnis · TOR/RKS Teknis · RKS Administrasi ·
Surat Penetapan · BAPP/BAUT/BAST/Berita Acara Lainnya · Surat Kesanggupan ·
Invoice · Tagihan Mitra · JIB · PDRK (Dokumen RRA) · Dokumen Lainnya
```

Catatan:
- Di DB, label "Kontrak" tertulis `KONTRAK` (huruf kapital) dan tetap dipakai apa adanya.
- `Surat Kesangupan` di DB **diperbaiki** menjadi `Surat Kesanggupan` lewat migrasi (§9).

---

## 8. Kontrak API Layanan AI

### `GET /health`
```json
{ "status": "ok", "ocr_engine": "tesseract 5.x", "model_version": "indobert-r3-v1" }
```

### `POST /extract`
- Header: `X-API-Key: <AI_SERVICE_KEY>`
- Body: `multipart/form-data`, field `file`.

**200 OK**
```json
{
  "document_id": "c1f3…uuid",
  "model_version": "indobert-r3-v1",
  "pages_processed": 2,
  "processing_ms": 8421,
  "fields": {
    "nomor_dokumen": { "value": "123/HK.810/GSD-R3/XI/2026", "status": "ok" },
    "tanggal":       { "value": "2026-11-17", "status": "ok" },
    "perihal":       { "value": null, "status": "not_available" }
  },
  "classification": {
    "label": "SPH",
    "confidence": 0.91,
    "top_k": [
      { "label": "SPH", "score": 0.91 },
      { "label": "SPPH/Undangan", "score": 0.05 },
      { "label": "Dokumen Lainnya", "score": 0.02 }
    ]
  },
  "ocr_text_raw": "…",
  "ocr_text_clean": "…"
}
```

**Error** (format seragam)
```json
{ "error": { "code": "unsupported_format", "message": "Format file tidak didukung. Gunakan PDF, JPG, atau PNG." } }
```

| HTTP | `code` | Kapan |
|---|---|---|
| 400 | `unsupported_format` | MIME atau ekstensi di luar PDF/JPG/PNG |
| 400 | `corrupt_file` | PDF/gambar tidak bisa dibuka |
| 401 | `unauthorized` | API key salah atau tidak ada |
| 413 | `file_too_large` | > 10 MB |
| 422 | `no_text` | OCR tidak menghasilkan teks yang layak (semua field `failed`) |
| 500 | `model_error` | Gagal memuat atau menjalankan model |
| 504 | `timeout` | Proses melebihi batas waktu internal |

Jika OCR berhasil tetapi klasifikasi gagal, layanan AI mengembalikan **200** dengan `classification: null` dan field tetap terisi (degradasi parsial).

### Endpoint Laravel `POST /documents/ai-extract` (dipakai browser)
Endpoint ini meneruskan respons AI dan menambahkan pemetaan ID:
```json
{
  "ok": true,
  "fields": { "...": "sama seperti di atas" },
  "classification": { "label": "SPH", "confidence": 0.91, "document_type_id": 2, "top_k": [ ... ] }
}
```
Saat gagal, endpoint mengembalikan `{ "ok": false, "message": "Layanan AI tidak tersedia, silakan isi manual." }` dengan HTTP 200/503. Halaman tidak pernah crash.

---

## 9. Perubahan pada Aplikasi Laravel

Prinsip: **hanya menambah**, tanpa mengubah logika workflow, status, aging, hak akses, atau monitoring.

| File | Perubahan |
|---|---|
| `database/migrations/…_add_document_date_to_documents_table.php` | Kolom `document_date` (`date`, nullable). |
| `database/migrations/…_fix_surat_kesanggupan_label.php` | `UPDATE document_types SET name='Surat Kesanggupan' WHERE name='Surat Kesangupan'` (dengan `down()` untuk rollback). |
| `app/Models/DocumentType.php` | Koreksi ejaan di `DEFAULT_NAMES`. |
| `app/Models/Document.php` | Tambah `document_date` ke `$fillable` dan cast `date`. |
| `app/Services/AiExtractionService.php` (baru) | Klien HTTP ke layanan AI, penanganan error dan timeout, pemetaan label ke ID. |
| `app/Http/Controllers/DocumentController.php` | Method baru `aiExtract()`. Di `store()`/`update()` hanya ditambah validasi `document_date => nullable|date`. |
| `routes/web.php` | `POST /documents/ai-extract` dalam grup `auth`. |
| `config/services.php`, `.env.example` | Blok `ai` (url, key, timeout). |
| `resources/views/documents/create.blade.php` | Field "Tanggal Dokumen", indikator proses, badge "Diisi AI", panel confidence/top-3, keterangan per field, JS `fetch()`. |
| `tests/Feature/AiExtractionTest.php` (baru) | Uji dengan `Http::fake()`: sukses, field kosong, layanan mati, timeout. |

Opsional (jika disetujui): menampilkan `document_date` di halaman detail dan edit.

---

## 10. Data & Pelatihan Model (CRISP-DM)

### Business Understanding
Dokumentasi masalah, alur bisnis input dokumen, 19 kategori beserta definisi dan contohnya (pedoman dari perusahaan), serta target metrik (§1).

### Data Understanding
- Sumber: lampiran asli berbahasa Indonesia dari Telkom Property Regional III, **sesuai izin tertulis perusahaan**.
- Profiling: jumlah per kelas, jumlah halaman, jenis (digital/scan/foto), dan kualitas citra.

### Data Preparation
1. **ID unik** per dokumen (`DOC-0001`, …) yang menghubungkan file, teks OCR raw/clean, label, dan ground truth. Semuanya disimpan di `data/manifest.csv`.
2. **Pembersihan dataset**: buang file rusak, dokumen di luar cakupan, dan duplikat (hash SHA-256 untuk file identik, kemiripan teks MinHash/Jaccard ≥ 0,9 untuk versi mirip). Setiap pembuangan dicatat di `data/excluded.csv` beserta alasannya.
3. **Anonimisasi** informasi sensitif yang tidak diperlukan (NIK, rekening, nomor telepon, nama perorangan) dengan placeholder yang konsisten (`[NAMA]`, `[REKENING]`). Nomor dokumen, tanggal, dan perihal **tidak** disamarkan.
4. **Labeling**: satu label per dokumen mengikuti pedoman. Label ambigu ditinjau ulang oleh dua anotator, dan kesepakatan dihitung dengan Cohen's kappa.
5. **Ground truth atribut**: nomor, tanggal (YYYY-MM-DD), dan perihal ditulis manual, dengan status `ok`/`not_available`.
6. **Input model = `ocr_text_clean` dari pipeline yang sama dengan produksi** (bukan teks yang dikoreksi manual).
7. **Split** 80:10:10 di tingkat dokumen, terstratifikasi per kelas. Semua halaman, salinan, dan versi mirip satu dokumen dikelompokkan dalam satu *group* yang berada di subset yang sama. Seed dan daftar anggota tiap subset disimpan (`data/splits/{train,val,test}.csv`).
8. **Ketidakseimbangan kelas** ditangani **hanya pada data latih** (class weight pada loss, atau oversampling train).

### Modelling
- Baseline: TF-IDF + Logistic Regression.
- Utama: fine-tuning IndoBERT (`indobert-base-p1`). Hyperparameter (lr 2e-5–5e-5, epoch 3–10, batch 8–16, max_length 512, early stopping) dipilih berdasarkan **macro-F1 data validasi**.
- Data uji **hanya dipakai sekali** untuk evaluasi akhir.

### Evaluation
Lihat §11.

### Deployment
Model diekspor ke `ai-service/models/<versi>/`, disajikan lewat FastAPI, lalu diintegrasikan ke Laravel. Setelah itu dilakukan uji black-box dan UAT.

---

## 11. Evaluasi (wajib dilaporkan)

1. **Ekstraksi atribut**: field-level accuracy = atribut benar / total atribut diuji, dihitung per field (nomor, tanggal, perihal) dan keseluruhan pada data uji. Kecocokan dihitung setelah normalisasi (exact match untuk nomor dan tanggal, exact match setelah normalisasi spasi untuk perihal). Status `not_available` dianggap benar jika ground truth juga `not_available`. Analisis kesalahan dikelompokkan per penyebab: OCR salah baca, pola tidak dikenali, atau salah kandidat.
2. **Klasifikasi** (data uji): confusion matrix 19×19, accuracy, serta precision/recall/F1 per kelas, macro, dan weighted. Hasil baseline dan IndoBERT dibandingkan.
3. **Perbandingan OCR** (sampel): Tesseract vs PaddleOCR, dengan CER/WER, field accuracy, dan waktu per halaman.
4. **Black-box testing**: dikerjakan dengan template berikut. Jika ada yang gagal, integrasi diperbaiki lalu diuji ulang, dan hasil uji ulang dicatat.

| ID | Skenario | Input | Expected | Actual | Status |
|---|---|---|---|---|---|
| TC-01 | Upload lampiran PDF valid | PDF SPH 2 halaman | Indikator proses tampil, request terkirim | | |
| TC-02 | Ekstraksi OCR | PDF scan | Teks OCR raw & clean ada di respons | | |
| TC-03 | Pengisian otomatis | PDF dengan nomor/tanggal/perihal | 3 field terisi + badge "Diisi AI" | | |
| TC-04 | Klasifikasi IndoBERT | PDF BAKN | Dropdown = BAKN, confidence tampil | | |
| TC-05 | Simpan ke monitoring | Form hasil AI → Simpan | Dokumen muncul di monitoring, status On Process | | |
| TC-06 | Field tidak ada | Dokumen tanpa "Perihal" | Perihal kosong + "Tidak ditemukan di dokumen" | | |
| TC-07 | Format tidak didukung | .docx | Pesan format tidak didukung, form tetap bisa diisi manual | | |
| TC-08 | File rusak | PDF korup | Pesan file rusak, form manual tetap jalan | | |
| TC-09 | Layanan AI mati | Service dimatikan | Pesan "Layanan AI tidak tersedia", simpan manual berhasil | | |
| TC-10 | Timeout | Dokumen besar / delay buatan | Pesan timeout, form manual tetap jalan | | |
| TC-11 | Edit hasil AI | Ubah jenis hasil AI | Nilai yang disimpan = nilai editan pengguna | | |

Output: `ai-service/reports/evaluation.md` (+ gambar confusion matrix) dan `docs/blackbox-test.md`.

---

## 12. Deliverables & Struktur Folder

```
ai-service/
├── app/                # FastAPI: main.py, ocr.py, preprocess.py, cleaning.py, extract.py, classify.py, schemas.py
├── training/           # prepare_data.py, run_ocr.py, split.py, train_baseline.py, train_indobert.py, evaluate.py
├── notebooks/          # eksplorasi data, analisis error, perbandingan OCR
├── models/             # model terlatih + labels.json (bobot besar tidak di-commit; disediakan via link/release)
├── data/               # (gitignored) raw, ocr, manifest.csv, excluded.csv, splits/
├── reports/            # ocr_comparison.md, evaluation.md, gambar
├── tests/              # pytest untuk extract.py & API
├── requirements.txt
├── Dockerfile          # python:3.11-slim + tesseract-ocr + tesseract-ocr-ind
└── README.md           # arsitektur, cara menjalankan, cara retrain
```

1. Layanan API AI (kode, `requirements.txt`, Dockerfile, petunjuk menjalankan).
2. Skrip dan notebook: persiapan data, OCR, ekstraksi atribut, fine-tuning, evaluasi, beserta model terlatih.
3. Patch Laravel (§9).
4. Laporan evaluasi dan dokumen test case black-box (§11).
5. README: arsitektur, cara menjalankan (Laravel + AI service), cara melatih ulang model.

---

## 13. Milestone (CRISP-DM, ±4 bulan)

| Bulan | Fase | Output |
|---|---|---|
| 1 | Business & Data Understanding | Pedoman kategori, izin data, inventaris & profiling dataset |
| 1–2 | Data Preparation | Manifest, dedup, anonimisasi, label & ground truth, split |
| 2 | Modelling (OCR & ekstraksi) | Pipeline Tesseract, perbandingan OCR, extractor atribut |
| 2–3 | Modelling (klasifikasi) | Baseline TF-IDF+LR, fine-tuning IndoBERT |
| 3 | Evaluation | Laporan metrik & confusion matrix, analisis error |
| 3–4 | Deployment | FastAPI + Docker, patch Laravel, black-box test, UAT |

---

## 14. Risiko & Pertanyaan Terbuka

| # | Risiko / pertanyaan | Mitigasi |
|---|---|---|
| R1 | Jumlah data per kelas sedikit atau tidak seimbang (mis. JIB, PDRK) | Class weight, kumpulkan data tambahan, laporkan per kelas secara jujur |
| R2 | Izin penggunaan data perusahaan | Minta izin tertulis sebelum pengumpulan, anonimisasi |
| R3 | Akurasi Tesseract rendah pada scan miring/buram/foto | Pra-proses, uji sampel, catat sebagai batasan |
| R4 | Batas antarkategori ambigu (mis. Justifikasi Kebutuhan vs Pengadaan, BAPP/BAST) | Pedoman label dari perusahaan, review dua anotator |
| R5 | Dokumen panjang melebihi 512 token | Head/head+tail truncation, dipilih via validasi |
| R6 | Server produksi tanpa GPU | Inferensi CPU, fine-tuning di Colab |
| Q1 | Target metrik 0,80/80% sudah final? | Konfirmasi ke pembimbing |
| Q2 | Apakah `document_date` perlu ditampilkan di halaman monitoring/detail? | Default: tidak (di luar cakupan) |
| Q3 | Satu dokumen dengan beberapa lampiran: file mana yang diproses? | Default: file pertama, pengguna bisa memilih "dokumen utama" |
