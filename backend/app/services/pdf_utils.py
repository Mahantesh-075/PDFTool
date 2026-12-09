"""Shared upload, validation, page-range, and HTML/Markdown helpers."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import List, Optional

from fastapi import HTTPException, UploadFile

from app.config import MAX_FILE_SIZE_BYTES, MAX_FILE_SIZE_MB, UUID_PATTERN
from app.services.cleanup import safe_remove

CHUNK_SIZE = 1024 * 1024  # 1 MB


def validate_file_id(file_id: str) -> str:
    """Validate that a file_id is a canonical UUID to prevent path traversal."""
    if not UUID_PATTERN.match(file_id or ""):
        raise HTTPException(status_code=400, detail="Invalid file identifier")
    return file_id


async def save_upload_file(
    upload: UploadFile,
    dest_path: Path,
    max_bytes: int = MAX_FILE_SIZE_BYTES,
) -> int:
    """Stream an uploaded file to disk while enforcing non-empty and max-size limits."""
    total_size = 0
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(dest_path, "wb") as out:
            while True:
                chunk = await upload.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE_MB} MB",
                    )
                out.write(chunk)
    except HTTPException:
        safe_remove(dest_path)
        raise
    except Exception as exc:
        safe_remove(dest_path)
        raise HTTPException(status_code=500, detail=f"Failed to store upload: {exc}") from exc
    finally:
        await upload.seek(0)

    if total_size == 0:
        safe_remove(dest_path)
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    return total_size


def parse_page_range(pages_spec: Optional[str], total_pages: int) -> List[int]:
    """Parse 1-based page specification (e.g. '1-3, 5') into sorted 0-based indices."""
    if total_pages <= 0:
        raise ValueError("Document has no pages")

    spec = (pages_spec or "all").strip().lower()
    if not spec or spec == "all":
        return list(range(total_pages))

    selected: set[int] = set()
    for part in spec.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            bounds = token.split("-", 1)
            if len(bounds) != 2 or not bounds[0].strip().isdigit() or not bounds[1].strip().isdigit():
                raise ValueError(f"Invalid page range '{token}'")
            start = int(bounds[0].strip())
            end = int(bounds[1].strip())
            if start < 1 or end > total_pages or start > end:
                raise ValueError(f"Page range '{token}' out of bounds (1-{total_pages})")
            selected.update(range(start - 1, end))
        else:
            if not token.isdigit():
                raise ValueError(f"Invalid page number '{token}'")
            page_num = int(token)
            if page_num < 1 or page_num > total_pages:
                raise ValueError(f"Page {page_num} out of bounds (1-{total_pages})")
            selected.add(page_num - 1)

    if not selected:
        raise ValueError("No pages selected")

    return sorted(selected)


def _format_inline_markdown(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<a href="\2">\1</a>',
        escaped,
    )
    return escaped


def markdown_to_html(md_text: str, title: str = "Document") -> str:
    """Convert Markdown text into a clean standalone HTML5 document."""
    lines = md_text.splitlines()
    blocks: List[str] = []
    in_code = False
    code_lines: List[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            blocks.append("</ul>")
            in_list = False

    for raw_line in lines:
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            close_list()
            if in_code:
                blocks.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_lines.append(raw_line)
            continue

        if not stripped:
            close_list()
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading_match:
            close_list()
            level = len(heading_match.group(1))
            blocks.append(f"<h{level}>{_format_inline_markdown(heading_match.group(2))}</h{level}>")
            continue

        if stripped.startswith(("- ", "* ")):
            if not in_list:
                blocks.append("<ul>")
                in_list = True
            blocks.append(f"<li>{_format_inline_markdown(stripped[2:].strip())}</li>")
            continue

        if stripped.startswith("> "):
            close_list()
            blocks.append(f"<blockquote>{_format_inline_markdown(stripped[2:].strip())}</blockquote>")
            continue

        if stripped in ("---", "***"):
            close_list()
            blocks.append("<hr />")
            continue

        close_list()
        blocks.append(f"<p>{_format_inline_markdown(stripped)}</p>")

    close_list()
    if in_code and code_lines:
        blocks.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")

    body = "\n".join(blocks)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(title)}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; color: #1e293b; max-width: 820px; margin: 24px auto; padding: 0 16px; }}
    h1, h2, h3, h4 {{ color: #0f172a; margin-top: 1.25em; margin-bottom: 0.4em; }}
    h1 {{ border-bottom: 1px solid #e2e8f0; padding-bottom: 0.25em; }}
    p {{ margin: 0.6em 0; }}
    code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-family: monospace; font-size: 0.9em; }}
    pre {{ background: #0f172a; color: #f8fafc; padding: 12px 16px; border-radius: 6px; overflow-x: auto; }}
    pre code {{ background: transparent; color: inherit; padding: 0; }}
    blockquote {{ border-left: 3px solid #3b82f6; margin: 0.8em 0; padding: 0.2em 1em; color: #475569; }}
    ul {{ padding-left: 1.4em; }}
    hr {{ border: none; border-top: 1px solid #cbd5e1; margin: 1.2em 0; }}
  </style>
</head>
<body>
{body}
</body>
</html>"""
