"""Pembersihan teks OCR MINIMAL (PRD §7.4).

Yang dilakukan: buang karakter kontrol/tak bermakna, rapikan spasi, sambung
kata yang terputus tanda hubung di akhir baris, dan satukan pemutusan baris di
tengah kalimat.

Yang TIDAK dilakukan: stemming, stopword removal, lowercasing, penghapusan
angka/tanda baca. Nomor dokumen (/ . -), tanggal, dan istilah kategori tetap utuh.
"""
from __future__ import annotations

import re
import unicodedata

PAGE_BREAK = "\n\f\n"

# Karakter yang dipertahankan: huruf/angka (termasuk aksen), spasi, newline,
# dan tanda baca yang bermakna pada dokumen administrasi.
_ALLOWED_PUNCT = set(".,:;/\\-–()[]&%'\"!?@#+=_*°§")

_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"}


def _is_meaningful(ch: str) -> bool:
    if ch in "\n ":
        return True
    if ch.isalnum():
        return True
    return ch in _ALLOWED_PUNCT


def _ends_sentence(line: str) -> bool:
    return bool(re.search(r"[.:;!?)]\s*$", line))


def _looks_like_heading_or_field(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    # Baris label seperti "Nomor : ..." / "Perihal: ..." / "Lampiran :"
    if re.match(r"^[A-Za-z][A-Za-z .]{1,25}\s*:", s):
        return True
    # Baris huruf kapital (judul/kop) atau poin bernomor
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        return True
    return bool(re.match(r"^(\d+[.)]|[a-z][.)]|[-•*])\s+", s))


def clean_page(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    for src, dst in _LIGATURES.items():
        text = text.replace(src, dst)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")

    # Buang karakter tak bermakna (sisa noise OCR seperti |, ~, ¬, ¦ ...)
    text = "".join(ch if _is_meaningful(ch) else " " for ch in text)

    # Sambung kata terputus tanda hubung di akhir baris: "pengada-\nan" -> "pengadaan"
    text = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", text)

    # Rapikan spasi berlebih per baris
    lines = [re.sub(r"[ ]{2,}", " ", ln).strip() for ln in text.split("\n")]

    # Buang baris noise (hanya 1-2 karakter non-alfanumerik)
    lines = [ln for ln in lines if not (ln and len(ln) <= 2 and not any(c.isalnum() for c in ln))]

    # Satukan pemutusan baris di tengah kalimat, pertahankan paragraf & baris field
    merged: list[str] = []
    for ln in lines:
        if not ln:
            if merged and merged[-1] != "":
                merged.append("")
            continue
        prev = merged[-1] if merged else ""
        if (
            prev
            and not _ends_sentence(prev)
            and not _looks_like_heading_or_field(prev)
            and not _looks_like_heading_or_field(ln)
            and ln[:1].islower()
        ):
            merged[-1] = f"{prev} {ln}"
        else:
            merged.append(ln)

    return "\n".join(merged).strip()


def clean_text(raw: str) -> str:
    """Bersihkan teks tingkat dokumen; penanda halaman dipertahankan."""
    pages = (raw or "").split("\f")
    cleaned = [clean_page(p) for p in pages]
    return PAGE_BREAK.join(p for p in cleaned if p)


def alnum_count(text: str) -> int:
    return sum(c.isalnum() for c in text or "")
