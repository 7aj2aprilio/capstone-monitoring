"""Konfigurasi layanan AI dari environment variable."""
import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Muat ai-service/.env bila ada (env var sistem tetap diutamakan)
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env", override=False)
except ImportError:
    pass


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    api_key: str = field(default_factory=lambda: os.getenv("AI_SERVICE_KEY", ""))
    model_dir: Path = field(default_factory=lambda: Path(os.getenv("MODEL_DIR", BASE_DIR / "models" / "indobert")))
    # Jika diisi & file ada, model dibaca dari zip ini (diekstrak otomatis ke
    # models/_zip_cache/) dan MODEL_DIR diabaikan. Path relatif = relatif ke ai-service/.
    model_zip: Path | None = field(
        default_factory=lambda: (BASE_DIR / os.environ["MODEL_ZIP"]).resolve() if os.getenv("MODEL_ZIP") else None
    )
    labels_path: Path = field(default_factory=lambda: Path(os.getenv("LABELS_PATH", BASE_DIR / "models" / "labels.json")))
    tesseract_cmd: str = field(default_factory=lambda: os.getenv("TESSERACT_CMD", ""))
    tesseract_lang: str = field(default_factory=lambda: os.getenv("TESSERACT_LANG", "ind"))
    tesseract_config: str = field(default_factory=lambda: os.getenv("TESSERACT_CONFIG", "--oem 1 --psm 3"))
    render_dpi: int = field(default_factory=lambda: int(os.getenv("RENDER_DPI", "300")))
    max_pages: int = field(default_factory=lambda: int(os.getenv("MAX_PAGES", "10")))
    max_file_mb: int = field(default_factory=lambda: int(os.getenv("MAX_FILE_MB", "10")))
    timeout_s: int = field(default_factory=lambda: int(os.getenv("PROCESS_TIMEOUT", "55")))
    # Pakai text layer PDF jika ada (lebih cepat). Matikan saat evaluasi OCR.
    use_pdf_text_layer: bool = field(default_factory=lambda: _bool("USE_PDF_TEXT_LAYER", True))
    max_length: int = field(default_factory=lambda: int(os.getenv("MAX_LENGTH", "512")))
    top_k: int = field(default_factory=lambda: int(os.getenv("TOP_K", "3")))


settings = Settings()
