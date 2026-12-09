"""Tahap Data Preparation (2): OCR seluruh dataset dengan pipeline PRODUKSI,
simpan teks raw & clean terpisah, lalu kelompokkan near-duplicate (versi mirip)
ke group_id yang sama supaya tidak bocor antar subset.

Output : data/ocr/<doc_id>.raw.txt, data/ocr/<doc_id>.clean.txt,
         manifest.csv (kolom group_id diperbarui), excluded.csv (+ teks kosong)

Jalankan: python -m training.run_ocr [--no-text-layer] [--threshold 0.9]
Gunakan --no-text-layer agar PDF digital juga melalui OCR (kondisi terburuk).
"""
from __future__ import annotations

import argparse
import re

from app.cleaning import alnum_count, clean_text
from app.extract import MIN_READABLE_ALNUM
from app.ocr import OcrError, run_ocr

from .common import (EXCLUDED, MANIFEST, MANIFEST_COLUMNS, OCR_DIR, RAW_DIR, clean_text_path, raw_text_path,
                     read_csv, write_csv)


def shingles(text: str, k: int = 5) -> set[str]:
    tokens = re.findall(r"\w+", text.lower())
    return {" ".join(tokens[i:i + k]) for i in range(max(1, len(tokens) - k + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


class UnionFind:
    def __init__(self, items):
        self.parent = {i: i for i in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-text-layer", action="store_true", help="paksa OCR walau PDF punya text layer")
    ap.add_argument("--threshold", type=float, default=0.9, help="Jaccard minimal untuk near-duplicate")
    ap.add_argument("--force", action="store_true", help="ulangi OCR walau file teks sudah ada")
    args = ap.parse_args()

    OCR_DIR.mkdir(parents=True, exist_ok=True)
    manifest = read_csv(MANIFEST)
    excluded = read_csv(EXCLUDED)
    kept = []

    for i, row in enumerate(manifest, 1):
        doc_id = row["doc_id"]
        if args.force or not clean_text_path(doc_id).exists():
            try:
                result = run_ocr((RAW_DIR / row["file"]).read_bytes(), use_text_layer=not args.no_text_layer)
            except OcrError as exc:
                excluded.append({"file": row["file"], "label": row["label"], "reason": f"OCR gagal: {exc.code}"})
                print(f"[{i}/{len(manifest)}] {doc_id} GAGAL {exc.code}")
                continue
            raw_text_path(doc_id).write_text(result.text, encoding="utf-8")
            clean_text_path(doc_id).write_text(clean_text(result.text), encoding="utf-8")
            print(f"[{i}/{len(manifest)}] {doc_id} {result.pages_processed} hal, {result.ms} ms")

        if alnum_count(clean_text_path(doc_id).read_text(encoding="utf-8")) < MIN_READABLE_ALNUM:
            excluded.append({"file": row["file"], "label": row["label"], "reason": "teks OCR kosong/tidak terbaca"})
            continue
        kept.append(row)

    # Near-duplicate grouping (O(n^2), cukup untuk ratusan-ribuan dokumen)
    sh = {r["doc_id"]: shingles(clean_text_path(r["doc_id"]).read_text(encoding="utf-8")) for r in kept}
    uf = UnionFind(sh.keys())
    ids = list(sh)
    pairs = 0
    for a_i, a in enumerate(ids):
        for b in ids[a_i + 1:]:
            if jaccard(sh[a], sh[b]) >= args.threshold:
                uf.union(a, b)
                pairs += 1
    for r in kept:
        r["group_id"] = uf.find(r["doc_id"])

    write_csv(MANIFEST, kept, MANIFEST_COLUMNS)
    write_csv(EXCLUDED, excluded, ["file", "label", "reason"])
    groups = len({r["group_id"] for r in kept})
    print(f"Selesai: {len(kept)} dokumen, {groups} grup ({pairs} pasangan near-duplicate).")


if __name__ == "__main__":
    main()
