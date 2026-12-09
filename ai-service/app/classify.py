"""Klasifikasi jenis dokumen dengan IndoBERT hasil fine-tuning (PRD §7.6).

Model dimuat sekali (lazy). Jika folder model belum ada (model belum dilatih),
classifier dianggap tidak tersedia dan API mengembalikan classification=null
sehingga ekstraksi atribut tetap berjalan (degradasi parsial).
"""
from __future__ import annotations

import json
import logging
import shutil
import threading
import time
import zipfile
from pathlib import Path

from .config import settings

log = logging.getLogger(__name__)


class ClassifierUnavailable(Exception):
    pass


def extract_model_zip(zip_path: Path, cache_root: Path) -> tuple[Path, str]:
    """Ekstrak folder model (yang berisi config.json) dari zip ke cache.

    Zip boleh berisi model di root atau di subfolder (mis.
    ``indobert-jenis-dokumen/final/``). Ekstraksi hanya diulang bila zip
    berubah (ukuran/mtime), jadi start berikutnya langsung pakai cache.
    Mengembalikan (folder model, versi default).
    """
    stat = zip_path.stat()
    stamp = f"{stat.st_size}-{int(stat.st_mtime)}"
    target = cache_root / zip_path.stem
    marker = target / ".source"

    with zipfile.ZipFile(zip_path) as zf:
        configs = [n for n in zf.namelist() if n == "config.json" or n.endswith("/config.json")]
        if not configs:
            raise ClassifierUnavailable(f"config.json tidak ditemukan di dalam {zip_path}")
        prefix = min(configs, key=len)[: -len("config.json")]
        name = prefix.rstrip("/").split("/")
        version = "-".join(p for p in name if p and p != "final") or zip_path.stem
        version = f"{version}-{time.strftime('%Y%m%d', time.localtime(stat.st_mtime))}"

        if marker.exists() and marker.read_text("utf-8") == stamp:
            return target, version

        log.info("Mengekstrak model dari %s ke %s", zip_path, target)
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        for info in zf.infolist():
            if info.is_dir() or not info.filename.startswith(prefix):
                continue
            rel = Path(info.filename[len(prefix):])
            if rel.is_absolute() or ".." in rel.parts:
                continue
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
        marker.write_text(stamp, "utf-8")
    return target, version


def load_labels(path: Path | None = None) -> list[str]:
    with open(path or settings.labels_path, encoding="utf-8") as fh:
        return json.load(fh)


class IndoBertClassifier:
    def __init__(self, model_dir: Path, max_length: int = 512, model_zip: Path | None = None):
        self.model_dir = Path(model_dir)
        self.model_zip = Path(model_zip) if model_zip else None
        self.max_length = max_length
        self._lock = threading.Lock()
        self._model = None
        self._tokenizer = None
        self._default_version: str | None = None
        self.labels: list[str] = []
        self.version = "unloaded"

    @property
    def available(self) -> bool:
        if self.model_zip is not None and self.model_zip.is_file():
            return True
        return (self.model_dir / "config.json").exists()

    def _load(self):
        if self._model is not None:
            return
        if not self.available:
            raise ClassifierUnavailable(f"Model belum tersedia ({self.model_zip or self.model_dir})")
        with self._lock:
            if self._model is not None:
                return
            if self.model_zip is not None and self.model_zip.is_file():
                # Cache di samping MODEL_DIR (models/_zip_cache/<nama zip>)
                self.model_dir, self._default_version = extract_model_zip(
                    self.model_zip, self.model_dir.parent / "_zip_cache"
                )
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            torch.set_num_threads(max(1, torch.get_num_threads()))
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
            model = AutoModelForSequenceClassification.from_pretrained(self.model_dir)
            model.eval()
            id2label = model.config.id2label
            self.labels = [id2label[i] for i in range(len(id2label))]
            meta = self.model_dir / "training_meta.json"
            fallback = self._default_version or self.model_dir.name
            self.version = json.loads(meta.read_text("utf-8")).get("model_version", fallback) if meta.exists() else fallback
            self._model = model
            log.info("IndoBERT loaded: %s (%d labels)", self.version, len(self.labels))

    def predict(self, text: str, top_k: int = 3) -> dict:
        self._load()
        import torch

        enc = self._tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            padding=False,
            return_tensors="pt",
        )
        with torch.inference_mode():
            logits = self._model(**enc).logits[0]
        probs = torch.softmax(logits, dim=-1)
        best = int(torch.argmax(probs))
        scores, idx = torch.topk(probs, k=min(top_k, len(self.labels)))
        return {
            "label": self.labels[best],
            "confidence": round(float(probs[best]), 4),
            "top_k": [
                {"label": self.labels[int(i)], "score": round(float(s), 4)} for s, i in zip(scores, idx)
            ],
        }


classifier = IndoBertClassifier(settings.model_dir, settings.max_length, settings.model_zip)
