# Pengujian Black-Box: Fitur Auto-Fill AI pada Input Dokumen

Lingkungan uji: Laravel (`php artisan serve`) + AI service (`uvicorn app.main:app --port 8001`), login sebagai user unit BSRM.
Isi kolom **Actual** dan **Status** (Lulus/Gagal) saat pengujian. Jika gagal, perbaiki integrasi lalu uji ulang dan catat hasil uji ulang di bagian bawah.

| ID | Skenario | Langkah / Input | Expected | Actual | Status |
|---|---|---|---|---|---|
| TC-01 | Upload lampiran | Buka Input Dokumen, pilih PDF SPH 2 halaman | Panel AI muncul dengan indikator "Membaca dokumen…", form tetap bisa diisi | | |
| TC-02 | Ekstraksi OCR | PDF hasil scan (tanpa text layer) | Respons `/extract` berisi `ocr_text_raw` & `ocr_text_clean` yang tidak kosong | | |
| TC-03 | Pengisian otomatis | PDF yang memuat nomor, tanggal, perihal | Nomor Dokumen, Tanggal Dokumen, Perihal terisi + badge "Diisi AI" | | |
| TC-04 | Klasifikasi IndoBERT | PDF BAKN | Jenis Dokumen = BAKN, confidence (%) dan alternatif top-3 tampil | | |
| TC-05 | Simpan ke monitoring | Lengkapi PIC, klik Simpan Dokumen | Dokumen tampil di Monitoring dengan status On Process; `document_date` tersimpan | | |
| TC-06 | Field tidak tersedia | Dokumen tanpa baris "Perihal" | Perihal kosong + keterangan "Tidak ditemukan di dokumen" | | |
| TC-07 | Format tidak didukung | Pilih file .docx | Pesan "tidak dibaca AI (hanya PDF/JPG/PNG)", form manual tetap jalan | | |
| TC-08 | File rusak | PDF korup | Pesan "File rusak atau tidak dapat dibuka", form manual tetap jalan | | |
| TC-09 | Layanan AI mati | Hentikan uvicorn, upload PDF | Pesan "Layanan AI tidak tersedia, silakan isi manual", simpan manual berhasil | | |
| TC-10 | Timeout | `PROCESS_TIMEOUT=1` di AI service, upload PDF 10 halaman | Pesan timeout, form manual tetap jalan | | |
| TC-11 | Edit hasil AI | Ubah Jenis Dokumen hasil AI lalu simpan | Badge "Diisi AI" hilang; nilai tersimpan = nilai editan | | |
| TC-12 | Tidak menimpa isian user | Ketik Nomor Dokumen dulu, lalu upload | Nomor tidak ditimpa; muncul "Saran AI: … Terapkan saran AI" | | |
| TC-13 | Confidence rendah | Dokumen ambigu (confidence < 50%) | Peringatan "Keyakinan rendah, mohon periksa jenis dokumen" | | |
| TC-14 | Multi-lampiran | Pilih 2 file | Muncul pilihan "Dokumen utama", ganti pilihan memicu analisis ulang | | |
| TC-15 | Tanpa konfirmasi tidak tersimpan | Upload PDF, tunggu auto-fill, tutup halaman | Tidak ada dokumen baru di Monitoring | | |

## Uji otomatis pendukung
- Laravel: `php vendor/bin/phpunit tests/Feature/AiExtractionTest.php` (Http::fake: sukses, tanggal invalid, label asing, layanan mati, error code, format, auth, penyimpanan `document_date`).
- AI service: `cd ai-service && python -m pytest -q` (ekstraksi atribut, pembersihan, anonimisasi, split, kontrak API).

## Catatan uji ulang
| Tanggal | ID | Perbaikan | Hasil uji ulang |
|---|---|---|---|
| | | | |
