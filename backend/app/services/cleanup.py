"""TTL-based temporary and output file cleanup service."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Iterable, Optional

from app.config import FILE_RETENTION_SECONDS, OUTPUT_DIR, UPLOAD_DIR

logger = logging.getLogger(__name__)


def cleanup_old_files(
    retention_seconds: Optional[int] = None,
    directories: Optional[Iterable[Path]] = None,
) -> int:
    """Delete files older than `retention_seconds` in upload/output directories."""
    ttl = FILE_RETENTION_SECONDS if retention_seconds is None else retention_seconds
    dirs = list(directories) if directories is not None else [UPLOAD_DIR, OUTPUT_DIR]
    now = time.time()
    deleted_count = 0

    for directory in dirs:
        if not directory.exists():
            continue

        for file_path in directory.iterdir():
            if not file_path.is_file():
                continue
            file_age = now - file_path.stat().st_mtime
            if file_age > ttl:
                try:
                    file_path.unlink()
                    deleted_count += 1
                    logger.info("Deleted expired file: %s", file_path)
                except OSError as exc:
                    logger.error("Failed to delete %s: %s", file_path, exc)

    return deleted_count


def safe_remove(path: Optional[Path | str]) -> None:
    """Remove a temporary file if it exists without raising on missing files."""
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not remove temp file %s: %s", path, exc)
