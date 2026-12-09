"""Penyamaran informasi sensitif secara konsisten (PRD §10, Data Preparation).

Diterapkan SAMA di pelatihan dan inferensi sebelum klasifikasi, supaya kondisi
latih = kondisi produksi. Nomor dokumen, tanggal, dan perihal TIDAK disamarkan
(ekstraksi atribut memakai teks raw).
"""
from __future__ import annotations

import re

_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL]"),
    # NIK / NPWP (15-16 digit, boleh dengan titik/strip)
    (re.compile(r"\b\d{2}[.\-]?\d{3}[.\-]?\d{3}[.\-]?\d[.\-]?\d{3}[.\-]?\d{3}\b"), "[NPWP]"),
    (re.compile(r"\b\d{16}\b"), "[NIK]"),
    # Nomor rekening setelah kata rekening/rek
    (re.compile(r"(?i)(\b(?:no\.?\s*)?(?:rekening|rek\.?)\s*[:.]?\s*)[\d\- ]{6,25}\d"), r"\1[REKENING]"),
    # Telepon/HP Indonesia
    (re.compile(r"(?<!\d)(?:\+62|62|0)8\d{1,3}[\s\-]?\d{3,4}[\s\-]?\d{3,5}(?!\d)"), "[TELEPON]"),
    (re.compile(r"\(0\d{2,3}\)\s?\d{3,4}[\s\-]?\d{3,4}"), "[TELEPON]"),
]


def anonymize(text: str) -> str:
    for pattern, repl in _RULES:
        text = pattern.sub(repl, text)
    return text
