/* ============================================================
   Format Definitions — PDFtool
   Master registry synchronized 1:1 with FastAPI backend
   ============================================================ */

export const FORMAT_CATEGORIES = {
  ALL: { id: 'ALL', label: 'All Pathways' },
  PDF_TO_DOCUMENT: { id: 'PDF_TO_DOCUMENT', label: 'PDF → Document' },
  DOCUMENT_TO_PDF: { id: 'DOCUMENT_TO_PDF', label: 'Document → PDF / Data' },
  PDF_TO_IMAGE: { id: 'PDF_TO_IMAGE', label: 'PDF → Image' },
  IMAGE_TO_PDF: { id: 'IMAGE_TO_PDF', label: 'Image → PDF' },
  IMAGE_TO_IMAGE: { id: 'IMAGE_TO_IMAGE', label: 'Image ↔ Image' },
  MEDIA_TO_AUDIO: { id: 'MEDIA_TO_AUDIO', label: 'Video / Audio → MP3' },
};

export const FORMATS = {
  pdf:  { id: 'pdf',  label: 'PDF',        ext: '.pdf',  mime: 'application/pdf' },
  docx: { id: 'docx', label: 'Word (DOCX)',ext: '.docx', mime: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' },
  doc:  { id: 'doc',  label: 'Word (DOC)', ext: '.doc',  mime: 'application/msword' },
  rtf:  { id: 'rtf',  label: 'RTF',        ext: '.rtf',  mime: 'application/rtf' },
  odt:  { id: 'odt',  label: 'ODT',        ext: '.odt',  mime: 'application/vnd.oasis.opendocument.text' },
  xlsx: { id: 'xlsx', label: 'Excel (XLSX)',ext: '.xlsx',mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
  xls:  { id: 'xls',  label: 'Excel (XLS)',ext: '.xls',  mime: 'application/vnd.ms-excel' },
  pptx: { id: 'pptx', label: 'PowerPoint (PPTX)', ext: '.pptx', mime: 'application/vnd.openxmlformats-officedocument.presentationml.presentation' },
  ppt:  { id: 'ppt',  label: 'PowerPoint (PPT)',  ext: '.ppt',  mime: 'application/vnd.ms-powerpoint' },
  txt:  { id: 'txt',  label: 'Text',     ext: '.txt',  mime: 'text/plain' },
  csv:  { id: 'csv',  label: 'CSV',      ext: '.csv',  mime: 'text/csv' },
  html: { id: 'html', label: 'HTML',     ext: '.html', mime: 'text/html' },
  md:   { id: 'md',   label: 'Markdown', ext: '.md',   mime: 'text/markdown' },
  jpg:  { id: 'jpg',  label: 'JPG',      ext: '.jpg',  mime: 'image/jpeg' },
  jpeg: { id: 'jpeg', label: 'JPEG',     ext: '.jpeg', mime: 'image/jpeg' },
  png:  { id: 'png',  label: 'PNG',      ext: '.png',  mime: 'image/png' },
  webp: { id: 'webp', label: 'WebP',     ext: '.webp', mime: 'image/webp' },
  bmp:  { id: 'bmp',  label: 'BMP',      ext: '.bmp',  mime: 'image/bmp' },
  tiff: { id: 'tiff', label: 'TIFF',     ext: '.tiff', mime: 'image/tiff' },
  svg:  { id: 'svg',  label: 'SVG',      ext: '.svg',  mime: 'image/svg+xml' },
  mp4:  { id: 'mp4',  label: 'MP4 Video',ext: '.mp4',  mime: 'video/mp4' },
  mkv:  { id: 'mkv',  label: 'MKV Video',ext: '.mkv',  mime: 'video/x-matroska' },
  mov:  { id: 'mov',  label: 'MOV Video',ext: '.mov',  mime: 'video/quicktime' },
  avi:  { id: 'avi',  label: 'AVI Video',ext: '.avi',  mime: 'video/x-msvideo' },
  webm: { id: 'webm', label: 'WebM Video',ext: '.webm',mime: 'video/webm' },
  wav:  { id: 'wav',  label: 'WAV Audio',ext: '.wav',  mime: 'audio/wav' },
  m4a:  { id: 'm4a',  label: 'M4A Audio',ext: '.m4a',  mime: 'audio/mp4' },
  mp3:  { id: 'mp3',  label: 'MP3 Audio',ext: '.mp3',  mime: 'audio/mpeg' },
};

export const CONVERSION_PATHWAYS = [
  // PDF -> Document
  { source: 'pdf', target: 'docx', title: 'PDF to Word',       category: 'PDF_TO_DOCUMENT', popular: true,  desc: 'Convert PDF documents into editable Word (.docx) files preserving layout and tables.' },
  { source: 'pdf', target: 'xlsx', title: 'PDF to Excel',      category: 'PDF_TO_DOCUMENT', popular: true,  desc: 'Detect tables and structured text inside PDFs and export cleanly to Excel (.xlsx).' },
  { source: 'pdf', target: 'pptx', title: 'PDF to PowerPoint', category: 'PDF_TO_DOCUMENT', popular: true,  desc: 'Turn PDF pages into high-resolution PowerPoint (.pptx) presentation slides.' },
  { source: 'pdf', target: 'txt',  title: 'PDF to Text',       category: 'PDF_TO_DOCUMENT', popular: true,  desc: 'Extract clean, page-delimited plain text from any PDF document.' },
  { source: 'pdf', target: 'html', title: 'PDF to HTML',       category: 'PDF_TO_DOCUMENT', popular: false, desc: 'Export PDF pages into structured HTML5 markup ready for web publishing.' },

  // Document -> PDF / Data
  { source: 'docx', target: 'pdf',  title: 'Word to PDF',       category: 'DOCUMENT_TO_PDF', popular: true,  desc: 'Convert Word (.docx) documents with equations, images, and inline tables at full fidelity.' },
  { source: 'doc',  target: 'pdf',  title: 'DOC to PDF',        category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert legacy Word (.doc) documents to PDF preserving original layout.' },
  { source: 'rtf',  target: 'pdf',  title: 'RTF to PDF',        category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert Rich Text (.rtf) documents to PDF.' },
  { source: 'odt',  target: 'pdf',  title: 'ODT to PDF',        category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert OpenDocument Text (.odt) files to PDF.' },
  { source: 'xlsx', target: 'pdf',  title: 'Excel to PDF',      category: 'DOCUMENT_TO_PDF', popular: true,  desc: 'Render multi-sheet Excel workbooks into cleanly formatted PDF tables.' },
  { source: 'xls',  target: 'pdf',  title: 'XLS to PDF',        category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert legacy Excel (.xls) spreadsheets to PDF.' },
  { source: 'pptx', target: 'pdf',  title: 'PowerPoint to PDF', category: 'DOCUMENT_TO_PDF', popular: true,  desc: 'Transform PPTX slide decks with exact slide styling and visuals into PDF.' },
  { source: 'ppt',  target: 'pdf',  title: 'PPT to PDF',        category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert legacy PowerPoint (.ppt) presentations to PDF.' },
  { source: 'txt',  target: 'pdf',  title: 'Text to PDF',       category: 'DOCUMENT_TO_PDF', popular: true,  desc: 'Format plain text files into wrapped, paginated PDF documents.' },
  { source: 'html', target: 'pdf',  title: 'HTML to PDF',       category: 'DOCUMENT_TO_PDF', popular: true,  desc: 'Render HTML and CSS directly into clean multi-page PDF documents.' },
  { source: 'md',   target: 'pdf',  title: 'Markdown to PDF',   category: 'DOCUMENT_TO_PDF', popular: true,  desc: 'Compile Markdown notes and code blocks into styled PDF documents.' },
  { source: 'md',   target: 'html', title: 'Markdown to HTML',  category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert Markdown files into standalone styled HTML5 web pages.' },
  { source: 'csv',  target: 'pdf',  title: 'CSV to PDF',        category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Turn raw CSV datasets into clean, legible PDF tables.' },
  { source: 'csv',  target: 'xlsx', title: 'CSV to Excel',      category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Convert CSV spreadsheets into native Excel (.xlsx) workbooks.' },
  { source: 'xlsx', target: 'csv',  title: 'Excel to CSV',      category: 'DOCUMENT_TO_PDF', popular: false, desc: 'Export Excel workbook sheets into lightweight CSV files.' },

  // PDF -> Image
  { source: 'pdf', target: 'png',  title: 'PDF to PNG',  category: 'PDF_TO_IMAGE', popular: true,  desc: 'Render PDF pages at custom DPI into PNG images (multi-page packaged as ZIP).' },
  { source: 'pdf', target: 'jpg',  title: 'PDF to JPG',  category: 'PDF_TO_IMAGE', popular: true,  desc: 'Export PDF pages into compressed JPG images (multi-page packaged as ZIP).' },
  { source: 'pdf', target: 'webp', title: 'PDF to WebP', category: 'PDF_TO_IMAGE', popular: false, desc: 'Render PDF pages into modern lightweight WebP images.' },
  { source: 'pdf', target: 'svg',  title: 'PDF to SVG',  category: 'PDF_TO_IMAGE', popular: false, desc: 'Extract crisp scalable vector graphics (SVG) from PDF pages.' },

  // Image -> PDF
  { source: 'jpg',  target: 'pdf', title: 'JPG to PDF',  category: 'IMAGE_TO_PDF', popular: true,  desc: 'Convert JPG photos into portable PDF pages.' },
  { source: 'png',  target: 'pdf', title: 'PNG to PDF',  category: 'IMAGE_TO_PDF', popular: true,  desc: 'Convert PNG graphics into portable PDF pages.' },
  { source: 'webp', target: 'pdf', title: 'WebP to PDF', category: 'IMAGE_TO_PDF', popular: false, desc: 'Convert WebP images directly into PDF documents.' },

  // Image <-> Image
  { source: 'png',  target: 'jpg',  title: 'PNG to JPG',  category: 'IMAGE_TO_IMAGE', popular: true,  desc: 'Convert PNG images into space-saving JPG files with quality control.' },
  { source: 'jpg',  target: 'png',  title: 'JPG to PNG',  category: 'IMAGE_TO_IMAGE', popular: true,  desc: 'Convert JPG photos into lossless PNG images.' },
  { source: 'png',  target: 'webp', title: 'PNG to WebP', category: 'IMAGE_TO_IMAGE', popular: false, desc: 'Optimize PNG graphics into modern WebP images.' },
  { source: 'jpg',  target: 'webp', title: 'JPG to WebP', category: 'IMAGE_TO_IMAGE', popular: false, desc: 'Convert JPG images into web-optimized WebP format.' },
  { source: 'webp', target: 'png',  title: 'WebP to PNG', category: 'IMAGE_TO_IMAGE', popular: false, desc: 'Convert WebP images back to universal PNG format.' },

  // Media -> MP3
  { source: 'mp4',  target: 'mp3',  title: 'MP4 to MP3',  category: 'MEDIA_TO_AUDIO', popular: true,  desc: 'Extract crisp MP3 audio tracks from MP4 video files.' },
  { source: 'mkv',  target: 'mp3',  title: 'MKV to MP3',  category: 'MEDIA_TO_AUDIO', popular: false, desc: 'Extract MP3 audio from MKV video containers.' },
  { source: 'mov',  target: 'mp3',  title: 'MOV to MP3',  category: 'MEDIA_TO_AUDIO', popular: false, desc: 'Convert QuickTime MOV recordings into MP3 audio.' },
  { source: 'webm', target: 'mp3',  title: 'WebM to MP3', category: 'MEDIA_TO_AUDIO', popular: false, desc: 'Convert WebM video/audio streams into MP3.' },
  { source: 'wav',  target: 'mp3',  title: 'WAV to MP3',  category: 'MEDIA_TO_AUDIO', popular: false, desc: 'Compress uncompressed WAV audio into portable MP3.' },
];

export const getTargetFormats = (sourceId) => {
  const seen = new Set();
  return CONVERSION_PATHWAYS
    .filter((p) => p.source === sourceId)
    .map((p) => FORMATS[p.target])
    .filter((fmt) => fmt && !seen.has(fmt.id) && seen.add(fmt.id));
};

export const getAvailableSources = () => {
  const seen = new Set();
  return CONVERSION_PATHWAYS
    .map((p) => FORMATS[p.source])
    .filter((fmt) => fmt && !seen.has(fmt.id) && seen.add(fmt.id));
};

export const isValidPathway = (source, target) => {
  return CONVERSION_PATHWAYS.some((p) => p.source === source && p.target === target);
};

export const MAX_FILE_SIZE = 50 * 1024 * 1024;
export const MAX_BATCH_FILES = 20;

export const POWER_TOOLS = [
  { id: 'merge',         label: 'Merge PDFs',       badge: 'Popular',   icon: 'Layers',     description: 'Combine and reorder multiple PDF documents into a single file.' },
  { id: 'split',         label: 'Split / Extract',  badge: 'New',       icon: 'Scissors',   description: 'Extract specific page ranges or split every page into a ZIP.' },
  { id: 'compress',      label: 'Compress PDF',     badge: 'Essential', icon: 'Archive',    description: 'Shrink PDF file sizes with low, medium, or high compression.' },
  { id: 'protect',       label: 'Password Protect', badge: 'Security',  icon: 'Lock',       description: 'Lock PDFs with strong AES-256 password encryption.' },
  { id: 'unlock',        label: 'Unlock PDF',       badge: 'New',       icon: 'Unlock',     description: 'Remove password protection from an authorized PDF.' },
  { id: 'rotate',        label: 'Rotate Pages',     badge: 'New',       icon: 'RotateCw',   description: 'Rotate all or selected PDF pages by 90°, 180°, or 270°.' },
  { id: 'watermark',     label: 'Add Watermark',    badge: 'New',       icon: 'Stamp',      description: 'Stamp custom transparent text watermarks across PDF pages.' },
  { id: 'ocr',           label: 'Extract Text / OCR', badge: 'Text',    icon: 'ScanText',   description: 'Extract selectable text per page with instant preview & copy.' },
  { id: 'images-to-pdf', label: 'Images to PDF',    badge: 'Multi',     icon: 'Images',     description: 'Combine multiple JPG, PNG, or WebP images into one PDF.' },
  { id: 'inspect',       label: 'PDF Inspector',    badge: 'Preview',   icon: 'Eye',        description: 'Inspect PDF metadata, page count, encryption, and page thumbnails.' },
  { id: 'page-numbers',  label: 'Add Page Numbers', badge: 'Layout',    icon: 'Hash',       description: 'Stamp custom formatted page numbers across every PDF page.' },
  { id: 'video-to-mp3',  label: 'Video / Link → MP3', badge: 'Media',   icon: 'Music',      description: 'Convert MP4/MKV/MOV/WebM videos or paste a video link to extract MP3 audio.' },
];
