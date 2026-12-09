"""Application configuration and format registry for PDFtool."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent

# Load .env from backend/ or repository root if present
for env_candidate in (BASE_DIR / ".env", REPO_ROOT / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate)
        break

BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))

_raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
)
CORS_ORIGINS: List[str] = [
    origin.strip() for origin in _raw_origins.split(",") if origin.strip()
]

MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
FILE_RETENTION_SECONDS: int = int(os.getenv("FILE_RETENTION_SECONDS", "3600"))
MAX_BATCH_FILES: int = int(os.getenv("MAX_BATCH_FILES", "20"))

UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "temp_uploads")))
OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "converted_files")))

UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)

IMAGE_FORMATS: Set[str] = {"jpg", "jpeg", "png", "webp", "bmp", "tiff"}

# Explicit allowlist of supported (source, target) conversion pathways
SUPPORTED_PATHWAYS: List[Dict[str, str]] = [
    # PDF -> Document
    {"source": "pdf", "target": "docx", "category": "PDF_TO_DOCUMENT"},
    {"source": "pdf", "target": "xlsx", "category": "PDF_TO_DOCUMENT"},
    {"source": "pdf", "target": "pptx", "category": "PDF_TO_DOCUMENT"},
    {"source": "pdf", "target": "txt", "category": "PDF_TO_DOCUMENT"},
    {"source": "pdf", "target": "html", "category": "PDF_TO_DOCUMENT"},
    # Document -> PDF / Document
    {"source": "docx", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "doc", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "rtf", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "odt", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "xlsx", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "xls", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "xlsx", "target": "csv", "category": "DOCUMENT_TO_PDF"},
    {"source": "csv", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "csv", "target": "xlsx", "category": "DOCUMENT_TO_PDF"},
    {"source": "pptx", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "ppt", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "txt", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "html", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "md", "target": "pdf", "category": "DOCUMENT_TO_PDF"},
    {"source": "md", "target": "html", "category": "DOCUMENT_TO_PDF"},
    # PDF -> Image
    {"source": "pdf", "target": "jpg", "category": "PDF_TO_IMAGE"},
    {"source": "pdf", "target": "jpeg", "category": "PDF_TO_IMAGE"},
    {"source": "pdf", "target": "png", "category": "PDF_TO_IMAGE"},
    {"source": "pdf", "target": "webp", "category": "PDF_TO_IMAGE"},
    {"source": "pdf", "target": "svg", "category": "PDF_TO_IMAGE"},
    # Image -> PDF
    {"source": "jpg", "target": "pdf", "category": "IMAGE_TO_PDF"},
    {"source": "jpeg", "target": "pdf", "category": "IMAGE_TO_PDF"},
    {"source": "png", "target": "pdf", "category": "IMAGE_TO_PDF"},
    {"source": "webp", "target": "pdf", "category": "IMAGE_TO_PDF"},
    {"source": "bmp", "target": "pdf", "category": "IMAGE_TO_PDF"},
    {"source": "tiff", "target": "pdf", "category": "IMAGE_TO_PDF"},
]

# Add all Image <-> Image conversions (excluding identity)
for _src in sorted(IMAGE_FORMATS):
    for _tgt in sorted(IMAGE_FORMATS):
        if _src != _tgt and not (_src in ("jpg", "jpeg") and _tgt in ("jpg", "jpeg")):
            SUPPORTED_PATHWAYS.append(
                {"source": _src, "target": _tgt, "category": "IMAGE_TO_IMAGE"}
            )

# Video / Audio -> MP3 conversions
for _media_src in ("mp4", "mkv", "mov", "avi", "webm", "flv", "wav", "m4a"):
    SUPPORTED_PATHWAYS.append(
        {"source": _media_src, "target": "mp3", "category": "MEDIA_TO_AUDIO"}
    )

SUPPORTED_PAIRS: Set[Tuple[str, str]] = {
    (p["source"], p["target"]) for p in SUPPORTED_PATHWAYS
}

ALLOWED_EXTENSIONS: Set[str] = (
    {p["source"] for p in SUPPORTED_PATHWAYS}
    | {p["target"] for p in SUPPORTED_PATHWAYS}
    | {"zip"}
)


def is_supported_conversion(source_format: str, target_format: str) -> bool:
    """Return True if (source_format, target_format) is in the supported allowlist."""
    return (source_format.lower().strip(), target_format.lower().strip()) in SUPPORTED_PAIRS


def sanitize_filename(name: str, default: str = "document") -> str:
    """Strip directory traversal and unsafe characters from a filename."""
    base = Path(name or default).name
    cleaned = re.sub(r"[^A-Za-z0-9._\-() ]+", "_", base).strip()
    return cleaned or default
