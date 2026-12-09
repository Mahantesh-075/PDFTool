"""Comprehensive integration and security tests for PDFtool FastAPI backend."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import fitz
import openpyxl
import pytest
from docx import Document
from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation
from pptx.util import Inches

from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """TestClient isolated to temporary upload/output directories."""
    uploads = tmp_path / "uploads"
    outputs = tmp_path / "outputs"
    uploads.mkdir()
    outputs.mkdir()

    import app.config as cfg
    import app.routers.convert as r_conv
    import app.routers.features as r_feat
    import app.services.cleanup as s_clean

    for mod in (cfg, r_conv, r_feat, s_clean):
        if hasattr(mod, "UPLOAD_DIR"):
            monkeypatch.setattr(mod, "UPLOAD_DIR", uploads)
        if hasattr(mod, "OUTPUT_DIR"):
            monkeypatch.setattr(mod, "OUTPUT_DIR", outputs)

    with TestClient(app) as tc:
        yield tc


def _make_pdf_bytes(num_pages: int = 2, text_prefix: str = "Hello PDFtool") -> bytes:
    doc = fitz.open()
    for i in range(num_pages):
        page = doc.new_page()
        page.insert_text((72, 72), f"{text_prefix} — Page {i + 1}\nCol1  Col2\nValA  ValB")
    data = doc.tobytes()
    doc.close()
    return data


def _make_png_bytes(color: tuple[int, int, int] = (59, 130, 246)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (120, 80), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_docx_bytes() -> bytes:
    doc = Document()
    doc.add_heading("Sample Report", level=1)
    doc.add_paragraph("A long paragraph " * 15)
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "Key"
    tbl.cell(0, 1).text = "Value"
    tbl.cell(1, 0).text = "Status"
    tbl.cell(1, 1).text = "OK"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Metrics"
    ws.append(["Name", "Score", "Notes"])
    ws.append(["Alpha", 98, "Long descriptive cell content for wrapping test"])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def _make_pptx_bytes() -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Quarterly Update"
    slide.placeholders[1].text = "Point one with detailed explanation " * 6
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_health_and_formats(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["supported_pathways"] > 15

    fmt_res = client.get("/api/v1/formats")
    assert fmt_res.status_code == 200
    assert fmt_res.json()["count"] == data["supported_pathways"]


@pytest.mark.parametrize(
    "filename,content,target,expected_ext",
    [
        ("note.txt", b"Line one\n" + b"Long text " * 25, "pdf", "pdf"),
        ("page.html", b"<h1>Title</h1><p>Rendered HTML content</p>", "pdf", "pdf"),
        ("readme.md", b"# Heading\n\n- **Bold** item\n- `code`", "pdf", "pdf"),
        ("readme.md", b"# Heading\n\nHello world", "html", "html"),
        ("data.csv", b"Name,Age\nAlice,30\nBob,25\n", "xlsx", "xlsx"),
        ("data.csv", b"Name,Age\nAlice,30\nBob,25\n", "pdf", "pdf"),
    ],
)
def test_text_markup_and_csv_conversions(
    client: TestClient, filename: str, content: bytes, target: str, expected_ext: str
):
    res = client.post(
        "/api/v1/convert",
        files={"file": (filename, content, "application/octet-stream")},
        data={"target_format": target},
    )
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload["success"] is True
    assert payload["metadata"]["converted_format"] == expected_ext

    dl = client.get(payload["download_url"])
    assert dl.status_code == 200
    assert len(dl.content) > 0


def test_office_roundtrips_and_pdf_exports(client: TestClient):
    # DOCX -> PDF
    r_docx = client.post(
        "/api/v1/convert",
        files={"file": ("report.docx", _make_docx_bytes(), "application/octet-stream")},
        data={"target_format": "pdf"},
    )
    assert r_docx.status_code == 200, r_docx.text
    assert client.get(r_docx.json()["download_url"]).content.startswith(b"%PDF")

    # XLSX -> PDF & CSV
    xlsx_bytes = _make_xlsx_bytes()
    r_xlsx_pdf = client.post(
        "/api/v1/convert",
        files={"file": ("sheet.xlsx", xlsx_bytes, "application/octet-stream")},
        data={"target_format": "pdf"},
    )
    assert r_xlsx_pdf.status_code == 200, r_xlsx_pdf.text
    r_xlsx_csv = client.post(
        "/api/v1/convert",
        files={"file": ("sheet.xlsx", xlsx_bytes, "application/octet-stream")},
        data={"target_format": "csv"},
    )
    assert r_xlsx_csv.status_code == 200, r_xlsx_csv.text
    assert b"Alpha" in client.get(r_xlsx_csv.json()["download_url"]).content

    # PPTX -> PDF
    r_pptx = client.post(
        "/api/v1/convert",
        files={"file": ("deck.pptx", _make_pptx_bytes(), "application/octet-stream")},
        data={"target_format": "pdf"},
    )
    assert r_pptx.status_code == 200, r_pptx.text
    dl_pptx = client.get(r_pptx.json()["download_url"]).content
    with fitz.open("pdf", dl_pptx) as pdf_doc:
        assert len(pdf_doc) == 1  # No trailing blank page

    # PDF -> DOCX, XLSX, PPTX, TXT, HTML
    pdf_bytes = _make_pdf_bytes(num_pages=2)
    for tgt in ("docx", "xlsx", "pptx", "txt", "html"):
        res = client.post(
            "/api/v1/convert",
            files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
            data={"target_format": tgt},
        )
        assert res.status_code == 200, f"PDF->{tgt} failed: {res.text}"
        dl = client.get(res.json()["download_url"])
        assert dl.status_code == 200
        assert len(dl.content) > 0


def test_pdf_to_images_single_and_multipage_zip(client: TestClient):
    single_pdf = _make_pdf_bytes(num_pages=1)
    r_single = client.post(
        "/api/v1/convert",
        files={"file": ("one.pdf", single_pdf, "application/pdf")},
        data={"target_format": "png", "dpi": "120"},
    )
    assert r_single.status_code == 200
    assert r_single.json()["metadata"]["converted_format"] == "png"

    multi_pdf = _make_pdf_bytes(num_pages=3)
    r_multi = client.post(
        "/api/v1/convert",
        files={"file": ("multi.pdf", multi_pdf, "application/pdf")},
        data={"target_format": "png"},
    )
    assert r_multi.status_code == 200
    assert r_multi.json()["metadata"]["converted_format"] == "zip"
    dl = client.get(r_multi.json()["download_url"])
    with zipfile.ZipFile(io.BytesIO(dl.content)) as zf:
        assert len(zf.namelist()) == 3


def test_image_conversions_and_batch(client: TestClient):
    png = _make_png_bytes()
    r_img = client.post(
        "/api/v1/convert",
        files={"file": ("pic.png", png, "image/png")},
        data={"target_format": "webp", "quality": "80"},
    )
    assert r_img.status_code == 200
    assert r_img.json()["metadata"]["converted_format"] == "webp"

    r_pdf = client.post(
        "/api/v1/convert",
        files={"file": ("pic.png", png, "image/png")},
        data={"target_format": "pdf"},
    )
    assert r_pdf.status_code == 200

    r_batch = client.post(
        "/api/v1/convert/batch",
        files=[
            ("files", ("a.png", png, "image/png")),
            ("files", ("b.png", png, "image/png")),
        ],
        data={"target_format": "jpg"},
    )
    assert r_batch.status_code == 200
    results = r_batch.json()["results"]
    assert len(results) == 2
    assert all(item["success"] for item in results)


def test_power_features_workflow(client: TestClient):
    p1 = _make_pdf_bytes(num_pages=2, text_prefix="DocOne")
    p2 = _make_pdf_bytes(num_pages=1, text_prefix="DocTwo")

    # Merge
    r_merge = client.post(
        "/api/v1/merge",
        files=[("files", ("a.pdf", p1, "application/pdf")), ("files", ("b.pdf", p2, "application/pdf"))],
    )
    assert r_merge.status_code == 200
    assert r_merge.json()["metadata"]["page_count"] == 3
    merged_bytes = client.get(r_merge.json()["download_url"]).content

    # Split range
    r_split = client.post(
        "/api/v1/split",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
        data={"pages": "1,3", "mode": "range"},
    )
    assert r_split.status_code == 200
    assert r_split.json()["metadata"]["selected_pages"] == 2

    # Split all -> zip
    r_split_all = client.post(
        "/api/v1/split",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
        data={"pages": "all", "mode": "all"},
    )
    assert r_split_all.status_code == 200
    assert r_split_all.json()["metadata"]["converted_format"] == "zip"

    # Compress
    r_comp = client.post(
        "/api/v1/compress",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
        data={"quality": "medium"},
    )
    assert r_comp.status_code == 200
    assert "savings_percent" in r_comp.json()["metadata"]

    # Rotate
    r_rot = client.post(
        "/api/v1/rotate",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
        data={"angle": "90", "pages": "1-2"},
    )
    assert r_rot.status_code == 200
    assert r_rot.json()["metadata"]["rotated_pages"] == 2

    # Watermark
    r_wm = client.post(
        "/api/v1/watermark",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
        data={"text": "CONFIDENTIAL", "opacity": "0.3", "font_size": "40"},
    )
    assert r_wm.status_code == 200

    # Protect + Unlock
    r_prot = client.post(
        "/api/v1/protect",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
        data={"password": "secret123"},
    )
    assert r_prot.status_code == 200
    locked_bytes = client.get(r_prot.json()["download_url"]).content

    r_bad_unlock = client.post(
        "/api/v1/unlock",
        files={"file": ("locked.pdf", locked_bytes, "application/pdf")},
        data={"password": "wrong"},
    )
    assert r_bad_unlock.status_code == 400

    r_unlock = client.post(
        "/api/v1/unlock",
        files={"file": ("locked.pdf", locked_bytes, "application/pdf")},
        data={"password": "secret123"},
    )
    assert r_unlock.status_code == 200

    # OCR
    r_ocr = client.post(
        "/api/v1/ocr",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
    )
    assert r_ocr.status_code == 200
    assert "DocOne" in r_ocr.json()["text_preview"]

    # Inspect
    r_insp = client.post(
        "/api/v1/inspect",
        files={"file": ("merged.pdf", merged_bytes, "application/pdf")},
    )
    assert r_insp.status_code == 200
    assert r_insp.json()["page_count"] == 3
    assert len(r_insp.json()["thumbnails"]) == 3

    # Images -> PDF
    png = _make_png_bytes()
    r_i2p = client.post(
        "/api/v1/images-to-pdf",
        files=[("files", ("1.png", png, "image/png")), ("files", ("2.png", png, "image/png"))],
    )
    assert r_i2p.status_code == 200
    assert r_i2p.json()["metadata"]["page_count"] == 2


def test_security_and_validation_guards(client: TestClient):
    # Empty file -> 400
    r_empty = client.post(
        "/api/v1/convert",
        files={"file": ("empty.txt", b"", "text/plain")},
        data={"target_format": "pdf"},
    )
    assert r_empty.status_code == 400

    # Unsupported conversion -> 400
    r_bad = client.post(
        "/api/v1/convert",
        files={"file": ("x.txt", b"hi", "text/plain")},
        data={"target_format": "exe"},
    )
    assert r_bad.status_code == 400

    # Path traversal in download -> 400
    r_trav = client.get("/api/v1/download/not-a-uuid")
    assert r_trav.status_code == 400


def _make_rich_docx_bytes() -> bytes:
    """Create a DOCX with Unicode math symbols, inline image, inline table, and trailing text."""
    doc = Document()
    doc.add_heading("RADAR Obstacle Detection System", level=1)
    doc.add_paragraph("SECTION_BEFORE_TABLE: θ₀ + kΔθ, α = 0.5, σ_v = √2 · σ_r / ΔT, µ = 16.")

    # Embedded inline image
    img_buf = io.BytesIO(_make_png_bytes((30, 64, 175)))
    doc.add_picture(img_buf)

    # Inline table in the middle of the document
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "Component"
    tbl.cell(0, 1).text = "Role"
    tbl.cell(1, 0).text = "VL53L0X"
    tbl.cell(1, 1).text = "Primary range sensor"

    doc.add_paragraph("SECTION_AFTER_TABLE: Scan geometry and alert states.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_docx_to_pdf_preserves_inline_order_images_and_unicode(client: TestClient, tmp_path: Path):
    rich_docx = _make_rich_docx_bytes()

    # 1. Test full endpoint (uses native Microsoft Word COM when installed)
    res = client.post(
        "/api/v1/convert",
        files={"file": ("paper.docx", rich_docx, "application/octet-stream")},
        data={"target_format": "pdf"},
    )
    assert res.status_code == 200, res.text
    pdf_bytes = client.get(res.json()["download_url"]).content

    with fitz.open("pdf", pdf_bytes) as pdf_doc:
        full_text = "\n".join(page.get_text("text") for page in pdf_doc)
        total_images = sum(len(page.get_images()) for page in pdf_doc)

    assert "■" not in full_text
    assert "SECTION_BEFORE_TABLE" in full_text
    assert "VL53L0X" in full_text
    assert "SECTION_AFTER_TABLE" in full_text
    assert full_text.index("SECTION_BEFORE_TABLE") < full_text.index("VL53L0X") < full_text.index("SECTION_AFTER_TABLE")
    assert total_images >= 1

    # 2. Also test the Python fallback directly (ensures Linux/no-Office environments keep order & Unicode!)
    from app.services.converter import _convert_docx_to_pdf_fallback

    in_docx = tmp_path / "fallback.docx"
    out_pdf = tmp_path / "fallback.pdf"
    in_docx.write_bytes(rich_docx)
    _convert_docx_to_pdf_fallback(str(in_docx), str(out_pdf))

    with fitz.open(out_pdf) as fb_doc:
        fb_text = "\n".join(page.get_text("text") for page in fb_doc)
        fb_images = sum(len(page.get_images()) for page in fb_doc)

    assert "■" not in fb_text
    assert fb_text.index("SECTION_BEFORE_TABLE") < fb_text.index("VL53L0X") < fb_text.index("SECTION_AFTER_TABLE")
    assert fb_images >= 1


def test_docx_fallback_preserves_font_margins_and_page_numbers(tmp_path: Path):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt
    from app.services.converter import _convert_docx_to_pdf_fallback

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)

    # Add footer with PAGE and NUMPAGES XML fields
    footer_p = sec.footer.paragraphs[0]
    for instr in ("PAGE", "NUMPAGES"):
        r = footer_p.add_run()
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr_text = OxmlElement("w:instrText")
        instr_text.text = f" {instr} "
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        r._r.extend([fld_begin, instr_text, fld_end])

    p = doc.add_paragraph()
    run = p.add_run("Formatted Times New Roman text")
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)

    in_docx = tmp_path / "styled.docx"
    out_pdf = tmp_path / "styled.pdf"
    doc.save(in_docx)

    _convert_docx_to_pdf_fallback(str(in_docx), str(out_pdf))

    with fitz.open(out_pdf) as pdf_doc:
        page_text = pdf_doc[0].get_text("text")
        fonts = [f[3] for f in pdf_doc[0].get_fonts()]

    assert "Formatted Times New Roman text" in page_text
    assert "Page 1 of 1" in page_text
    assert any("Times" in name for name in fonts)


def test_pdf_page_numbers_endpoint(client: TestClient):
    pdf_bytes = _make_pdf_bytes(num_pages=2)
    res = client.post(
        "/api/v1/page-numbers",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={
            "position": "bottom-center",
            "format_style": "Page {n} of {total}",
            "start_number": "1",
            "font_size": "10",
        },
    )
    assert res.status_code == 200, res.text
    out_bytes = client.get(res.json()["download_url"]).content
    with fitz.open("pdf", out_bytes) as pdf_doc:
        assert "Page 1 of 2" in pdf_doc[0].get_text("text")
        assert "Page 2 of 2" in pdf_doc[1].get_text("text")


def test_video_to_mp3_and_ssrf_guard(client: TestClient, tmp_path: Path):
    import subprocess
    from app.services.media_converter import get_ffmpeg_binary

    ffmpeg = get_ffmpeg_binary()
    sample_mp4 = tmp_path / "sample.mp4"
    # Generate a tiny 0.5-second valid MP4 with synthetic audio + video
    proc = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.5",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=0.5",
            "-c:v", "mpeg4",
            "-c:a", "aac",
            str(sample_mp4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0 and sample_mp4.is_file(), proc.stderr

    mp4_bytes = sample_mp4.read_bytes()

    # 1. Power Toolkit /video-to-mp3
    res_tool = client.post(
        "/api/v1/video-to-mp3",
        files={"file": ("clip.mp4", mp4_bytes, "video/mp4")},
        data={"bitrate": "192k"},
    )
    assert res_tool.status_code == 200, res_tool.text
    assert res_tool.json()["metadata"]["converted_format"] == "mp3"
    mp3_bytes = client.get(res_tool.json()["download_url"]).content
    assert len(mp3_bytes) > 500
    assert mp3_bytes[:3] == b"ID3" or mp3_bytes[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")

    # 2. Standard /convert pathway mp4 -> mp3
    res_conv = client.post(
        "/api/v1/convert",
        files={"file": ("clip.mp4", mp4_bytes, "video/mp4")},
        data={"target_format": "mp3"},
    )
    assert res_conv.status_code == 200, res_conv.text
    assert res_conv.json()["metadata"]["converted_format"] == "mp3"

    # 3. SSRF protection on loopback/private URLs
    res_ssrf = client.post(
        "/api/v1/video-to-mp3",
        data={"video_url": "http://127.0.0.1:8000/secret.mp4"},
    )
    assert res_ssrf.status_code == 400
