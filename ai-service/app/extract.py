"""Ekstraksi atribut berbasis aturan (PRD §7.5): nomor dokumen, tanggal, perihal.

Status per field:
- ok             : nilai ditemukan dan lolos validasi format
- not_available  : teks terbaca baik, tetapi informasi tidak tercantum di dokumen
- failed         : teks tidak layak/terlalu sedikit, atau kandidat ditemukan tetapi tidak valid
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .cleaning import alnum_count

MIN_READABLE_ALNUM = 40  # di bawah ini teks OCR dianggap gagal dibaca

MONTHS = {
    "januari": 1, "jan": 1,
    "februari": 2, "pebruari": 2, "feb": 2, "peb": 2,
    "maret": 3, "mar": 3,
    "april": 4, "apr": 4,
    "mei": 5,
    "juni": 6, "jun": 6,
    "juli": 7, "jul": 7,
    "agustus": 8, "agt": 8, "agu": 8, "ags": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "oktober": 10, "okt": 10, "oct": 10,
    "november": 11, "nopember": 11, "nov": 11, "nop": 11,
    "desember": 12, "des": 12, "dec": 12,
}
_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))


@dataclass
class Field:
    value: str | None
    status: str  # ok | not_available | failed

    def as_dict(self) -> dict:
        return {"value": self.value, "status": self.status}


# ---------------------------------------------------------------- nomor dokumen

_NUMBER_LABEL = re.compile(
    r"^[ \t]*(?:nomor\s+surat|nomor|nomer|no\.?\s*surat|no\.|no)(?![a-z])[ \t]*[:.]?[ \t]*:?[ \t]*(?P<val>.+)$",
    re.IGNORECASE | re.MULTILINE,
)
_NOT_DOC_NUMBER = re.compile(r"^\s*(?:telp|tlp|telepon|hp|fax|faks|rek|rekening|npwp|nik|nip|ktp|wa)\b", re.IGNORECASE)
# Nomor surat: mengandung angka dan setidaknya dua "/" (pola umum surat dinas/BUMN)
_NUMBER_PATTERN = re.compile(r"\b[A-Z0-9][A-Z0-9.\-]*(?:\s*/\s*[A-Z0-9.\-]+){2,}\b", re.IGNORECASE)


def normalize_number(value: str) -> str:
    value = value.strip().strip(".,;:")
    value = re.sub(r"\s*/\s*", "/", value)
    value = re.sub(r"\s*\.\s*(?=\w)", ".", value)
    value = re.sub(r"\s*-\s*", "-", value)
    return re.sub(r"\s{2,}", " ", value)


def _valid_number(value: str) -> bool:
    return bool(re.search(r"\d", value)) and 3 <= len(value) <= 100


def extract_number(text: str) -> Field:
    labelled_candidate = False
    for m in _NUMBER_LABEL.finditer(text):
        raw = m.group("val").strip()
        # Hentikan pada label lain di baris yang sama (mis. "Nomor: xx  Lampiran: 1")
        raw = re.split(r"\s{2,}|\b(?:lampiran|lamp|sifat|tanggal|hal|perihal)\b\s*:", raw, flags=re.IGNORECASE)[0]
        if _NOT_DOC_NUMBER.match(raw):
            continue  # "No. Telp", "Nomor Rekening", dll. bukan nomor dokumen
        labelled_candidate = True
        value = normalize_number(raw)
        if _valid_number(value):
            return Field(value, "ok")

    # Fallback: pola nomor di 25 baris pertama (area kop)
    head = "\n".join(text.splitlines()[:25])
    m = _NUMBER_PATTERN.search(head)
    if m:
        value = normalize_number(m.group(0))
        if _valid_number(value):
            return Field(value, "ok")

    return Field(None, "failed" if labelled_candidate else "not_available")


# ---------------------------------------------------------------------- tanggal

_DATE_TEXT = re.compile(
    rf"\b(?P<d>\d{{1,2}})\s*(?P<m>{_MONTH_RE})\.?\s*(?P<y>\d{{4}})\b", re.IGNORECASE
)
_DATE_NUM = re.compile(r"\b(?P<d>\d{1,2})[/\-.](?P<m>\d{1,2})[/\-.](?P<y>\d{4})\b")
_DATE_ISO = re.compile(r"\b(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})\b")
# "Surabaya, 17 November 2026" / "Tanggal : 17-11-2026"
_PLACE_PREFIX = re.compile(r"(?:^|\n)\s*[A-Z][A-Za-z .]{2,30},\s*$")
_DATE_LABEL = re.compile(r"\b(?:tanggal|tgl)\.?\s*:?\s*$", re.IGNORECASE)


def _to_iso(d: str, m: str, y: str) -> str | None:
    month = int(m) if m.isdigit() else MONTHS.get(m.lower().rstrip("."))
    try:
        return date(int(y), int(month), int(d)).isoformat() if month else None
    except (TypeError, ValueError):
        return None


def _date_candidates(text: str):
    """Yield (posisi, iso_or_None, skor_prioritas)."""
    for regex in (_DATE_TEXT, _DATE_NUM, _DATE_ISO):
        for m in regex.finditer(text):
            iso = _to_iso(m.group("d"), m.group("m"), m.group("y"))
            before = text[max(0, m.start() - 40): m.start()]
            score = 0
            if _PLACE_PREFIX.search(before):
                score += 3  # tanggal surat di dekat nama kota
            if _DATE_LABEL.search(before):
                score += 2
            yield m.start(), iso, score


def extract_date(text: str) -> Field:
    first_page = text.split("\f")[0]
    candidates = list(_date_candidates(first_page)) or list(_date_candidates(text))
    if not candidates:
        return Field(None, "not_available")

    valid = [c for c in candidates if c[1]]
    if not valid:
        return Field(None, "failed")  # ada pola tanggal tapi tidak valid (mis. 31-02)

    # Skor tertinggi dulu, lalu yang paling awal muncul
    valid.sort(key=lambda c: (-c[2], c[0]))
    return Field(valid[0][1], "ok")


# ---------------------------------------------------------------------- perihal

_SUBJECT_LABEL = re.compile(
    r"^[ \t]*(?:perihal|hal|subject|tentang)[ \t]*:[ \t]*(?P<val>.*)$", re.IGNORECASE | re.MULTILINE
)
_STOP_LINE = re.compile(
    r"^\s*(?:kepada|yth|dengan hormat|lampiran|nomor|no\.?|sifat|tanggal)\b", re.IGNORECASE
)


def normalize_subject(value: str) -> str:
    value = re.sub(r"\s+", " ", value).strip().strip(":;,-").strip()
    return value[:255]


def extract_subject(text: str) -> Field:
    lines = text.splitlines()
    m = _SUBJECT_LABEL.search(text)
    if m:
        value = m.group("val").strip()
        # Lanjut satu baris jika perihal terpotong ke baris berikutnya
        line_idx = text[: m.start("val")].count("\n")
        nxt = lines[line_idx + 1].strip() if line_idx + 1 < len(lines) else ""
        if not value and nxt:
            value = nxt
        elif nxt and not _STOP_LINE.match(nxt) and not re.search(r"[.:]$", value) and len(nxt) < 80 and nxt[:1].islower():
            value = f"{value} {nxt}"
        value = normalize_subject(value)
        return Field(value, "ok") if len(value) >= 3 else Field(None, "failed")

    # Fallback: judul dokumen = baris kapital pertama yang cukup panjang (mis. "BERITA ACARA ...")
    for ln in lines[:20]:
        s = ln.strip()
        letters = [c for c in s if c.isalpha()]
        if len(letters) >= 10 and sum(c.isupper() for c in letters) / len(letters) > 0.9 and not _STOP_LINE.match(s):
            if not re.search(r"\b(PT|TBK|JL|JALAN|TELP|FAX)\b", s.upper()):
                return Field(normalize_subject(s), "ok")

    return Field(None, "not_available")


# ------------------------------------------------------------------------ entry

def extract_fields(text: str) -> dict[str, dict]:
    """Ekstraksi semua atribut dari teks OCR (raw atau clean)."""
    if alnum_count(text) < MIN_READABLE_ALNUM:
        failed = Field(None, "failed").as_dict()
        return {"nomor_dokumen": failed, "tanggal": dict(failed), "perihal": dict(failed)}

    return {
        "nomor_dokumen": extract_number(text).as_dict(),
        "tanggal": extract_date(text).as_dict(),
        "perihal": extract_subject(text).as_dict(),
    }
