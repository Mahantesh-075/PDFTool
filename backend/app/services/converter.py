"""Core document and image conversion engine for PDFtool."""

from __future__ import annotations

import asyncio
import csv
import io
import logging
import os
import tempfile
import traceback
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

from app.config import IMAGE_FORMATS, is_supported_conversion
from app.services.cleanup import safe_remove
from app.services.media_converter import MEDIA_TO_MP3_FORMATS, convert_media_file_to_mp3
from app.services.office_converter import (
    convert_html_via_browser,
    convert_via_libreoffice,
    convert_via_office_com,
)
from app.services.pdf_utils import markdown_to_html, parse_page_range

logger = logging.getLogger(__name__)

# --- Optional External Library Imports ---
try:
    import fitz
except ImportError:
    fitz = None

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill
except ImportError:
    openpyxl = None

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    from docx.table import Table as DocxTable
    from docx.text.paragraph import Paragraph as DocxParagraph
except ImportError:
    Document = None

try:
    from pptx import Presentation
except ImportError:
    Presentation = None

try:
    from pdf2docx import Converter as PDFConverter
except ImportError:
    PDFConverter = None

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4, landscape, letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import (
        Image as RLImage,
        PageBreak,
        Paragraph,
        Preformatted,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
except ImportError:
    colors = None
    SimpleDocTemplate = None
    rl_canvas = None

_FONTS_REGISTERED = False
_BASE_FONT = "Helvetica"
_BOLD_FONT = "Helvetica-Bold"
_ITALIC_FONT = "Helvetica-Oblique"
_BOLD_ITALIC_FONT = "Helvetica-BoldOblique"
_FONT_FAMILY_MAP: Dict[str, str] = {}

_SUBSCRIPT_MAP = str.maketrans(
    {
        "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
        "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
        "₊": "+", "₋": "-", "₌": "=", "₍": "(", "₎": ")",
        "ₐ": "a", "ₑ": "e", "ₕ": "h", "ᵢ": "i", "ⱼ": "j",
        "ₖ": "k", "ₗ": "l", "ₘ": "m", "ₙ": "n", "ₒ": "o",
        "ₚ": "p", "ᵣ": "r", "ₛ": "s", "ₜ": "t", "ᵤ": "u",
        "ᵥ": "v", "ₓ": "x",
    }
)
_SUPERSCRIPT_MAP = str.maketrans(
    {
        "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
        "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
        "⁺": "+", "⁻": "-", "⁼": "=", "⁽": "(", "⁾": ")",
        "ⁿ": "n", "ⁱ": "i",
    }
)


def _ensure_unicode_fonts() -> Tuple[str, str, str, str]:
    """Register Unicode-capable TrueType font families for ReportLab fallback rendering."""
    global _FONTS_REGISTERED, _BASE_FONT, _BOLD_FONT, _ITALIC_FONT, _BOLD_ITALIC_FONT
    if _FONTS_REGISTERED:
        return _BASE_FONT, _BOLD_FONT, _ITALIC_FONT, _BOLD_ITALIC_FONT

    _FONTS_REGISTERED = True
    font_families = [
        # (regular, bold, italic, bold_italic, name_prefix, aliases)
        (
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\segoeuii.ttf",
            r"C:\Windows\Fonts\segoeuiz.ttf",
            "PDFToolSegoe",
            ["segoe ui", "segoe"],
        ),
        (
            r"C:\Windows\Fonts\calibri.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            r"C:\Windows\Fonts\calibrii.ttf",
            r"C:\Windows\Fonts\calibriz.ttf",
            "PDFToolCalibri",
            ["calibri", "calibri light"],
        ),
        (
            r"C:\Windows\Fonts\times.ttf",
            r"C:\Windows\Fonts\timesbd.ttf",
            r"C:\Windows\Fonts\timesi.ttf",
            r"C:\Windows\Fonts\timesbi.ttf",
            "PDFToolTimes",
            ["times new roman", "times", "serif"],
        ),
        (
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\ariali.ttf",
            r"C:\Windows\Fonts\arialbi.ttf",
            "PDFToolArial",
            ["arial", "helvetica", "sans-serif"],
        ),
        (
            r"C:\Windows\Fonts\cambriab.ttf",
            r"C:\Windows\Fonts\cambriab.ttf",
            r"C:\Windows\Fonts\cambriai.ttf",
            r"C:\Windows\Fonts\cambriaz.ttf",
            "PDFToolCambria",
            ["cambria", "cambria math"],
        ),
        (
            r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\consolab.ttf",
            r"C:\Windows\Fonts\consolai.ttf",
            r"C:\Windows\Fonts\consolaz.ttf",
            "PDFToolConsolas",
            ["consolas", "courier new", "monospace"],
        ),
        (
            r"C:\Windows\Fonts\georgia.ttf",
            r"C:\Windows\Fonts\georgiab.ttf",
            r"C:\Windows\Fonts\georgiai.ttf",
            r"C:\Windows\Fonts\georgiaz.ttf",
            "PDFToolGeorgia",
            ["georgia"],
        ),
        (
            r"C:\Windows\Fonts\verdana.ttf",
            r"C:\Windows\Fonts\verdanab.ttf",
            r"C:\Windows\Fonts\verdanai.ttf",
            r"C:\Windows\Fonts\verdanaz.ttf",
            "PDFToolVerdana",
            ["verdana"],
        ),
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
            "PDFToolDejaVu",
            ["dejavu sans", "calibri", "arial", "segoe ui"],
        ),
        (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf",
            "PDFToolLiberation",
            ["liberation sans", "arial"],
        ),
    ]

    first_registered = False
    for reg, bold, ital, bi, prefix, aliases in font_families:
        if os.path.isfile(reg):
            try:
                pdfmetrics.registerFont(TTFont(prefix, reg))
                b_name = f"{prefix}-Bold" if os.path.isfile(bold) else prefix
                i_name = f"{prefix}-Italic" if os.path.isfile(ital) else prefix
                bi_name = f"{prefix}-BoldItalic" if os.path.isfile(bi) else b_name
                if os.path.isfile(bold):
                    pdfmetrics.registerFont(TTFont(b_name, bold))
                if os.path.isfile(ital):
                    pdfmetrics.registerFont(TTFont(i_name, ital))
                if os.path.isfile(bi):
                    pdfmetrics.registerFont(TTFont(bi_name, bi))
                pdfmetrics.registerFontFamily(
                    prefix,
                    normal=prefix,
                    bold=b_name,
                    italic=i_name,
                    boldItalic=bi_name,
                )
                for alias in aliases:
                    _FONT_FAMILY_MAP.setdefault(alias, prefix)
                if not first_registered:
                    _BASE_FONT, _BOLD_FONT, _ITALIC_FONT, _BOLD_ITALIC_FONT = (
                        prefix,
                        b_name,
                        i_name,
                        bi_name,
                    )
                    first_registered = True
            except Exception as exc:
                logger.warning("Could not register font %s: %s", reg, exc)

    return _BASE_FONT, _BOLD_FONT, _ITALIC_FONT, _BOLD_ITALIC_FONT


def _resolve_font_family(font_name: Optional[str]) -> str:
    base_font, _, _, _ = _ensure_unicode_fonts()
    if not font_name:
        return base_font
    return _FONT_FAMILY_MAP.get(font_name.strip().lower(), base_font)


def _format_unicode_markup(text: str) -> str:
    """Escape text for ReportLab Paragraph and convert Unicode sub/superscripts into tags."""
    out_parts: List[str] = []
    for ch in text:
        if ch in _SUBSCRIPT_MAP:
            out_parts.append(f"<sub>{xml_escape(ch.translate(_SUBSCRIPT_MAP))}</sub>")
        elif ch in _SUPERSCRIPT_MAP:
            out_parts.append(f"<sup>{xml_escape(ch.translate(_SUPERSCRIPT_MAP))}</sup>")
        else:
            out_parts.append(xml_escape(ch))
    return "".join(out_parts).replace("\n", "<br/>")


def _render_html_to_pdf(html_content: str, output_path: str) -> None:
    """Render HTML/CSS to PDF using headless browser first, with PyMuPDF Story fallback."""
    if convert_html_via_browser(html_content, output_path):
        return

    if not fitz:
        raise RuntimeError("PyMuPDF (fitz) library is not installed")

    mediabox = fitz.paper_rect("letter")
    where = mediabox + (36, 36, -36, -36)
    story = fitz.Story(html=html_content)
    writer = fitz.DocumentWriter(output_path)
    try:
        more = True
        while more:
            device = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(device, None)
            writer.end_page()
    finally:
        writer.close()


def _build_pdf_table(
    rows: List[List[str]],
    doc_width: float,
    header_row: bool = True,
    col_widths: Optional[List[float]] = None,
    cell_bgs: Optional[Dict[Tuple[int, int], str]] = None,
    font_name: Optional[str] = None,
) -> Optional[Table]:
    """Create a wrapped, styled ReportLab Table from string rows using Unicode fonts."""
    if not rows:
        return None

    max_cols = max((len(r) for r in rows), default=0)
    if max_cols == 0:
        return None

    base_font, bold_font, _, _ = _ensure_unicode_fonts()
    resolved_font = font_name or base_font
    styles = getSampleStyleSheet()
    cell_style = ParagraphStyle(
        "CellBody",
        parent=styles["Normal"],
        fontName=resolved_font,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1e293b"),
    )
    header_style = ParagraphStyle(
        "CellHeader",
        parent=cell_style,
        fontName=bold_font,
        textColor=colors.white if not cell_bgs else colors.HexColor("#0f172a"),
    )

    if col_widths and len(col_widths) == max_cols and sum(col_widths) > 0:
        total_w = sum(col_widths)
        scale = min(1.0, doc_width / total_w) if total_w > doc_width else 1.0
        final_widths = [max(24.0, w * scale) for w in col_widths]
    else:
        final_widths = [doc_width / max_cols] * max_cols

    formatted_rows = []
    for row_idx, row in enumerate(rows):
        padded = list(row) + [""] * (max_cols - len(row))
        style = header_style if (header_row and row_idx == 0 and not cell_bgs) else cell_style
        formatted_rows.append(
            [Paragraph(_format_unicode_markup(str(cell or "")), style) for cell in padded]
        )

    table = Table(
        formatted_rows,
        colWidths=final_widths,
        repeatRows=1 if (header_row and len(formatted_rows) > 1) else 0,
    )
    table_style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if cell_bgs:
        for (r_idx, c_idx), hex_color in cell_bgs.items():
            try:
                table_style.append(("BACKGROUND", (c_idx, r_idx), (c_idx, r_idx), colors.HexColor(hex_color)))
            except Exception:
                pass
    elif header_row:
        table_style.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    else:
        table_style.append(
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")])
        )

    table.setStyle(TableStyle(table_style))
    return table


def _docx_paragraph_to_markup(
    para: DocxParagraph,
    default_font_name: Optional[str] = None,
) -> str:
    """Preserve font family, size, color, bold, italic, underline, and sub/superscript runs."""
    parts: List[str] = []
    for run in para.runs:
        txt = run.text
        if not txt:
            continue
        markup = _format_unicode_markup(txt)
        if run.font and run.font.subscript:
            markup = f"<sub>{markup}</sub>"
        elif run.font and run.font.superscript:
            markup = f"<sup>{markup}</sup>"
        if run.bold:
            markup = f"<b>{markup}</b>"
        if run.italic:
            markup = f"<i>{markup}</i>"
        if run.underline:
            markup = f"<u>{markup}</u>"

        font_attrs: List[str] = []
        run_font = run.font.name if run.font and run.font.name else default_font_name
        if run_font:
            font_attrs.append(f'name="{_resolve_font_family(run_font)}"')
        if run.font and run.font.size:
            font_attrs.append(f'size="{max(6.0, round(run.font.size.pt, 1))}"')
        if run.font and run.font.color and run.font.color.rgb:
            font_attrs.append(f'color="#{run.font.color.rgb}"')
        if font_attrs:
            markup = f"<font {' '.join(font_attrs)}>{markup}</font>"

        parts.append(markup)

    if parts:
        return "".join(parts)
    return _format_unicode_markup(para.text)


def _extract_header_footer_template(section: Any, kind: str) -> str:
    """Extract header or footer text from a python-docx section, preserving PAGE/NUMPAGES tokens."""
    part = getattr(section, kind, None)
    if not part or getattr(part, "is_linked_to_previous", False):
        return ""
    texts: List[str] = []
    for para in part.paragraphs:
        instr_nodes = para._element.xpath(".//*[local-name()='instrText' or local-name()='fldSimple']")
        has_page = any("PAGE" in (n.text or "") and "NUMPAGES" not in (n.text or "") for n in instr_nodes)
        has_numpages = any("NUMPAGES" in (n.text or "") for n in instr_nodes)
        for n in instr_nodes:
            instr_attr = n.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}instr") or ""
            if "NUMPAGES" in instr_attr:
                has_numpages = True
            elif "PAGE" in instr_attr:
                has_page = True
        raw = para.text.strip()
        if has_page and has_numpages and not raw:
            raw = "Page {PAGE} of {NUMPAGES}"
        elif has_page and not raw:
            raw = "{PAGE}"
        elif has_page and "{PAGE}" not in raw:
            raw = f"{raw}  { '{PAGE}' }".strip()
        if raw:
            texts.append(raw)
    return " | ".join(texts)


def _make_numbered_canvas_cls(header_tpl: str, footer_tpl: str, font_name: str, left_m: float, right_m: float):
    """Build a two-pass ReportLab Canvas class that renders DOCX headers, footers, and page numbers."""

    class _DocxNumberedCanvas(rl_canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states: List[Dict[str, Any]] = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total_pages = len(self._saved_page_states)
            for idx, state in enumerate(self._saved_page_states, start=1):
                self.__dict__.update(state)
                self._draw_header_footer(idx, total_pages)
                super().showPage()
            super().save()

        def _draw_header_footer(self, page_num: int, total_pages: int) -> None:
            page_w, page_h = self._pagesize
            self.saveState()
            self.setFont(font_name, 8.5)
            self.setFillColor(colors.HexColor("#475569"))
            if header_tpl:
                rendered_h = header_tpl.replace("{PAGE}", str(page_num)).replace("{NUMPAGES}", str(total_pages))
                self.drawCentredString(page_w / 2.0, page_h - 28, rendered_h)
            if footer_tpl:
                rendered_f = footer_tpl.replace("{PAGE}", str(page_num)).replace("{NUMPAGES}", str(total_pages))
                self.drawCentredString(page_w / 2.0, 24, rendered_f)
            self.restoreState()

    return _DocxNumberedCanvas


def _extract_paragraph_images(
    para: DocxParagraph,
    doc_file: Document,
    max_width: float,
    temp_images: List[str],
) -> List[Any]:
    """Extract embedded images referenced inside a DOCX paragraph in-place."""
    flowables: List[Any] = []
    if not Image:
        return flowables

    blips = para._element.xpath(".//*[local-name()='blip']")
    for blip in blips:
        r_id = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        if not r_id or r_id not in doc_file.part.related_parts:
            continue
        try:
            image_part = doc_file.part.related_parts[r_id]
            img_bytes = image_part.blob
            with Image.open(io.BytesIO(img_bytes)) as pil_img:
                w_px, h_px = pil_img.size
                fd, tmp_path = tempfile.mkstemp(suffix=".png")
                os.close(fd)
                temp_images.append(tmp_path)
                pil_img.convert("RGBA").save(tmp_path, format="PNG")

            draw_w = min(max_width, max(120.0, w_px * 0.75))
            draw_h = draw_w * (h_px / max(1, w_px))
            flowables.append(Spacer(1, 6))
            flowables.append(RLImage(tmp_path, width=draw_w, height=draw_h))
            flowables.append(Spacer(1, 6))
        except Exception as exc:
            logger.debug("Skipping inline DOCX image %s: %s", r_id, exc)
    return flowables


def _convert_docx_to_pdf_fallback(input_path: str, output_path: str) -> None:
    """Inline-order, Unicode-safe fallback DOCX -> PDF renderer preserving fonts, margins, headers & page numbers."""
    if not Document or not SimpleDocTemplate:
        raise RuntimeError("python-docx or reportlab library is not installed")

    base_font, bold_font, _, _ = _ensure_unicode_fonts()
    doc_file = Document(input_path)

    # Preserve document page size, margins, and headers/footers from first section
    section = doc_file.sections[0] if doc_file.sections else None
    page_size = (
        (section.page_width.pt, section.page_height.pt)
        if section and section.page_width and section.page_height
        else letter
    )
    left_m = section.left_margin.pt if section and section.left_margin else 0.75 * inch
    right_m = section.right_margin.pt if section and section.right_margin else 0.75 * inch
    top_m = section.top_margin.pt if section and section.top_margin else 0.75 * inch
    bottom_m = section.bottom_margin.pt if section and section.bottom_margin else 0.75 * inch

    header_tpl = _extract_header_footer_template(section, "header") if section else ""
    footer_tpl = _extract_header_footer_template(section, "footer") if section else ""

    normal_font_name = None
    try:
        normal_style = doc_file.styles["Normal"]
        if normal_style and normal_style.font and normal_style.font.name:
            normal_font_name = normal_style.font.name
    except Exception:
        pass
    doc_base_font = _resolve_font_family(normal_font_name) if normal_font_name else base_font

    pdf = SimpleDocTemplate(
        output_path,
        pagesize=page_size,
        leftMargin=left_m,
        rightMargin=right_m,
        topMargin=top_m,
        bottomMargin=bottom_m,
    )
    styles = getSampleStyleSheet()
    story: List[Any] = []
    temp_images: List[str] = []

    align_map = {
        WD_ALIGN_PARAGRAPH.CENTER: TA_CENTER,
        WD_ALIGN_PARAGRAPH.RIGHT: TA_RIGHT,
        WD_ALIGN_PARAGRAPH.JUSTIFY: TA_JUSTIFY,
        WD_ALIGN_PARAGRAPH.LEFT: TA_LEFT,
    }

    try:
        # Walk body children in exact XML order so tables & images remain inline!
        for idx, child in enumerate(doc_file.element.body.iterchildren()):
            if isinstance(child, CT_P):
                para = DocxParagraph(child, doc_file)
                story.extend(_extract_paragraph_images(para, doc_file, pdf.width, temp_images))
                raw_text = para.text.strip()
                if not raw_text:
                    story.append(Spacer(1, 6))
                    continue

                style_name = (para.style.name or "").lower() if para.style else ""
                alignment = align_map.get(para.alignment, TA_LEFT)
                is_h1 = "heading 1" in style_name or style_name == "title"
                is_h2 = "heading" in style_name and not is_h1

                pf = para.paragraph_format
                style_font = (
                    para.style.font.name
                    if para.style and para.style.font and para.style.font.name
                    else normal_font_name
                )
                resolved_p_font = _resolve_font_family(style_font) if style_font else (bold_font if (is_h1 or is_h2) else doc_base_font)
                font_size = 15 if is_h1 else (12.5 if is_h2 else 10.5)
                if para.style and para.style.font and para.style.font.size:
                    font_size = para.style.font.size.pt

                p_style = ParagraphStyle(
                    f"DocxP_{idx}",
                    parent=styles["Normal"],
                    fontName=resolved_p_font,
                    fontSize=font_size,
                    leading=font_size * 1.38,
                    spaceBefore=pf.space_before.pt if pf.space_before else (10 if is_h1 else (7 if is_h2 else 0)),
                    spaceAfter=pf.space_after.pt if pf.space_after else 6,
                    leftIndent=pf.left_indent.pt if pf.left_indent else 0,
                    rightIndent=pf.right_indent.pt if pf.right_indent else 0,
                    firstLineIndent=pf.first_line_indent.pt if pf.first_line_indent else 0,
                    alignment=alignment,
                )
                story.append(Paragraph(_docx_paragraph_to_markup(para, default_font_name=style_font), p_style))

            elif isinstance(child, CT_Tbl):
                tbl = DocxTable(child, doc_file)
                rows = [[cell.text.strip() for cell in row.cells] for row in tbl.rows]
                col_widths = [col.width.pt if col.width else 0 for col in tbl.columns]
                cell_bgs: Dict[Tuple[int, int], str] = {}
                for r_i, row in enumerate(tbl.rows):
                    for c_i, cell in enumerate(row.cells):
                        shd = cell._tc.xpath(".//*[local-name()='shd']")
                        if shd:
                            fill = shd[0].get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill")
                            if fill and fill.lower() not in ("auto", "clear"):
                                cell_bgs[(r_i, c_i)] = f"#{fill}"

                rl_table = _build_pdf_table(
                    rows,
                    doc_width=pdf.width,
                    header_row=True,
                    col_widths=col_widths,
                    cell_bgs=cell_bgs or None,
                    font_name=doc_base_font,
                )
                if rl_table:
                    story.append(Spacer(1, 8))
                    story.append(rl_table)
                    story.append(Spacer(1, 10))

        if not story:
            fallback_style = ParagraphStyle("EmptyDoc", parent=styles["Normal"], fontName=doc_base_font)
            story.append(Paragraph("(Empty document)", fallback_style))

        if (header_tpl or footer_tpl) and rl_canvas:
            canvas_cls = _make_numbered_canvas_cls(header_tpl, footer_tpl, doc_base_font, left_m, right_m)
            pdf.build(story, canvasmaker=canvas_cls)
        else:
            pdf.build(story)
    finally:
        for tmp in temp_images:
            safe_remove(tmp)


def _convert_docx_to_pdf(input_path: str, output_path: str, source_ext: str = "docx") -> None:
    if convert_via_office_com(input_path, output_path, source_ext):
        return
    if convert_via_libreoffice(input_path, output_path):
        return
    if source_ext != "docx":
        raise RuntimeError(
            f"High-fidelity {source_ext.upper()} to PDF requires Microsoft Word or LibreOffice."
        )
    _convert_docx_to_pdf_fallback(input_path, output_path)


def _convert_rows_to_pdf(
    sheets: List[Tuple[str, List[List[str]]]],
    output_path: str,
    title_prefix: str = "",
) -> None:
    if not SimpleDocTemplate:
        raise RuntimeError("reportlab library is not installed")

    _, bold_font, _, _ = _ensure_unicode_fonts()
    max_cols = max(
        (max((len(r) for r in rows), default=1) for _, rows in sheets),
        default=1,
    )
    pagesize = landscape(A4) if max_cols > 5 else letter
    pdf = SimpleDocTemplate(
        output_path,
        pagesize=pagesize,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    heading_style = ParagraphStyle(
        "SheetHeading",
        parent=styles["Heading2"],
        fontName=bold_font,
        fontSize=13,
        spaceAfter=8,
    )
    story: List[Any] = []

    for idx, (sheet_name, rows) in enumerate(sheets):
        if idx > 0:
            story.append(PageBreak())
        heading_text = f"{title_prefix}{sheet_name}" if title_prefix else sheet_name
        story.append(Paragraph(_format_unicode_markup(heading_text), heading_style))
        cleaned_rows = [r for r in rows if any(str(c or "").strip() for c in r)]
        if cleaned_rows:
            table = _build_pdf_table(cleaned_rows, doc_width=pdf.width, header_row=True)
            if table:
                story.append(table)
        else:
            story.append(Paragraph("(Empty sheet)", styles["Normal"]))

    if not story:
        story.append(Paragraph("(Empty workbook)", styles["Normal"]))

    pdf.build(story)


def _convert_xlsx_to_pdf(input_path: str, output_path: str, source_ext: str = "xlsx") -> None:
    if convert_via_office_com(input_path, output_path, source_ext):
        return
    if convert_via_libreoffice(input_path, output_path):
        return
    if source_ext != "xlsx":
        raise RuntimeError(
            f"High-fidelity {source_ext.upper()} to PDF requires Microsoft Excel or LibreOffice."
        )
    if not openpyxl:
        raise RuntimeError("openpyxl library is not installed")

    wb = openpyxl.load_workbook(input_path, data_only=True)
    try:
        sheets: List[Tuple[str, List[List[str]]]] = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = [
                ["" if cell is None else str(cell) for cell in row]
                for row in ws.iter_rows(values_only=True)
            ]
            sheets.append((sheet_name, rows))
    finally:
        wb.close()

    _convert_rows_to_pdf(sheets, output_path, title_prefix="Sheet: ")


def _convert_csv_to_pdf(input_path: str, output_path: str) -> None:
    with open(input_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        rows = list(csv.reader(f))
    _convert_rows_to_pdf([(Path(input_path).stem, rows)], output_path)


def _convert_pptx_to_pdf(input_path: str, output_path: str, source_ext: str = "pptx") -> None:
    if convert_via_office_com(input_path, output_path, source_ext):
        return
    if convert_via_libreoffice(input_path, output_path):
        return
    if source_ext != "pptx":
        raise RuntimeError(
            f"High-fidelity {source_ext.upper()} to PDF requires Microsoft PowerPoint or LibreOffice."
        )
    if not Presentation or not SimpleDocTemplate:
        raise RuntimeError("python-pptx or reportlab library is not installed")

    base_font, bold_font, _, _ = _ensure_unicode_fonts()
    prs = Presentation(input_path)
    pdf = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    slide_title_style = ParagraphStyle(
        "SlideHeading",
        parent=styles["Heading1"],
        fontName=bold_font,
        fontSize=15,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=10,
    )
    body_style = ParagraphStyle(
        "SlideBody",
        parent=styles["Normal"],
        fontName=base_font,
        fontSize=11,
        leading=16,
        spaceAfter=6,
    )
    story: List[Any] = []

    slides = list(prs.slides)
    for idx, slide in enumerate(slides):
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(f"Slide {idx + 1}", slide_title_style))

        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False) and shape.text_frame:
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        story.append(Paragraph(_format_unicode_markup(text), body_style))
            if getattr(shape, "has_table", False) and shape.table:
                rows = [
                    [cell.text.strip() for cell in row.cells]
                    for row in shape.table.rows
                ]
                table = _build_pdf_table(rows, doc_width=pdf.width, header_row=True)
                if table:
                    story.append(Spacer(1, 6))
                    story.append(table)
                    story.append(Spacer(1, 8))

    if not story:
        story.append(Paragraph("(Empty presentation)", body_style))

    pdf.build(story)


def _convert_txt_to_pdf(input_path: str, output_path: str) -> None:
    if not SimpleDocTemplate:
        raise RuntimeError("reportlab library is not installed")

    base_font, _, _, _ = _ensure_unicode_fonts()
    with open(input_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    pdf = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "TxtBody",
        parent=styles["Normal"],
        fontName=base_font,
        fontSize=10,
        leading=14,
        spaceAfter=4,
    )
    story: List[Any] = []
    for line in content.splitlines():
        if not line.strip():
            story.append(Spacer(1, 8))
        else:
            story.append(Paragraph(_format_unicode_markup(line).replace("  ", "&nbsp;&nbsp;"), body_style))

    if not story:
        story.append(Preformatted("", body_style))

    pdf.build(story)


def _convert_pdf_to_xlsx(input_path: str, output_path: str) -> None:
    if not fitz or not openpyxl:
        raise RuntimeError("PyMuPDF or openpyxl library is not installed")

    wb = openpyxl.Workbook()
    default_ws = wb.active
    added_sheets = 0

    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    with fitz.open(input_path) as doc_pdf:
        for page_idx, page in enumerate(doc_pdf):
            tables_found = []
            if hasattr(page, "find_tables"):
                finder = page.find_tables()
                tables_found = list(getattr(finder, "tables", []) or [])

            if tables_found:
                for t_idx, tbl in enumerate(tables_found):
                    ws = wb.create_sheet(title=f"P{page_idx + 1}_Table{t_idx + 1}"[:31])
                    added_sheets += 1
                    extracted = tbl.extract() or []
                    for r_idx, row in enumerate(extracted, start=1):
                        cleaned = [("" if c is None else str(c).strip()) for c in row]
                        ws.append(cleaned)
                        if r_idx == 1:
                            for col_idx in range(1, len(cleaned) + 1):
                                cell = ws.cell(row=1, column=col_idx)
                                cell.fill = header_fill
                                cell.font = header_font
            else:
                lines = [ln.strip() for ln in page.get_text("text").splitlines() if ln.strip()]
                if lines:
                    ws = wb.create_sheet(title=f"Page_{page_idx + 1}"[:31])
                    added_sheets += 1
                    for line in lines:
                        cols = [c.strip() for c in line.split("  ") if c.strip()]
                        ws.append(cols if len(cols) > 1 else [line])

    if added_sheets == 0:
        default_ws.title = "Extracted"
        default_ws.append(["No extractable tables or text found in PDF."])
    else:
        wb.remove(default_ws)

    wb.save(output_path)


def _convert_pdf_to_pptx(input_path: str, output_path: str) -> None:
    if not Presentation or not fitz:
        raise RuntimeError("python-pptx or PyMuPDF library is not installed")

    prs = Presentation()
    temp_files: List[str] = []
    try:
        with fitz.open(input_path) as doc_pdf:
            if len(doc_pdf) > 0:
                first_rect = doc_pdf[0].rect
                if first_rect.width > 0 and first_rect.height > 0:
                    slide_w = 10 * 914400
                    slide_h = int(slide_w * (first_rect.height / first_rect.width))
                    prs.slide_width = slide_w
                    prs.slide_height = slide_h

            for page_num in range(len(doc_pdf)):
                page = doc_pdf.load_page(page_num)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                fd, temp_img = tempfile.mkstemp(suffix=f"_p{page_num}.png")
                os.close(fd)
                temp_files.append(temp_img)
                pix.save(temp_img)

                slide = prs.slides.add_slide(prs.slide_layouts[6])
                slide.shapes.add_picture(
                    temp_img,
                    0,
                    0,
                    width=prs.slide_width,
                    height=prs.slide_height,
                )
        prs.save(output_path)
    finally:
        for tmp in temp_files:
            safe_remove(tmp)


def _convert_pdf_to_images(
    input_path: str,
    output_path: str,
    target_format: str,
    dpi: int = 150,
    pages_spec: Optional[str] = None,
) -> Dict[str, Any]:
    if not fitz:
        raise RuntimeError("PyMuPDF library is not installed")

    clamped_dpi = max(72, min(300, int(dpi)))
    zoom = clamped_dpi / 72.0

    with fitz.open(input_path) as doc_pdf:
        total_pages = len(doc_pdf)
        if total_pages == 0:
            return {"success": False, "error": "PDF has no pages"}

        try:
            selected_indices = parse_page_range(pages_spec, total_pages)
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

        if len(selected_indices) == 1:
            page = doc_pdf.load_page(selected_indices[0])
            if target_format == "svg":
                svg_content = page.get_svg_image()
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(svg_content)
            else:
                pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
                if target_format == "webp":
                    if not Image:
                        raise RuntimeError("Pillow is required for WebP output")
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    img.save(output_path, format="WEBP", quality=90)
                else:
                    pix.save(output_path)
            return {
                "success": True,
                "output_path": output_path,
                "output_format": target_format,
                "page_count": 1,
            }

        zip_path = str(Path(output_path).with_suffix(".zip"))
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for page_idx in selected_indices:
                page = doc_pdf.load_page(page_idx)
                member_name = f"page_{page_idx + 1:03d}.{target_format}"
                if target_format == "svg":
                    zf.writestr(member_name, page.get_svg_image().encode("utf-8"))
                else:
                    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
                    if target_format == "webp":
                        if not Image:
                            raise RuntimeError("Pillow is required for WebP output")
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        buf_fd, tmp_file = tempfile.mkstemp(suffix=".webp")
                        os.close(buf_fd)
                        try:
                            img.save(tmp_file, format="WEBP", quality=90)
                            zf.write(tmp_file, arcname=member_name)
                        finally:
                            safe_remove(tmp_file)
                    else:
                        ext = ".jpg" if target_format == "jpeg" else f".{target_format}"
                        buf_fd, tmp_file = tempfile.mkstemp(suffix=ext)
                        os.close(buf_fd)
                        try:
                            pix.save(tmp_file)
                            zf.write(tmp_file, arcname=member_name)
                        finally:
                            safe_remove(tmp_file)

        return {
            "success": True,
            "output_path": zip_path,
            "output_format": "zip",
            "page_count": len(selected_indices),
        }


def _convert_image_to_pdf(input_path: str, output_path: str) -> None:
    if not fitz or not Image:
        raise RuntimeError("PyMuPDF and Pillow are required for Image to PDF conversion")

    fd, tmp_png = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        with Image.open(input_path) as img:
            rgb_img = img.convert("RGB") if img.mode not in ("RGB", "L") else img
            rgb_img.save(tmp_png, format="PNG")

        doc_new = fitz.open()
        try:
            with fitz.open(tmp_png) as img_doc:
                pdf_bytes = img_doc.convert_to_pdf()
            with fitz.open("pdf", pdf_bytes) as img_pdf:
                doc_new.insert_pdf(img_pdf)
            doc_new.save(output_path)
        finally:
            doc_new.close()
    finally:
        safe_remove(tmp_png)


def _convert_image_to_image(
    input_path: str,
    output_path: str,
    target_format: str,
    quality: int = 90,
) -> None:
    if not Image:
        raise RuntimeError("Pillow library is not installed")

    clamped_quality = max(10, min(100, int(quality)))
    pil_format = "JPEG" if target_format in ("jpg", "jpeg") else target_format.upper()

    with Image.open(input_path) as img:
        if target_format in ("jpg", "jpeg", "bmp") and img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            if img.mode in ("RGBA", "LA"):
                background.paste(img, mask=img.split()[-1])
                img = background
            else:
                img = img.convert("RGB")
        elif target_format in ("jpg", "jpeg") and img.mode != "RGB":
            img = img.convert("RGB")

        save_kwargs: Dict[str, Any] = {}
        if pil_format in ("JPEG", "WEBP"):
            save_kwargs["quality"] = clamped_quality
        img.save(output_path, format=pil_format, **save_kwargs)


def _convert_file_sync(
    input_path: str,
    output_path: str,
    src: str,
    tgt: str,
    opts: Dict[str, Any],
) -> Dict[str, Any]:
    """Synchronous conversion dispatcher executed inside a worker thread."""
    # --- PDF to DOCX ---
    if src == "pdf" and tgt == "docx":
        if not PDFConverter:
            return {"success": False, "error": "pdf2docx library is not installed"}
        cv = PDFConverter(input_path)
        try:
            cv.convert(output_path, start=0, end=None, multi_processing=False)
        finally:
            cv.close()

    # --- Word/Rich Text (DOCX/DOC/RTF/ODT) to PDF ---
    elif src in ("docx", "doc", "rtf", "odt") and tgt == "pdf":
        _convert_docx_to_pdf(input_path, output_path, source_ext=src)

    # --- PDF to PPTX ---
    elif src == "pdf" and tgt == "pptx":
        _convert_pdf_to_pptx(input_path, output_path)

    # --- PowerPoint (PPTX/PPT) to PDF ---
    elif src in ("pptx", "ppt") and tgt == "pdf":
        _convert_pptx_to_pdf(input_path, output_path, source_ext=src)

    # --- PDF to XLSX ---
    elif src == "pdf" and tgt == "xlsx":
        _convert_pdf_to_xlsx(input_path, output_path)

    # --- Excel (XLSX/XLS) to PDF ---
    elif src in ("xlsx", "xls") and tgt == "pdf":
        _convert_xlsx_to_pdf(input_path, output_path, source_ext=src)

    # --- CSV to PDF ---
    elif src == "csv" and tgt == "pdf":
        _convert_csv_to_pdf(input_path, output_path)

    # --- CSV <-> XLSX ---
    elif src == "csv" and tgt == "xlsx":
        if not openpyxl:
            return {"success": False, "error": "openpyxl library is not installed"}
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = Path(input_path).stem[:31]
        with open(input_path, "r", encoding="utf-8", errors="replace", newline="") as f:
            for row in csv.reader(f):
                ws.append(row)
        wb.save(output_path)

    elif src == "xlsx" and tgt == "csv":
        if not openpyxl:
            return {"success": False, "error": "openpyxl library is not installed"}
        wb = openpyxl.load_workbook(input_path, data_only=True)
        try:
            ws = wb.active
            with open(output_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                for row in ws.iter_rows(values_only=True):
                    writer.writerow(["" if v is None else v for v in row])
        finally:
            wb.close()

    # --- PDF to HTML / TXT ---
    elif src == "pdf" and tgt in ("html", "txt"):
        if not fitz:
            return {"success": False, "error": "PyMuPDF library is not installed"}
        with fitz.open(input_path) as doc_pdf:
            if len(doc_pdf) == 0:
                return {"success": False, "error": "PDF has no pages"}
            if tgt == "html":
                body_parts = [page.get_text("html") for page in doc_pdf]
                content = (
                    "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
                    "<title>Converted PDF</title></head><body>"
                    + "\n<hr/>\n".join(body_parts)
                    + "</body></html>"
                )
            else:
                parts = [
                    f"--- Page {i + 1} ---\n{page.get_text('text')}"
                    for i, page in enumerate(doc_pdf)
                ]
                content = "\n".join(parts)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

    # --- PDF to Image (PNG/JPG/JPEG/WEBP/SVG) ---
    elif src == "pdf" and tgt in ("png", "jpg", "jpeg", "webp", "svg"):
        dpi = int(opts.get("dpi") or 150)
        pages_spec = opts.get("pages")
        return _convert_pdf_to_images(input_path, output_path, tgt, dpi=dpi, pages_spec=pages_spec)

    # --- HTML to PDF ---
    elif src == "html" and tgt == "pdf":
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            html_text = f.read()
        _render_html_to_pdf(html_text, output_path)

    # --- Markdown to HTML / PDF ---
    elif src == "md" and tgt in ("html", "pdf"):
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            md_text = f.read()
        rendered_html = markdown_to_html(md_text, title=Path(input_path).stem)
        if tgt == "html":
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(rendered_html)
        else:
            _render_html_to_pdf(rendered_html, output_path)

    # --- TXT to PDF ---
    elif src == "txt" and tgt == "pdf":
        _convert_txt_to_pdf(input_path, output_path)

    # --- IMAGE to PDF ---
    elif src in IMAGE_FORMATS and tgt == "pdf":
        _convert_image_to_pdf(input_path, output_path)

    # --- IMAGE to IMAGE ---
    elif src in IMAGE_FORMATS and tgt in IMAGE_FORMATS:
        quality = int(opts.get("quality") or 90)
        _convert_image_to_image(input_path, output_path, tgt, quality=quality)

    # --- VIDEO / AUDIO to MP3 ---
    elif src in MEDIA_TO_MP3_FORMATS and tgt == "mp3":
        bitrate = str(opts.get("bitrate") or "192k")
        convert_media_file_to_mp3(input_path, output_path, bitrate=bitrate)

    else:
        return {"success": False, "error": f"Unsupported conversion pathway: {src} -> {tgt}"}

    return {
        "success": True,
        "output_path": output_path,
        "output_format": tgt,
    }


async def convert_file(
    input_path: str,
    output_path: str,
    source_format: str,
    target_format: str,
    options: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Main conversion engine delegating to format-specific converters in a worker thread.
    Returns dict with 'success', 'output_path', 'output_format', and optional 'error'.
    """
    opts = options or {}
    src = source_format.lower().strip()
    tgt = target_format.lower().strip()

    if not is_supported_conversion(src, tgt):
        return {"success": False, "error": f"Unsupported conversion pathway: {src} -> {tgt}"}

    try:
        return await asyncio.to_thread(_convert_file_sync, input_path, output_path, src, tgt, opts)
    except Exception as exc:
        error_msg = f"Conversion error ({source_format} to {target_format}): {exc}"
        logger.error(error_msg)
        traceback.print_exc()
        return {"success": False, "error": error_msg}
