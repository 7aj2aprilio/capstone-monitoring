# Cara Menjalankan Aplikasi

Aplikasi butuh **2 terminal** yang dibiarkan terbuka:

| Terminal | Isi | Alamat |
|---|---|---|
| 1 | ai-service (OCR + IndoBERT) | http://127.0.0.1:8001 |
| 2 | Laravel | http://127.0.0.1:8000 |

## Terminal 1: ai-service

```
cd "D:\8.ITTS\PELAJARAN\SM 7\Capstone\Project\monitoring-dokumen\ai-service"
.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Siap jika muncul: `Uvicorn running on http://127.0.0.1:8001`.
Cek di browser: http://127.0.0.1:8001/health → harus ada `"status":"ok"`.

## Terminal 2: Laravel

```
cd "D:\8.ITTS\PELAJARAN\SM 7\Capstone\Project\monitoring-dokumen"
php artisan serve
```

## Catatan

- Model dibaca langsung dari `model.zip` (setting `MODEL_ZIP=../model.zip` di `ai-service/.env`),
  diekstrak otomatis sekali ke `ai-service/models/_zip_cache/`. Ganti model = ganti `model.zip`, lalu restart ai-service.
- Upload pertama setelah ai-service dinyalakan butuh ±10 detik (model sedang dimuat).
- `AI_SERVICE_KEY` di `.env` Laravel harus sama dengan `AI_SERVICE_KEY` di `ai-service/.env`.

## Masalah umum

| Gejala | Penyebab | Solusi |
|---|---|---|
| Form: "Layanan AI tidak tersedia, silakan isi manual." | ai-service belum jalan | Jalankan Terminal 1 |
| `[Errno 10048] ... only one usage of each socket address` | Port 8001 sudah dipakai (ai-service sudah jalan di terminal lain) | Tutup terminal lama / Ctrl+C, lalu jalankan lagi |
| Form: "API key tidak valid" | Key Laravel dan ai-service beda | Samakan `AI_SERVICE_KEY` di kedua `.env` |
