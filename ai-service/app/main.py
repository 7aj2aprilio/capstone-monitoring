"""Layanan AI Monitoring Dokumen: OCR Tesseract + ekstraksi atribut + IndoBERT.

Jalankan:  uvicorn app.main:app --host 127.0.0.1 --port 8001
Kontrak API: lihat docs/PRD.md §8.
"""
from __future__ import annotations

import asyncio
import logging
import uuid

from fastapi import Depends, FastAPI, File, Header, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from .anonymize import anonymize
from .classify import ClassifierUnavailable, classifier
from .cleaning import alnum_count, clean_text
from .config import settings
from .extract import MIN_READABLE_ALNUM, extract_fields
from .ocr import OcrError, _tesseract, run_ocr

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("ai-service")

app = FastAPI(title="Monitoring Dokumen AI Service", version="1.0.0")

STATUS_BY_CODE = {
    "unsupported_format": 400,
    "corrupt_file": 400,
    "unauthorized": 401,
    "file_too_large": 413,
    "no_text": 422,
    "model_error": 500,
    "timeout": 504,
}


def error(code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=STATUS_BY_CODE.get(code, 500), content={"error": {"code": code, "message": message}})


class ApiError(Exception):
    def __init__(self, code: str, message: str):
        self.code, self.message = code, message


@app.exception_handler(ApiError)
async def _api_error_handler(_, exc: ApiError):
    return error(exc.code, exc.message)


def require_key(x_api_key: str | None = Header(default=None)):
    if settings.api_key and x_api_key != settings.api_key:
        raise ApiError("unauthorized", "API key tidak valid.")


def tesseract_version() -> str:
    try:
        return f"tesseract {_tesseract().get_tesseract_version()}"
    except Exception:
        return "tesseract (tidak terdeteksi)"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ocr_engine": tesseract_version(),
        "classifier_available": classifier.available,
        "model_version": classifier.version if classifier.available else None,
    }


def model_input(clean: str) -> str:
    """Teks yang masuk ke IndoBERT. HARUS identik dengan training/run_ocr.py."""
    return anonymize(clean)


def process(data: bytes) -> dict:
    """Pipeline sinkron: OCR -> pembersihan -> ekstraksi -> klasifikasi."""
    ocr = run_ocr(data)
    raw = ocr.text
    clean = clean_text(raw)

    if alnum_count(clean) < MIN_READABLE_ALNUM:
        raise OcrError("no_text", "Teks pada dokumen tidak dapat dibaca.")

    # Ekstraksi atribut memakai teks raw (struktur baris lebih utuh),
    # klasifikasi memakai teks clean (sama dengan kondisi pelatihan).
    fields = extract_fields(raw)

    classification = None
    try:
        classification = classifier.predict(model_input(clean), top_k=settings.top_k)
    except ClassifierUnavailable as exc:
        log.warning("Classifier unavailable: %s", exc)
    except Exception:
        log.exception("Classification failed")

    return {
        "document_id": str(uuid.uuid4()),
        "model_version": classifier.version if classifier.available else None,
        "pages_processed": ocr.pages_processed,
        "page_sources": ocr.page_sources,
        "processing_ms": ocr.ms,
        "fields": fields,
        "classification": classification,
        "ocr_text_raw": raw,
        "ocr_text_clean": clean,
    }


@app.post("/extract", dependencies=[Depends(require_key)])
async def extract(file: UploadFile = File(...)):
    max_bytes = settings.max_file_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)  # file hanya di memori, tidak disimpan (NFR-3)
    await file.close()

    if len(data) > max_bytes:
        raise ApiError("file_too_large", f"Ukuran file melebihi {settings.max_file_mb} MB.")
    if not data:
        raise ApiError("corrupt_file", "File kosong.")

    try:
        result = await asyncio.wait_for(run_in_threadpool(process, data), timeout=settings.timeout_s + 5)
    except asyncio.TimeoutError:
        raise ApiError("timeout", "Pemrosesan dokumen melebihi batas waktu.")
    except OcrError as exc:
        raise ApiError(exc.code, exc.message)
    except Exception:
        log.exception("Unexpected failure")
        raise ApiError("model_error", "Terjadi kesalahan internal saat memproses dokumen.")

    log.info("extract ok id=%s pages=%s ms=%s", result["document_id"], result["pages_processed"], result["processing_ms"])
    return result
