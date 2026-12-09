<p align="center">
  <h1 align="center">PDF<span style="color:#888">tool</span> ◆</h1>
  <p align="center"><strong>Universal Document Converter &amp; PDF Toolkit — Fast, Free &amp; Open Source</strong></p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-19+-61DAFB?logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/Vite-8+-646CFF?logo=vite&logoColor=white" alt="Vite">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

---

## ✨ What is PDFtool?

**PDFtool** is a full-stack, web-based document conversion and PDF manipulation suite that transforms files across **25+ format pathways** — PDF, Word, Excel, PowerPoint, CSV, Markdown, HTML, Images, and Plain Text — from a sleek monochrome interface with dark &amp; light modes. No signup. No watermarks.

<p align="center">
  <img src="screen2.png" alt="PDFtool Home" width="800">
</p>

---

## 🚀 Features

### Core Conversions (25+ Pathways)

| From → To | Formats |
|-----------|---------|
| **PDF → Document** | DOCX, XLSX (table-aware), PPTX, TXT, HTML |
| **Document → PDF / Data** | DOCX → PDF, XLSX → PDF/CSV, CSV → PDF/XLSX, PPTX → PDF, TXT → PDF, HTML → PDF, MD → PDF/HTML |
| **PDF → Image** | PNG, JPG, WebP, SVG (custom DPI &amp; page range; multi-page packaged as ZIP) |
| **Image → PDF** | JPG, PNG, WebP, BMP, TIFF → PDF (single or multi-image combine) |
| **Image ↔ Image** | PNG ↔ JPG, PNG/JPG/WebP/BMP/TIFF conversions with quality control |

### PDF Power Toolkit (`/tools`)

| Tool | Endpoint | Description |
|------|----------|-------------|
| 🔗 **Merge PDFs** | `POST /api/v1/merge` | Combine &amp; reorder multiple PDFs into one document |
| ✂️ **Split / Extract** | `POST /api/v1/split` | Extract page ranges (`1-3, 5`) or split every page into a ZIP |
| 🗜️ **Compress PDF** | `POST /api/v1/compress` | Shrink file sizes with `low`, `medium`, or `high` presets &amp; savings report |
| 🔐 **Password Protect** | `POST /api/v1/protect` | AES-256 PDF encryption |
| 🔓 **Unlock PDF** | `POST /api/v1/unlock` | Decrypt a password-protected PDF |
| 🔄 **Rotate Pages** | `POST /api/v1/rotate` | Rotate all or selected pages by 90°, 180°, or 270° |
| 🏷️ **Add Watermark** | `POST /api/v1/watermark` | Stamp customizable transparent text watermarks across pages |
| 🔍 **Text / OCR Extract** | `POST /api/v1/ocr` | Extract text per page with instant inline preview, copy, &amp; TXT download |
| 🖼️ **Images → PDF** | `POST /api/v1/images-to-pdf` | Combine &amp; reorder multiple images into one multi-page PDF |
| 👁️ **PDF Inspector** | `POST /api/v1/inspect` | View page count, metadata, encryption state, and page thumbnails |
| #️⃣ **Add Page Numbers** | `POST /api/v1/page-numbers` | Stamp custom formatted page numbers across PDF pages |
| 🎵 **Video / Link → MP3** | `POST /api/v1/video-to-mp3` | Convert MP4/MKV/MOV/WebM/WAV files or public video links to MP3 |

### Workspace Features
- 📦 **Batch Conversion** — Convert up to 20 files at once
- 📜 **Conversion History** (`/history`) — Search, filter, and re-download recent outputs (`localStorage`)
- 🌗 **Dark / Light Theme** — Monochrome precision dark mode and crisp light mode
- 📡 **API Reference** (`/api-docs`) — Live backend health status &amp; Swagger docs at `/docs`

---

## 📦 Project Structure

```
PDFTool/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, lifespan cleanup, CORS, routers
│   │   ├── config.py            # Environment config, limits, pathway allowlist
│   │   ├── routers/
│   │   │   ├── convert.py       # /formats, /convert, /convert/batch, /download/{id}
│   │   │   ├── features.py      # /merge, /split, /compress, /protect, /unlock, /rotate, /watermark, /ocr, /inspect, /images-to-pdf
│   │   │   └── health.py        # /health
│   │   └── services/
│   │       ├── converter.py     # Core conversion engine (ReportLab Platypus, PyMuPDF Story, Pillow, pdf2docx)
│   │       ├── pdf_utils.py     # Upload validation, page range parser, Markdown->HTML
│   │       └── cleanup.py       # TTL-based temp & output file cleanup
│   ├── tests/
│   │   └── test_api.py          # Pytest integration & security tests
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Routing & theme persistence
│   │   ├── pages/               # Home, Converter, Tools, Features, History, ApiDocs
│   │   ├── components/          # Navbar, Footer, UploadZone
│   │   ├── services/api.js      # Axios API client
│   │   ├── utils/               # formats.js, helpers.js
│   │   └── styles/              # variables.css, index.css, animations.css
│   ├── vite.config.js
│   └── package.json
│
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

---

## ⚡ Quick Start

### 1. Start the Backend

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser (API docs at **http://localhost:8000/docs**).

---

## 🧪 Testing

```bash
# Backend integration & security tests
cd backend
pytest -v

# Frontend production build check
cd frontend
npm run build
```

---

## 📄 License

Licensed under the **MIT License** — see [LICENSE](LICENSE).
