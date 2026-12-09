"""Uji kontrak API /extract tanpa Tesseract/IndoBERT asli (di-mock)."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("cv2")

from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from app.classify import ClassifierUnavailable  # noqa: E402
from app.ocr import OcrError, OcrResult  # noqa: E402
from tests.test_extract import LETTER  # noqa: E402

client = TestClient(main.app)
PDF = b"%PDF-1.4 fake"


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    monkeypatch.setattr(main, "settings", main.settings.__class__(api_key=""))


def fake_ocr(text):
    return lambda data: OcrResult(text=text, pages_processed=1, page_sources=["ocr"], ms=5)


def test_extract_success(monkeypatch):
    monkeypatch.setattr(main, "run_ocr", fake_ocr(LETTER))
    monkeypatch.setattr(main.classifier, "predict", lambda text, top_k=3: {
        "label": "SPH", "confidence": 0.9, "top_k": [{"label": "SPH", "score": 0.9}],
    })
    res = client.post("/extract", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == 200
    body = res.json()
    assert body["fields"]["nomor_dokumen"]["value"] == "123/HK.810/GSD-R3/XI/2026"
    assert body["classification"]["label"] == "SPH"
    assert body["ocr_text_raw"] != body["ocr_text_clean"]


def test_classifier_missing_is_partial_success(monkeypatch):
    monkeypatch.setattr(main, "run_ocr", fake_ocr(LETTER))

    def boom(*a, **k):
        raise ClassifierUnavailable("no model")

    monkeypatch.setattr(main.classifier, "predict", boom)
    res = client.post("/extract", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == 200
    assert res.json()["classification"] is None


@pytest.mark.parametrize("code,status", [("unsupported_format", 400), ("corrupt_file", 400), ("timeout", 504)])
def test_ocr_errors(monkeypatch, code, status):
    def fail(data):
        raise OcrError(code, "x")

    monkeypatch.setattr(main, "run_ocr", fail)
    res = client.post("/extract", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == status
    assert res.json()["error"]["code"] == code


def test_no_text(monkeypatch):
    monkeypatch.setattr(main, "run_ocr", fake_ocr("  ~~  "))
    res = client.post("/extract", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "no_text"


def test_api_key_required(monkeypatch):
    monkeypatch.setattr(main, "settings", main.settings.__class__(api_key="secret"))
    res = client.post("/extract", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == 401


def test_unsupported_format_real_detection():
    res = client.post("/extract", files={"file": ("a.docx", b"PK\x03\x04", "application/zip")})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "unsupported_format"
