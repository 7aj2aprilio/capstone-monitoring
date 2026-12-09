# Konteks Proposal Capstone Design and Project

Sumber: `Template Proposal Capstone Design and Project.docx`

## Identitas
- **Judul:** Pemanfaatan Artificial Intelligence Berbasis Natural Language Processing untuk Website Pemantauan Sirkulasi Dokumen pada Telkom Property Regional III
- **Tim:** Anita Veronika Ciptajati (1204230007), Andana Aprilio Wahyudi, Yustika Nur Ramadaniah (1204230106), Yasmin Naila Ramadhanti (1204230126)
- **Prodi:** S1 Sistem Informasi, Direktorat Kampus Surabaya, Universitas Telkom, 2026
- **Mitra/objek:** PT Graha Sarana Duta (Telkom Property) Regional III

## Masalah
- Sistem Monitoring Dokumen (web, Laravel) sudah ada: input dokumen, workflow/disposisi antarunit, status (On Process, Menunggu Konfirmasi, Approved, Return, Rejected, Done), aging, riwayat.
- Pengisian metadata dokumen (nomor, tanggal, perihal, jenis, unit pengirim, PIC, catatan, lampiran) masih **manual** dengan membaca isi attachment.
- Penentuan **jenis dokumen** juga manual. Kategori: SPPH/Undangan, SPH, BAKN, MOM, Kontrak, SPK/FPB/PO, Justifikasi Kebutuhan, Justifikasi Pengadaan, Kajian Bisnis, TOR/RKS Teknis, RKS Administrasi, Surat Penetapan, BAPP/BAUT/BAST/BA Lainnya, Surat Kesanggupan, Invoice, Tagihan Mitra, JIB, PDRK (Dokumen RRA), Dokumen Lainnya.

## Solusi
- **OCR** → ekstraksi teks dari attachment untuk auto-fill metadata.
- **NLP IndoBERT (fine-tuning)** → klasifikasi jenis dokumen (single-label, multiclass, softmax).
- Evaluasi: confusion matrix, accuracy, precision, recall, F1-score; ekstraksi OCR dengan **field-level accuracy**.

## Rumusan Masalah / Tujuan
1. Otomatisasi pengisian informasi dokumen dari attachment (OCR).
2. Otomatisasi klasifikasi dokumen (IndoBERT).
3. Mengetahui kinerja sistem dalam pengelolaan & klasifikasi dokumen.

## Batasan
- Lingkup administrasi Telkom Property Regional III saja.
- Teknologi: OCR + NLP IndoBERT.
- Dokumen berbahasa Indonesia saja.

## Struktur proposal
- BAB I: Latar Belakang, Rumusan, Tujuan, Batasan & Asumsi, Manfaat
- BAB II Landasan Teori: 2.1 Literatur (Sistem Informasi Monitoring Dokumen, Pengelolaan & Klasifikasi Dokumen, AI, OCR, NLP, BERT, IndoBERT, Fine-Tuning, Evaluasi Kinerja: Accuracy/Precision/Recall/F1, Field-level accuracy OCR); **2.2 Penelitian Terdahulu**; Alasan Pemilihan Teori
- BAB III Metodologi: draf CRISP-DM (lihat status)
- Sitasi gaya **APA** (author, tahun).

## Status pekerjaan
- [x] Ringkasan konteks template (file ini)
- [x] 2.2 Penelitian Terdahulu: 10 jurnal (SINTA 1–3, terbit ≥ 2023) → `Penelitian Terdahulu/2.2 Penelitian Terdahulu.pdf`, artikel asli di `Penelitian Terdahulu/Artikel/`, generator `build_pdf.py` (edit isi di list STUDIES lalu jalankan ulang)

- [x] Draf BAB III (22 Okt 2026): CRISP-DM + tahap pendahuluan/akhir, deployment diperluas (FastAPI→Laravel, black-box, UAT) → `Bab 3/BAB III Metodologi Penelitian.pdf`, generator `Bab 3/build_bab3.py`. Referensi Bab 3: 9 artikel ≥2023 DOI valid (Baskara 2025 JATI, Fahrullah 2025 JPCS, Fernando & Guntara 2024 J-INTECH, Hidayat & Nastiti 2024 JSiI, Hutapea 2025, Moeslim 2025 DSI, Pham & Cao The 2024 IEEE Access, Pratiwi 2026 Unitek, Saikin 2025 RIGGS) → PDF di `Bab 3/Artikel/`. User: semua referensi WAJIB terbit ≥2023 + DOI valid. Asumsi yg belum dikonfirmasi user: target metrik 0,80/80%, split 80:10:10, Tesseract vs PaddleOCR, baseline TF-IDF+LR, atribut auto-fill (nomor, tanggal, perihal, unit pengirim).
- [x] BAB III v2 (23 Okt 2026), struktur sesuai Kel9: 3.1 Sistematika (Gambar 3.1 alur CRISP-DM) → 3.1.1–3.1.6 fase CRISP-DM → 3.2 Jadwal Pelaksanaan (Gantt 4 bulan). File `Bab 3/BAB III Metodologi Penelitian (CRISP-DM).pdf`, generator `Bab 3/build_bab3_v2.py`. 9 DOI dicek ulang via Crossref (semua valid); judul Pratiwi 2026 dikoreksi.
- Catatan file Kel9 (22 Okt): Bab 2 kini 9 penelitian (Hamonangan dihapus), ada tabel 'Alasan pemilihan model' 7 baris.

## 10 Penelitian Terdahulu (akreditasi dicek di SINTA, 15 Okt 2026)
| # | Sitasi | Jurnal | SINTA | Topik |
|---|---|---|---|---|
| 1 | Holila et al., 2024 | JUTIF | S2 | OCR Tesseract NIK & nama KTP |
| 2 | Rosyadi et al., 2024 | RESTI | S2 | PaddleOCR + ChatGPT label kemasan |
| 3 | Hutapea et al., 2025 | Insyst | S3 | PaddleOCR ekstraksi invoice |
| 4 | Kristanto & Tanuwijaya, 2026 | Sinkron | S3 | YOLOv12 + PaddleOCR rekening koran |
| 5 | Aziz et al., 2026 | JAIC | S3 | SLR perbandingan engine OCR |
| 6 | Kunaefi et al., 2025 | JIPI | S3 | IndoBERT fine-tuning + focal loss |
| 7 | Perdana & Soyusiawaty, 2025 | Edumatic | S3 | IndoBERT klasifikasi amar putusan |
| 8 | Setiawan & Wulandhari, 2025 | JOIN | S1 | IndoBERT vs LSTM motivation letter |
| 9 | Ariyanto & Aji, 2025 | JURIKOM | S3 | BERT + TF-IDF plagiarisme dokumen |
| 10 | Hamonangan et al., 2026 | JUTIF | S2 | IndoBERT di SI kerja sama (MoU) + monitoring |

Catatan: Mayola et al. (2025, JEPIN S3) & Ali As'ad et al. (2026, Rabit S3) relevan tapi PDF gagal diunduh (JEPIN maintenance, Rabit captcha Cloudflare).
