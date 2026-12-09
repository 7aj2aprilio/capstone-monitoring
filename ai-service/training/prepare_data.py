"""Tahap Data Preparation (1): inventaris dataset, ID unik, buang file rusak,
di luar cakupan, dan duplikat persis. Setiap pembuangan dicatat beserta alasannya.

Input  : data/raw/**  (PDF/JPG/PNG)  +  data/labels.csv
         labels.csv kolom: file,label,gt_nomor_dokumen,gt_tanggal,gt_perihal
         - file  : path relatif terhadap data/raw/
         - label : salah satu dari models/labels.json, atau "OUT_OF_SCOPE"
         - gt_*  : ground truth atribut; kosongkan bila memang tidak ada di dokumen
                   (dihitung sebagai not_available). gt_tanggal format YYYY-MM-DD.
Output : data/manifest.csv, data/excluded.csv

Jalankan: python -m training.prepare_data
"""
from __future__ import annotations

import hashlib
from collections import Counter

from .common import (EXCLUDED, LABELS_CSV, MANIFEST, MANIFEST_COLUMNS, RAW_DIR, load_labels, read_csv,
                     write_csv)

SUPPORTED = {".pdf", ".jpg", ".jpeg", ".png"}


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def page_count(path) -> int | None:
    """Jumlah halaman; None jika file rusak."""
    try:
        if path.suffix.lower() == ".pdf":
            import pymupdf

            with pymupdf.open(path) as doc:
                if doc.needs_pass or doc.page_count == 0:
                    return None
                return doc.page_count
        import cv2

        return 1 if cv2.imread(str(path)) is not None else None
    except Exception:
        return None


def main() -> None:
    labels = set(load_labels())
    rows = read_csv(LABELS_CSV)
    if not rows:
        raise SystemExit(f"{LABELS_CSV} belum ada / kosong. Lihat docstring skrip ini untuk formatnya.")

    kept, excluded, seen = [], [], {}
    for row in rows:
        rel = row["file"].strip()
        path = RAW_DIR / rel
        reason = None
        if not path.exists():
            reason = "file tidak ditemukan"
        elif path.suffix.lower() not in SUPPORTED:
            reason = f"format tidak didukung ({path.suffix})"
        elif row.get("label", "").strip() == "OUT_OF_SCOPE":
            reason = "di luar cakupan"
        elif row.get("label", "").strip() not in labels:
            reason = f"label tidak dikenal: {row.get('label')!r}"

        digest = None
        if reason is None:
            digest = sha256(path)
            if digest in seen:
                reason = f"duplikat persis dari {seen[digest]}"
        pages = None
        if reason is None:
            pages = page_count(path)
            if pages is None:
                reason = "file rusak / terkunci / tidak dapat dibuka"

        if reason:
            excluded.append({"file": rel, "label": row.get("label", ""), "reason": reason})
            continue

        doc_id = f"DOC-{len(kept) + 1:04d}"
        seen[digest] = doc_id
        kept.append({
            "doc_id": doc_id,
            "file": rel,
            "sha256": digest,
            "label": row["label"].strip(),
            "group_id": doc_id,  # diperbarui run_ocr.py untuk near-duplicate
            "pages": pages,
            "gt_nomor_dokumen": row.get("gt_nomor_dokumen", "").strip(),
            "gt_tanggal": row.get("gt_tanggal", "").strip(),
            "gt_perihal": row.get("gt_perihal", "").strip(),
        })

    write_csv(MANIFEST, kept, MANIFEST_COLUMNS)
    write_csv(EXCLUDED, excluded, ["file", "label", "reason"])

    print(f"Dipakai: {len(kept)} dokumen | Dibuang: {len(excluded)} (lihat {EXCLUDED.name})")
    for label, n in sorted(Counter(r["label"] for r in kept).items(), key=lambda x: -x[1]):
        print(f"  {n:4d}  {label}")


if __name__ == "__main__":
    main()
