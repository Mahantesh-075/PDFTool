/* ============================================================
   API Service — PDFtool
   Handles all communication with the FastAPI backend
   ============================================================ */

import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  timeout: 300000,
});

/* ── Response interceptor for error normalization ── */
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    let message = 'An unexpected error occurred';

    if (error.response?.data instanceof Blob && error.response.data.type === 'application/json') {
      try {
        const text = await error.response.data.text();
        const data = JSON.parse(text);
        message = data.detail || data.message || message;
      } catch (e) {
        console.error('Error parsing blob error', e);
      }
    } else {
      message =
        error.response?.data?.detail ||
        error.response?.data?.message ||
        error.message ||
        message;
    }

    return Promise.reject({
      status: error.response?.status || 500,
      message,
      original: error,
    });
  }
);

/* ── Single file conversion ── */
export const convertFile = async (file, sourceFormat, targetFormat, options = {}) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('source_format', sourceFormat);
  formData.append('target_format', targetFormat);

  if (options.quality) formData.append('quality', String(options.quality));
  if (options.dpi) formData.append('dpi', String(options.dpi));
  if (options.pages) formData.append('pages', options.pages);

  const response = await api.post('/convert', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: options.onUploadProgress,
  });

  return response.data;
};

/* ── Batch conversion ── */
export const batchConvert = async (files, targetFormat, options = {}) => {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));
  formData.append('target_format', targetFormat);

  if (options.quality) formData.append('quality', String(options.quality));
  if (options.dpi) formData.append('dpi', String(options.dpi));
  if (options.pages) formData.append('pages', options.pages);

  const response = await api.post('/convert/batch', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: options.onUploadProgress,
  });

  return response.data;
};

/* ── Merge PDFs ── */
export const mergePDFs = async (files) => {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));

  const response = await api.post('/merge', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Multiple Images to PDF ── */
export const imagesToPDF = async (files) => {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));

  const response = await api.post('/images-to-pdf', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Split / Extract PDF Pages ── */
export const splitPDF = async (file, pages = 'all', mode = 'range') => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('pages', pages);
  formData.append('mode', mode);

  const response = await api.post('/split', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Compress PDF ── */
export const compressPDF = async (file, quality = 'medium') => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('quality', quality);

  const response = await api.post('/compress', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Password Protect ── */
export const protectPDF = async (file, password) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('password', password);

  const response = await api.post('/protect', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Unlock PDF ── */
export const unlockPDF = async (file, password) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('password', password);

  const response = await api.post('/unlock', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Rotate PDF ── */
export const rotatePDF = async (file, angle = 90, pages = 'all') => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('angle', String(angle));
  formData.append('pages', pages);

  const response = await api.post('/rotate', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Watermark PDF ── */
export const watermarkPDF = async (file, text, opacity = 0.25, fontSize = 44) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('text', text);
  formData.append('opacity', String(opacity));
  formData.append('font_size', String(fontSize));

  const response = await api.post('/watermark', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── OCR / Text Extract ── */
export const ocrExtract = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/ocr', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Inspect PDF Metadata & Thumbnails ── */
export const inspectPDF = async (file, maxPreviews = 6) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('max_previews', String(maxPreviews));

  const response = await api.post('/inspect', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Add Page Numbers to PDF ── */
export const addPageNumbers = async (
  file,
  { position = 'bottom-center', formatStyle = 'Page {n} of {total}', startNumber = 1, fontSize = 10 } = {}
) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('position', position);
  formData.append('format_style', formatStyle);
  formData.append('start_number', String(startNumber));
  formData.append('font_size', String(fontSize));

  const response = await api.post('/page-numbers', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Video / Audio / Link to MP3 ── */
export const videoToMp3 = async ({ file = null, videoUrl = '', bitrate = '192k' } = {}) => {
  const formData = new FormData();
  if (file) formData.append('file', file);
  if (videoUrl) formData.append('video_url', videoUrl);
  formData.append('bitrate', bitrate);

  const response = await api.post('/video-to-mp3', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

  return response.data;
};

/* ── Download converted file ── */
export const downloadFile = async (fileId, filename = '') => {
  const params = filename ? { filename } : undefined;
  const response = await api.get(`/download/${fileId}`, {
    responseType: 'blob',
    params,
  });
  return response;
};

/* ── Download helper ── */
export const triggerDownload = (blob, filename) => {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};

/* ── Supported Formats & Health ── */
export const getSupportedFormats = async () => {
  const response = await api.get('/formats');
  return response.data;
};

export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export const getApiBaseUrl = () => API_BASE || window.location.origin;

export default api;
