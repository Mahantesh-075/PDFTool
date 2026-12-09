"""Power PDF feature endpoints: merge, split, compress, protect, unlock, rotate, watermark, OCR, inspect."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import fitz
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from app.config import IMAGE_FORMATS, OUTPUT_DIR, UPLOAD_DIR, sanitize_filename
from app.services.cleanup import cleanup_old_files, safe_remove
from app.services.media_converter import (
    MEDIA_TO_MP3_FORMATS,
    convert_media_file_to_mp3,
    convert_url_to_mp3,
)
from app.services.pdf_utils import parse_page_range, save_upload_file

try:
    from PIL import Image
except ImportError:
    Image = None

router = APIRouter()


def _save_meta(file_id: str, filename: str) -> None:
    meta_path = OUTPUT_DIR / f"meta_{file_id}.json"
    meta_path.write_text(json.dumps({"filename": sanitize_filename(filename)}), encoding="utf-8")


def _open_pdf(path: Path, password: Optional[str] = None) -> fitz.Document:
    try:
        doc = fitz.open(path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted PDF file: {exc}") from exc

    if doc.is_encrypted:
        if not password or not doc.authenticate(password):
            doc.close()
            raise HTTPException(
                status_code=400,
                detail="PDF is password-protected; a valid password is required",
            )
    return doc


@router.post("/merge")
async def merge_pdfs(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
):
    background_tasks.add_task(cleanup_old_files)

    if len(files) < 2:
        raise HTTPException(status_code=400, detail="At least two PDF files are required for merging")

    file_id = str(uuid.uuid4())
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"
    temp_paths: List[Path] = []
    doc_main = fitz.open()

    try:
        total_pages = 0
        for upload in files:
            temp_path = UPLOAD_DIR / f"temp_{uuid.uuid4()}.pdf"
            temp_paths.append(temp_path)
            await save_upload_file(upload, temp_path)

            doc_to_add = _open_pdf(temp_path)
            try:
                total_pages += len(doc_to_add)
                doc_main.insert_pdf(doc_to_add)
            finally:
                doc_to_add.close()

        doc_main.save(output_path, garbage=3, deflate=True)
        _save_meta(file_id, "merged_document.pdf")

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "file_count": len(files),
                "page_count": total_pages,
                "converted_name": "merged_document.pdf",
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Merge failed: {exc}") from exc
    finally:
        doc_main.close()
        for tmp in temp_paths:
            safe_remove(tmp)


@router.post("/images-to-pdf")
async def images_to_pdf(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
):
    """Combine one or more images into a single multi-page PDF."""
    background_tasks.add_task(cleanup_old_files)

    if not files:
        raise HTTPException(status_code=400, detail="At least one image file is required")
    if not Image:
        raise HTTPException(status_code=500, detail="Pillow library is required")

    file_id = str(uuid.uuid4())
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"
    temp_paths: List[Path] = []
    doc_main = fitz.open()

    try:
        for upload in files:
            fname = sanitize_filename(upload.filename or "image.png")
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            if ext not in IMAGE_FORMATS:
                raise HTTPException(status_code=400, detail=f"Unsupported image format: {fname}")

            raw_path = UPLOAD_DIR / f"temp_{uuid.uuid4()}.{ext}"
            temp_paths.append(raw_path)
            await save_upload_file(upload, raw_path)

            fd, norm_png = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            temp_paths.append(Path(norm_png))

            with Image.open(raw_path) as img:
                rgb = img.convert("RGB") if img.mode not in ("RGB", "L") else img
                rgb.save(norm_png, format="PNG")

            with fitz.open(norm_png) as img_doc:
                pdf_bytes = img_doc.convert_to_pdf()
            with fitz.open("pdf", pdf_bytes) as img_pdf:
                doc_main.insert_pdf(img_pdf)

        doc_main.save(output_path, deflate=True)
        _save_meta(file_id, "images_combined.pdf")

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "file_count": len(files),
                "page_count": len(doc_main),
                "converted_name": "images_combined.pdf",
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Images to PDF failed: {exc}") from exc
    finally:
        doc_main.close()
        for tmp in temp_paths:
            safe_remove(tmp)


@router.post("/split")
async def split_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    pages: str = Form("all"),
    mode: str = Form("range"),
):
    """Extract a page range into a PDF (`mode='range'`) or split every page into a ZIP (`mode='all'`)."""
    background_tasks.add_task(cleanup_old_files)

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    stem = Path(fname).stem
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path: Optional[Path] = None

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            total = len(doc)
            try:
                indices = parse_page_range(pages, total)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

            if mode.lower().strip() == "all":
                output_path = OUTPUT_DIR / f"converted_{file_id}.zip"
                converted_name = f"{stem}_split_pages.zip"
                with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                    for idx in indices:
                        single_doc = fitz.open()
                        try:
                            single_doc.insert_pdf(doc, from_page=idx, to_page=idx)
                            zf.writestr(f"{stem}_page_{idx + 1:03d}.pdf", single_doc.tobytes())
                        finally:
                            single_doc.close()
                out_fmt = "zip"
            else:
                output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"
                converted_name = f"{stem}_extracted.pdf"
                out_doc = fitz.open()
                try:
                    for idx in indices:
                        out_doc.insert_pdf(doc, from_page=idx, to_page=idx)
                    out_doc.save(output_path, garbage=3, deflate=True)
                finally:
                    out_doc.close()
                out_fmt = "pdf"
        finally:
            doc.close()

        _save_meta(file_id, converted_name)
        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "converted_format": out_fmt,
                "selected_pages": len(indices),
                "total_pages": total,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Split failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/compress")
async def compress_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    quality: str = Form("medium"),
):
    background_tasks.add_task(cleanup_old_files)

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"
    level = quality.lower().strip()

    try:
        original_size = await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            # For medium/low presets, recompress large embedded images via PyMuPDF if available
            if level in ("low", "medium") and hasattr(doc, "rewrite_images"):
                dpi_target = 96 if level == "low" else 144
                jpeg_quality = 55 if level == "low" else 75
                try:
                    doc.rewrite_images(
                        dpi_threshold=dpi_target + 20,
                        dpi_target=dpi_target,
                        quality=jpeg_quality,
                    )
                except Exception:
                    pass

            doc.save(
                output_path,
                garbage=4,
                deflate=True,
                clean=True,
                deflate_images=True,
                deflate_fonts=True,
            )
        finally:
            doc.close()

        compressed_size = os.path.getsize(output_path)
        savings = round(max(0.0, (1.0 - compressed_size / original_size) * 100.0), 1) if original_size else 0.0
        converted_name = f"{Path(fname).stem}_compressed.pdf"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "quality": level,
                "original_size": original_size,
                "converted_size": compressed_size,
                "savings_percent": savings,
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Compression failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/protect")
async def protect_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    password: str = Form(...),
):
    background_tasks.add_task(cleanup_old_files)

    if not password or not password.strip():
        raise HTTPException(status_code=400, detail="Password cannot be empty")

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            doc.save(
                output_path,
                encryption=fitz.PDF_ENCRYPT_AES_256,
                user_pw=password,
                owner_pw=password,
                permissions=fitz.PDF_PERM_ACCESSIBILITY | fitz.PDF_PERM_PRINT,
            )
        finally:
            doc.close()

        converted_name = f"{Path(fname).stem}_protected.pdf"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "encryption": "AES-256",
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Password protection failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/unlock")
async def unlock_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    password: str = Form(...),
):
    """Remove password protection from an encrypted PDF."""
    background_tasks.add_task(cleanup_old_files)

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path, password=password)
        try:
            doc.save(output_path, encryption=fitz.PDF_ENCRYPT_NONE)
        finally:
            doc.close()

        converted_name = f"{Path(fname).stem}_unlocked.pdf"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Unlock failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/rotate")
async def rotate_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    angle: int = Form(90),
    pages: str = Form("all"),
):
    """Rotate selected or all pages in a PDF by 90, 180, or 270 degrees."""
    background_tasks.add_task(cleanup_old_files)

    if angle not in (90, 180, 270, -90):
        raise HTTPException(status_code=400, detail="Angle must be 90, 180, or 270 degrees")

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            try:
                indices = parse_page_range(pages, len(doc))
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

            for idx in indices:
                page = doc[idx]
                page.set_rotation((page.rotation + angle) % 360)

            doc.save(output_path, garbage=3, deflate=True)
            total_pages = len(doc)
        finally:
            doc.close()

        converted_name = f"{Path(fname).stem}_rotated.pdf"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "angle": angle,
                "rotated_pages": len(indices),
                "total_pages": total_pages,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Rotation failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/watermark")
async def watermark_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    text: str = Form("CONFIDENTIAL"),
    opacity: float = Form(0.25),
    font_size: int = Form(44),
):
    """Stamp a centered diagonal text watermark across every PDF page."""
    background_tasks.add_task(cleanup_old_files)

    clean_text = (text or "").strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Watermark text cannot be empty")

    clamped_opacity = max(0.05, min(1.0, float(opacity)))
    clamped_size = max(12, min(120, int(font_size)))

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            for page in doc:
                rect = page.rect
                box = fitz.Rect(
                    rect.width * 0.1,
                    rect.height * 0.35,
                    rect.width * 0.9,
                    rect.height * 0.65,
                )
                page.insert_textbox(
                    box,
                    clean_text,
                    fontsize=clamped_size,
                    fontname="helv",
                    color=(0.45, 0.45, 0.45),
                    align=fitz.TEXT_ALIGN_CENTER,
                    fill_opacity=clamped_opacity,
                    overlay=True,
                )
            doc.save(output_path, garbage=3, deflate=True)
            total_pages = len(doc)
        finally:
            doc.close()

        converted_name = f"{Path(fname).stem}_watermarked.pdf"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "watermark_text": clean_text,
                "page_count": total_pages,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Watermark failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/ocr")
async def ocr_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Extract text layer from PDF pages and provide downloadable TXT + inline preview."""
    background_tasks.add_task(cleanup_old_files)

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.txt"

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            page_count = len(doc)
            chunks: List[str] = []
            for idx, page in enumerate(doc, start=1):
                page_txt = page.get_text("text").strip()
                if page_txt:
                    chunks.append(f"=== Page {idx} ===\n{page_txt}")
            full_text = "\n\n".join(chunks)
        finally:
            doc.close()

        has_text = bool(full_text.strip())
        if not has_text:
            full_text = (
                "No selectable text layer found in this PDF. "
                "The document appears to contain scanned images only."
            )

        output_path.write_text(full_text, encoding="utf-8")
        converted_name = f"{Path(fname).stem}_extracted.txt"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "text_preview": full_text[:12000],
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "page_count": page_count,
                "char_count": len(full_text) if has_text else 0,
                "has_text_layer": has_text,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Text extraction failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/inspect")
async def inspect_pdf(
    file: UploadFile = File(...),
    max_previews: int = Form(6),
):
    """Inspect a PDF and return page count, metadata, encryption state, and page thumbnails."""
    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"

    try:
        size = await save_upload_file(file, input_path)
        try:
            doc = fitz.open(input_path)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid PDF file: {exc}") from exc

        try:
            is_encrypted = bool(doc.is_encrypted)
            page_count = len(doc)
            meta = doc.metadata or {}
            thumbnails: List[Dict[str, Any]] = []

            if not is_encrypted:
                preview_limit = max(1, min(12, int(max_previews)))
                for idx in range(min(page_count, preview_limit)):
                    page = doc[idx]
                    pix = page.get_pixmap(matrix=fitz.Matrix(0.35, 0.35), alpha=False)
                    b64 = base64.b64encode(pix.tobytes("png")).decode("ascii")
                    thumbnails.append(
                        {
                            "page": idx + 1,
                            "width": round(page.rect.width, 1),
                            "height": round(page.rect.height, 1),
                            "thumbnail": f"data:image/png;base64,{b64}",
                        }
                    )

            return {
                "success": True,
                "filename": fname,
                "file_size": size,
                "page_count": page_count,
                "is_encrypted": is_encrypted,
                "metadata": {
                    "title": meta.get("title") or "",
                    "author": meta.get("author") or "",
                    "subject": meta.get("subject") or "",
                    "creator": meta.get("creator") or "",
                    "producer": meta.get("producer") or "",
                },
                "thumbnails": thumbnails,
            }
        finally:
            doc.close()
    finally:
        safe_remove(input_path)


@router.post("/page-numbers")
async def add_page_numbers(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    format_style: str = Form("Page {n} of {total}"),
    start_number: int = Form(1),
    font_size: int = Form(10),
):
    """Stamp formatted page numbers across all pages of a PDF."""
    background_tasks.add_task(cleanup_old_files)

    file_id = str(uuid.uuid4())
    fname = sanitize_filename(file.filename or "document.pdf")
    input_path = UPLOAD_DIR / f"temp_{file_id}.pdf"
    output_path = OUTPUT_DIR / f"converted_{file_id}.pdf"
    clamped_size = max(7, min(28, int(font_size)))
    pos = position.lower().strip()

    try:
        await save_upload_file(file, input_path)
        doc = _open_pdf(input_path)
        try:
            total = len(doc)
            for idx, page in enumerate(doc):
                num = start_number + idx
                total_display = start_number + total - 1
                label = (
                    format_style.replace("{n}", str(num))
                    .replace("{total}", str(total_display))
                )
                rect = page.rect
                margin_x = 36
                if "top" in pos:
                    box = fitz.Rect(margin_x, 16, rect.width - margin_x, 40)
                else:
                    box = fitz.Rect(margin_x, rect.height - 38, rect.width - margin_x, rect.height - 14)

                if "left" in pos:
                    align = fitz.TEXT_ALIGN_LEFT
                elif "right" in pos:
                    align = fitz.TEXT_ALIGN_RIGHT
                else:
                    align = fitz.TEXT_ALIGN_CENTER

                page.insert_textbox(
                    box,
                    label,
                    fontsize=clamped_size,
                    fontname="helv",
                    color=(0.25, 0.25, 0.25),
                    align=align,
                    overlay=True,
                )
            doc.save(output_path, garbage=3, deflate=True)
        finally:
            doc.close()

        converted_name = f"{Path(fname).stem}_numbered.pdf"
        _save_meta(file_id, converted_name)

        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                "original_name": fname,
                "converted_name": converted_name,
                "page_count": total,
                "position": pos,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"Adding page numbers failed: {exc}") from exc
    finally:
        safe_remove(input_path)


@router.post("/video-to-mp3")
async def video_to_mp3(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    video_url: Optional[str] = Form(None),
    bitrate: str = Form("192k"),
):
    """Convert an uploaded video/audio file or a public video URL into an MP3 file."""
    background_tasks.add_task(cleanup_old_files)

    has_file = file is not None and bool(file.filename)
    clean_url = (video_url or "").strip()

    if not has_file and not clean_url:
        raise HTTPException(
            status_code=400,
            detail="Provide either a video/audio file or a video URL",
        )

    file_id = str(uuid.uuid4())
    output_path = OUTPUT_DIR / f"converted_{file_id}.mp3"
    input_path: Optional[Path] = None

    try:
        if has_file and file is not None:
            fname = sanitize_filename(file.filename or "media.mp4")
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            if ext not in MEDIA_TO_MP3_FORMATS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported media format '.{ext}'. Supported: {', '.join(sorted(MEDIA_TO_MP3_FORMATS))}",
                )
            input_path = UPLOAD_DIR / f"temp_{file_id}.{ext}"
            await save_upload_file(file, input_path)
            await asyncio.to_thread(convert_media_file_to_mp3, str(input_path), str(output_path), bitrate)
            converted_name = f"{Path(fname).stem}.mp3"
            source_label = ext.upper()
            extra_meta: Dict[str, Any] = {"original_name": fname}
        else:
            try:
                url_meta = await asyncio.to_thread(convert_url_to_mp3, clean_url, str(output_path), bitrate)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            title = sanitize_filename(url_meta.get("title") or "audio")
            converted_name = f"{Path(title).stem or 'audio'}.mp3"
            source_label = "URL"
            extra_meta = {
                "source_url": clean_url,
                "title": url_meta.get("title"),
                "duration": url_meta.get("duration"),
            }

        _save_meta(file_id, converted_name)
        return {
            "success": True,
            "file_id": file_id,
            "download_url": f"/api/v1/download/{file_id}",
            "metadata": {
                **extra_meta,
                "converted_name": converted_name,
                "converted_format": "mp3",
                "source": source_label,
                "bitrate": bitrate,
                "converted_size": os.path.getsize(output_path),
            },
        }
    except HTTPException:
        safe_remove(output_path)
        raise
    except Exception as exc:
        safe_remove(output_path)
        raise HTTPException(status_code=500, detail=f"MP3 conversion failed: {exc}") from exc
    finally:
        safe_remove(input_path)
