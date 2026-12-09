"""High-fidelity document-to-PDF conversion via native Office COM, LibreOffice, and Chromium."""

from __future__ import annotations

import gc
import logging
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_COM_LOCK = threading.Lock()


def _find_soffice() -> Optional[str]:
    """Locate LibreOffice soffice executable if installed."""
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found

    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/usr/bin/soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _find_chromium_binary() -> Optional[str]:
    """Locate Edge or Chrome binary for high-fidelity HTML -> PDF rendering."""
    for name in ("msedge", "google-chrome", "chromium", "chrome"):
        found = shutil.which(name)
        if found:
            return found

    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _run_office_com_worker(input_path: str, output_path: str, src: str) -> bool:
    import pythoncom
    import win32com.client

    abs_in = os.path.abspath(input_path)
    abs_out = os.path.abspath(output_path)

    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    app = None
    doc = None
    try:
        if src in ("docx", "doc", "rtf", "odt"):
            app = win32com.client.DispatchEx("Word.Application")
            app.Visible = False
            app.DisplayAlerts = 0
            doc = app.Documents.Open(
                abs_in,
                ConfirmConversions=False,
                ReadOnly=True,
                AddToRecentFiles=False,
            )
            try:
                doc.Repaginate()
            except Exception:
                pass
            doc.ExportAsFixedFormat(
                OutputFileName=abs_out,
                ExportFormat=17,
                OpenAfterExport=False,
                OptimizeFor=0,
                CreateBookmarks=1,
                DocStructureTags=True,
                BitmapMissingFonts=True,
                UseISO19005_1=False,
            )
            return os.path.isfile(abs_out) and os.path.getsize(abs_out) > 0

        if src in ("xlsx", "xls"):
            app = win32com.client.DispatchEx("Excel.Application")
            app.Visible = False
            app.DisplayAlerts = False
            doc = app.Workbooks.Open(
                abs_in,
                UpdateLinks=0,
                ReadOnly=True,
                IgnoreReadOnlyRecommended=True,
            )
            for sheet in doc.Worksheets:
                try:
                    sheet.PageSetup.Zoom = False
                    sheet.PageSetup.FitToPagesWide = 1
                    sheet.PageSetup.FitToPagesTall = False
                except Exception:
                    pass
            doc.ExportAsFixedFormat(0, abs_out)
            return os.path.isfile(abs_out) and os.path.getsize(abs_out) > 0

        if src in ("pptx", "ppt"):
            app = win32com.client.DispatchEx("PowerPoint.Application")
            app.DisplayAlerts = 1
            doc = app.Presentations.Open(
                abs_in,
                ReadOnly=True,
                Untitled=False,
                WithWindow=False,
            )
            doc.SaveAs(abs_out, 32)
            return os.path.isfile(abs_out) and os.path.getsize(abs_out) > 0

        return False
    except Exception as exc:
        logger.warning("Microsoft Office COM conversion failed for %s: %s", src, exc)
        return False
    finally:
        try:
            if doc is not None:
                if src in ("docx", "doc", "rtf", "odt", "xlsx", "xls"):
                    doc.Close(SaveChanges=False)
                else:
                    doc.Close()
        except Exception:
            pass
        doc = None
        try:
            if app is not None:
                app.Quit()
        except Exception:
            pass
        app = None
        gc.collect()
        try:
            pythoncom.PumpWaitingMessages()
        except Exception:
            pass
        pythoncom.CoUninitialize()


def convert_via_office_com(input_path: str, output_path: str, source_ext: str) -> bool:
    """
    Convert Word, Excel, or PowerPoint files to PDF using installed Microsoft Office COM
    on a dedicated fresh STA thread.
    """
    if os.name != "nt":
        return False

    try:
        import pythoncom  # noqa: F401
        import win32com.client  # noqa: F401
    except ImportError:
        return False

    src = source_ext.lower().strip()
    result_holder = [False]

    def _runner() -> None:
        result_holder[0] = _run_office_com_worker(input_path, output_path, src)

    with _COM_LOCK:
        thread = threading.Thread(target=_runner, daemon=True)
        thread.start()
        thread.join(timeout=120)
        return result_holder[0]


def convert_via_libreoffice(input_path: str, output_path: str, timeout: int = 90) -> bool:
    """Convert office/document files to PDF via LibreOffice headless."""
    soffice = _find_soffice()
    if not soffice:
        return False

    abs_in = Path(input_path).resolve()
    abs_out = Path(output_path).resolve()

    with tempfile.TemporaryDirectory(prefix="lo_profile_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        profile_uri = (tmp_path / "profile").as_uri()
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            soffice,
            "--headless",
            "--norestore",
            "--nolockcheck",
            f"-env:UserInstallation={profile_uri}",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out_dir),
            str(abs_in),
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            generated = out_dir / f"{abs_in.stem}.pdf"
            if proc.returncode == 0 and generated.is_file() and generated.stat().st_size > 0:
                shutil.move(str(generated), str(abs_out))
                return True
            logger.warning("LibreOffice conversion failed (%s): %s", proc.returncode, proc.stderr)
            return False
        except Exception as exc:
            logger.warning("LibreOffice subprocess error: %s", exc)
            return False


def convert_html_via_browser(html_content: str, output_path: str, timeout: int = 45) -> bool:
    """Render HTML to PDF using headless Edge/Chrome for full CSS/SVG fidelity."""
    browser = _find_chromium_binary()
    if not browser:
        return False

    abs_out = Path(output_path).resolve()
    with tempfile.TemporaryDirectory(prefix="html_pdf_") as tmp_dir:
        html_file = Path(tmp_dir) / "input.html"
        html_file.write_text(html_content, encoding="utf-8")
        user_data_dir = Path(tmp_dir) / "profile"

        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            f"--user-data-dir={user_data_dir}",
            f"--print-to-pdf={abs_out}",
            html_file.as_uri(),
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            if abs_out.is_file() and abs_out.stat().st_size > 0:
                return True
            logger.warning("Headless browser PDF failed (%s): %s", proc.returncode, proc.stderr)
            return False
        except Exception as exc:
            logger.warning("Headless browser PDF error: %s", exc)
            return False
