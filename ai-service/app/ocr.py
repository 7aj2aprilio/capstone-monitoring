"""Konversi file -> citra per halaman -> OCR Tesseract (PRD §7.1, §7.3)."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from .cleaning import alnum_count
from .config import settings
from .preprocess import preprocess

log = logging.getLogger(__name__)

PDF_MAGIC = b"%PDF"
PNG_MAGIC = b"\x89PNG"
JPG_MAGIC = b"\xff\xd8\xff"
PAGE_JOIN = "\n\f\n"
MIN_TEXT_LAYER_ALNUM = 50


class OcrError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class OcrResult:
    text: str
    pages_processed: int
    page_sources: list[str] = field(default_factory=list)  # "ocr" | "text_layer"
    ms: int = 0


def detect_format(data: bytes) -> str:
    if data.startswith(PDF_MAGIC):
        return "pdf"
    if data.startswith(PNG_MAGIC):
        return "png"
    if data.startswith(JPG_MAGIC):
        return "jpg"
    raise OcrError("unsupported_format", "Format file tidak didukung. Gunakan PDF, JPG, atau PNG.")


def _tesseract():
    import pytesseract

    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
    return pytesseract


def ocr_image(img: np.ndarray, *, scanned: bool = True) -> str:
    processed = preprocess(img, scanned=scanned)
    try:
        return _tesseract().image_to_string(processed, lang=settings.tesseract_lang, config=settings.tesseract_config)
    except Exception as exc:
        raise OcrError("model_error", f"Tesseract gagal dijalankan: {exc}") from exc


def _render_pdf(data: bytes, *, use_text_layer: bool, deadline: float):
    import pymupdf as fitz

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise OcrError("corrupt_file", "File PDF rusak atau tidak dapat dibuka.") from exc

    if doc.needs_pass:
        raise OcrError("corrupt_file", "File PDF terkunci kata sandi.")
    if doc.page_count == 0:
        raise OcrError("corrupt_file", "File PDF tidak memiliki halaman.")

    zoom = settings.render_dpi / 72
    for index, page in enumerate(doc):  # urutan halaman dipertahankan
        if index >= settings.max_pages:
            break
        if time.monotonic() > deadline:
            raise OcrError("timeout", "Pemrosesan dokumen melebihi batas waktu.")

        if use_text_layer:
            text = page.get_text("text")
            if alnum_count(text) >= MIN_TEXT_LAYER_ALNUM:
                yield text, "text_layer"
                continue

        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csGRAY, alpha=False)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
        yield ocr_image(img, scanned=True), "ocr"


def run_ocr(data: bytes, *, use_text_layer: bool | None = None) -> OcrResult:
    """OCR seluruh dokumen. Teks per halaman digabung dengan penanda '\\f'."""
    started = time.monotonic()
    deadline = started + settings.timeout_s
    use_text_layer = settings.use_pdf_text_layer if use_text_layer is None else use_text_layer
    fmt = detect_format(data)

    pages: list[str] = []
    sources: list[str] = []
    if fmt == "pdf":
        for text, source in _render_pdf(data, use_text_layer=use_text_layer, deadline=deadline):
            pages.append(text)
            sources.append(source)
    else:
        img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise OcrError("corrupt_file", "File gambar rusak atau tidak dapat dibuka.")
        pages.append(ocr_image(img, scanned=True))
        sources.append("ocr")

    return OcrResult(
        text=PAGE_JOIN.join(p.strip() for p in pages),
        pages_processed=len(pages),
        page_sources=sources,
        ms=int((time.monotonic() - started) * 1000),
    )
