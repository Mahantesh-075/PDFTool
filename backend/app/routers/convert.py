"""Single, batch, and download conversion endpoints for PDFtool."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import (
    MAX_BATCH_FILES,
    OUTPUT_DIR,
    SUPPORTED_PATHWAYS,
    UPLOAD_DIR,
    is_supported_conversion,
    sanitize_filename,
)
from app.services.cleanup import cleanup_old_files, safe_remove
from app.services.converter import convert_file
from app.services.pdf_utils import save_upload_file, validate_file_id

router = APIRouter()

MEDIA_TYPES: Dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "txt": "text/plain; charset=utf-8",
    "csv": "text/csv; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "svg": "image/svg+xml",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "bmp": "image/bmp",
    "tiff": "image/tiff",
    "mp3": "audio/mpeg",
    "zip": "application/zip",
}


class ConversionResponse(BaseModel):
    success: bool
    file_id: str
    download_url: str
    metadata: Dict[str, Any]


def _write_download_meta(file_id: str, converted_name: str) -> None:
    meta_path = OUTPUT_DIR / f"meta_{file_id}.json"
    meta_path.write_text(json.dumps({"filename": converted_name}), encoding="utf-8")


def _read_download_meta(file_id: str) -> Optional[str]:
    meta_path = OUTPUT_DIR / f"meta_{file_id}.json"
    if not meta_path.exists():
        return None
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        return data.get("filename")
    except (OSError, json.JSONDecodeError):
        return None


@router.get("/formats")
async def list_supported_formats():
    """Return all supported conversion pathways and available tools."""
    return {
        "pathways": SUPPORTED_PATHWAYS,
        "count": len(SUPPORTED_PATHWAYS),
        "tools": [
            "merge",
            "split",
            "compress",
            "protect",
            "unlock",
            "rotate",
            "watermark",
            "ocr",
            "inspect",
            "images-to-pdf",
            "video-to-mp3",
            "page-numbers",
        ],
    }


@router.post("/convert", response_model=ConversionResponse)
async def convert_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_format: str = Form(...),
    source_format: Optional[str] = Form(None),
    dpi: Optional[int] = Form(150),
    quality: Optional[int] = Form(90),
    pages: Optional[str] = Form(None),
):
    background_tasks.add_task(cleanup_old_files)

    filename = sanitize_filename(file.filename or "upload")
    detected_src = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    src = (source_format or detected_src).lower().strip()
    tgt = target_format.lower().strip()

    if not src:
        raise HTTPException(status_code=400, detail="File has no extension")
    if not is_supported_conversion(src, tgt):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported conversion pathway: {src} to {tgt}",
        )

    file_id = str(uuid.uuid4())
    input_path = UPLOAD_DIR / f"{file_id}.{src}"
    output_path = OUTPUT_DIR / f"converted_{file_id}.{tgt}"

    try:
        original_size = await save_upload_file(file, input_path)

        result = await convert_file(
            str(input_path),
            str(output_path),
            src,
            tgt,
            options={"dpi": dpi, "quality": quality, "pages": pages},
        )
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=f"Conversion failed: {result.get('error', 'Unknown error')}",
            )

        actual_output = Path(result.get("output_path", output_path))
        actual_format = result.get("output_format", tgt)
        stem = Path(filename).stem
        converted_name = f"{stem}.{actual_format}"
        _write_download_meta(file_id, converted_name)

        return ConversionResponse(
            success=True,
            file_id=file_id,
            download_url=f"/api/v1/download/{file_id}",
            metadata={
                "original_name": filename,
                "original_format": src,
                "original_size": original_size,
                "converted_name": converted_name,
                "converted_format": actual_format,
                "converted_size": os.path.getsize(actual_output),
                "page_count": result.get("page_count"),
            },
        )
    finally:
        safe_remove(input_path)


@router.post("/convert/batch")
async def batch_convert_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    target_format: str = Form(...),
    dpi: Optional[int] = Form(150),
    quality: Optional[int] = Form(90),
    pages: Optional[str] = Form(None),
):
    background_tasks.add_task(cleanup_old_files)

    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Batch limit exceeded: maximum {MAX_BATCH_FILES} files per request",
        )

    tgt = target_format.lower().strip()
    results: List[Dict[str, Any]] = []

    for file in files:
        file_id = str(uuid.uuid4())
        filename = sanitize_filename(file.filename or "upload")
        src = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        input_path = UPLOAD_DIR / f"{file_id}.{src or 'bin'}"

        try:
            if not src:
                results.append({"filename": filename, "success": False, "error": "No file extension"})
                continue
            if not is_supported_conversion(src, tgt):
                results.append(
                    {
                        "filename": filename,
                        "success": False,
                        "error": f"Unsupported conversion: {src} to {tgt}",
                    }
                )
                continue

            original_size = await save_upload_file(file, input_path)
            output_path = OUTPUT_DIR / f"converted_{file_id}.{tgt}"
            convert_res = await convert_file(
                str(input_path),
                str(output_path),
                src,
                tgt,
                options={"dpi": dpi, "quality": quality, "pages": pages},
            )

            if convert_res.get("success"):
                actual_output = Path(convert_res.get("output_path", output_path))
                actual_format = convert_res.get("output_format", tgt)
                converted_name = f"{Path(filename).stem}.{actual_format}"
                _write_download_meta(file_id, converted_name)
                results.append(
                    {
                        "filename": filename,
                        "success": True,
                        "file_id": file_id,
                        "download_url": f"/api/v1/download/{file_id}",
                        "converted_name": converted_name,
                        "converted_format": actual_format,
                        "original_size": original_size,
                        "converted_size": os.path.getsize(actual_output),
                    }
                )
            else:
                results.append(
                    {
                        "filename": filename,
                        "success": False,
                        "error": convert_res.get("error", "Conversion failed"),
                    }
                )
        except HTTPException as exc:
            results.append({"filename": filename, "success": False, "error": exc.detail})
        except Exception as exc:
            results.append({"filename": filename, "success": False, "error": str(exc)})
        finally:
            safe_remove(input_path)

    return {"results": results}


@router.get("/download/{file_id}")
async def download_file(
    file_id: str,
    filename: Optional[str] = Query(None),
):
    safe_id = validate_file_id(file_id)
    for file_path in OUTPUT_DIR.glob(f"converted_{safe_id}.*"):
        ext = file_path.suffix.lstrip(".").lower()
        suggested = filename or _read_download_meta(safe_id) or f"pdftool_converted.{ext}"
        safe_name = sanitize_filename(suggested)
        if not safe_name.lower().endswith(f".{ext}"):
            safe_name = f"{Path(safe_name).stem}.{ext}"
        return FileResponse(
            path=file_path,
            filename=safe_name,
            media_type=MEDIA_TYPES.get(ext, "application/octet-stream"),
        )
    raise HTTPException(status_code=404, detail="File not found or expired")
