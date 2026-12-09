"""Utilitas bersama skrip pelatihan. Jalankan semua skrip dari folder ai-service/:

    python -m training.<nama_skrip> [opsi]
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW_DIR = DATA / "raw"
OCR_DIR = DATA / "ocr"
SPLIT_DIR = DATA / "splits"
MANIFEST = DATA / "manifest.csv"
EXCLUDED = DATA / "excluded.csv"
LABELS_CSV = DATA / "labels.csv"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"
LABELS_JSON = MODELS / "labels.json"

SEED = 42
FIELDS = ["nomor_dokumen", "tanggal", "perihal"]

MANIFEST_COLUMNS = [
    "doc_id", "file", "sha256", "label", "group_id", "pages",
    "gt_nomor_dokumen", "gt_tanggal", "gt_perihal",
]


def load_labels() -> list[str]:
    return json.loads(LABELS_JSON.read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        # Excel berlocale Indonesia menyimpan CSV dengan pemisah ";" -> deteksi otomatis
        header = fh.readline()
        fh.seek(0)
        delim = ";" if header.count(";") > header.count(",") else ","
        return list(csv.DictReader(fh, delimiter=delim))


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch

        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def clean_text_path(doc_id: str) -> Path:
    return OCR_DIR / f"{doc_id}.clean.txt"


def raw_text_path(doc_id: str) -> Path:
    return OCR_DIR / f"{doc_id}.raw.txt"


def model_text(doc_id: str) -> str:
    """Input model = teks clean (+anonimisasi), identik dengan app.main.model_input."""
    from app.anonymize import anonymize

    return anonymize(clean_text_path(doc_id).read_text(encoding="utf-8"))


def load_split(name: str) -> list[dict]:
    return read_csv(SPLIT_DIR / f"{name}.csv")
