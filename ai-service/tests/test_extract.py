from app.cleaning import clean_text
from app.extract import extract_date, extract_fields, extract_number, extract_subject

LETTER = """PT GRAHA SARANA DUTA
Jl. Ketintang No. 156 Surabaya Telp. (031) 8290000

Nomor   : 123 / HK.810 / GSD-R3 / XI / 2026          Surabaya, 17 November 2026
Lampiran : 1 (satu) berkas
Perihal : Penawaran Harga Pekerjaan Pemeliharaan
          Gedung TTC Gayungan

Kepada Yth.
Manager BSRM
"""


def test_full_letter():
    fields = extract_fields(LETTER)
    assert fields["nomor_dokumen"] == {"value": "123/HK.810/GSD-R3/XI/2026", "status": "ok"}
    assert fields["tanggal"] == {"value": "2026-11-17", "status": "ok"}
    assert fields["perihal"]["status"] == "ok"
    assert fields["perihal"]["value"].startswith("Penawaran Harga Pekerjaan Pemeliharaan")


def test_number_ignores_phone_and_month_words():
    text = "No. Telp : 031-123456\nNovember 2026 laporan\nNomor: 045/KU.000/R3-2026"
    assert extract_number(text).value == "045/KU.000/R3-2026"


def test_number_fallback_pattern_in_header():
    text = "BERITA ACARA SERAH TERIMA\n012/BAST/GSD/X/2026\nPada hari ini ..."
    assert extract_number(text).value == "012/BAST/GSD/X/2026"


def test_number_not_available():
    assert extract_number("Dengan hormat, kami sampaikan laporan bulanan.").status == "not_available"


def test_date_numeric_and_variants():
    assert extract_date("Tanggal : 05-03-2026").value == "2026-03-05"
    assert extract_date("Jakarta, 1 Agt 2026").value == "2026-08-01"
    assert extract_date("dibuat 3 Pebruari 2025").value == "2025-02-03"


def test_date_prefers_place_date_over_earlier_mention():
    text = "Merujuk kontrak tanggal 2 Januari 2026\nSurabaya, 10 Maret 2026"
    assert extract_date(text).value == "2026-03-10"


def test_invalid_date_is_failed():
    field = extract_date("Surabaya, 31-02-2026")
    assert field.status == "failed" and field.value is None


def test_date_not_available():
    assert extract_date("Tidak ada tanggal di sini sama sekali").status == "not_available"


def test_subject_fallback_to_title():
    text = "BERITA ACARA PEMERIKSAAN PEKERJAAN\nPada hari ini Senin ..."
    assert extract_subject(text).value == "BERITA ACARA PEMERIKSAAN PEKERJAAN"


def test_unreadable_text_marks_all_failed():
    fields = extract_fields("~~ | ;")
    assert all(f["status"] == "failed" for f in fields.values())


def test_cleaning_is_minimal():
    raw = "Nomor : 12/AB.3/2026 |\n\nkami meng-\najukan permohonan\nuntuk pengadaan barang.\n~~"
    clean = clean_text(raw)
    assert "12/AB.3/2026" in clean          # nomor utuh
    assert "mengajukan" in clean             # hyphen join
    assert "permohonan untuk pengadaan" in clean  # sambung baris di tengah kalimat
    assert "|" not in clean and "~" not in clean
    assert "Nomor" in clean                  # tidak di-lowercase


def test_cleaning_keeps_page_breaks():
    assert "\f" in clean_text("halaman satu isi\n\f\nhalaman dua isi")
