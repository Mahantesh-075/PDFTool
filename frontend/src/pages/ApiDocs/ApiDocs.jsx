import { useEffect, useState } from 'react';
import { ExternalLink, CheckCircle, AlertCircle, Copy, Check, Terminal } from 'lucide-react';
import { healthCheck, getApiBaseUrl } from '../../services/api';
import './ApiDocs.css';

const ENDPOINTS = [
  { method: 'GET',  path: '/api/v1/health',        desc: 'Check API availability, version, and limits' },
  { method: 'GET',  path: '/api/v1/formats',       desc: 'List all supported conversion pathways & tools' },
  { method: 'POST', path: '/api/v1/convert',       desc: 'Convert a single file (supports dpi, quality, pages)' },
  { method: 'POST', path: '/api/v1/convert/batch', desc: 'Convert up to 20 files in one request' },
  { method: 'GET',  path: '/api/v1/download/{id}', desc: 'Download a converted or processed file by UUID' },
  { method: 'POST', path: '/api/v1/merge',         desc: 'Merge 2+ PDF files in uploaded order' },
  { method: 'POST', path: '/api/v1/images-to-pdf', desc: 'Combine multiple images into a single PDF' },
  { method: 'POST', path: '/api/v1/split',         desc: 'Extract page ranges or split every page into a ZIP' },
  { method: 'POST', path: '/api/v1/compress',      desc: 'Compress a PDF with low/medium/high presets' },
  { method: 'POST', path: '/api/v1/protect',       desc: 'Encrypt a PDF using AES-256 password protection' },
  { method: 'POST', path: '/api/v1/unlock',        desc: 'Remove password protection from an encrypted PDF' },
  { method: 'POST', path: '/api/v1/rotate',        desc: 'Rotate all or selected PDF pages (90/180/270)' },
  { method: 'POST', path: '/api/v1/watermark',     desc: 'Stamp configurable text watermarks across pages' },
  { method: 'POST', path: '/api/v1/ocr',           desc: 'Extract selectable text per page + TXT download' },
  { method: 'POST', path: '/api/v1/inspect',       desc: 'Inspect page count, metadata, and page thumbnails' },
  { method: 'POST', path: '/api/v1/page-numbers',  desc: 'Stamp custom formatted page numbers across PDF pages' },
  { method: 'POST', path: '/api/v1/video-to-mp3',  desc: 'Convert uploaded video/audio files or public video URLs to MP3' },
];

const CURL_SAMPLE = `curl -X POST http://localhost:8000/api/v1/convert \\
  -F "file=@document.pdf" \\
  -F "target_format=docx"`;

export default function ApiDocs() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState('');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    healthCheck()
      .then((data) => setHealth(data))
      .catch((err) => setHealthError(err.message || 'Backend unreachable'));
  }, []);

  const swaggerUrl = `${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/docs`;

  const copyCurl = async () => {
    await navigator.clipboard.writeText(CURL_SAMPLE);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="apidocs-page">
      <div className="apidocs-header">
        <div>
          <h1>REST API Reference</h1>
          <p>Programmatic document conversion and PDF manipulation powered by FastAPI.</p>
        </div>

        <a
          href={swaggerUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-primary"
        >
          Open Interactive Swagger UI <ExternalLink size={16} />
        </a>
      </div>

      {/* Live Health Card */}
      <div className="apidocs-status-card">
        {health ? (
          <div className="apidocs-status-ok">
            <CheckCircle size={20} className="text-success" />
            <div>
              <strong>Backend Online</strong> — {health.message} (v{health.version || '2.0.0'})
              <div className="apidocs-status-meta">
                {health.supported_pathways} pathways · Max upload {health.max_file_size_mb} MB · Base: {getApiBaseUrl()}
              </div>
            </div>
          </div>
        ) : (
          <div className="apidocs-status-ok">
            <AlertCircle size={20} style={{ color: 'var(--warning)' }} />
            <div>
              <strong>Backend Status:</strong> {healthError || 'Checking connection...'}
            </div>
          </div>
        )}
      </div>

      {/* Quickstart cURL */}
      <div className="apidocs-code-card">
        <div className="apidocs-code-header">
          <span><Terminal size={15} /> Quick Example (cURL)</span>
          <button type="button" className="btn btn-secondary" onClick={copyCurl}>
            {copied ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy</>}
          </button>
        </div>
        <pre className="apidocs-code-pre">{CURL_SAMPLE}</pre>
      </div>

      {/* Endpoints table */}
      <div className="queue-table-container">
        <table className="queue-table">
          <thead>
            <tr>
              <th>METHOD</th>
              <th>ENDPOINT</th>
              <th>DESCRIPTION</th>
            </tr>
          </thead>
          <tbody>
            {ENDPOINTS.map((ep) => (
              <tr key={ep.path}>
                <td>
                  <span className={`badge ${ep.method === 'GET' ? 'badge--success' : ''}`}>
                    {ep.method}
                  </span>
                </td>
                <td className="apidocs-path">{ep.path}</td>
                <td className="format-cell">{ep.desc}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
