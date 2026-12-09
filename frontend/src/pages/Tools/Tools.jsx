import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Layers, Scissors, Archive, Lock, Unlock, RotateCw,
  Stamp, ScanText, Images, Eye, Download, RefreshCw,
  CheckCircle, AlertCircle, Copy, Check, EyeOff, Hash, Music, Link as LinkIcon,
} from 'lucide-react';
import UploadZone from '../../components/converter/UploadZone/UploadZone';
import {
  mergePDFs,
  splitPDF,
  compressPDF,
  protectPDF,
  unlockPDF,
  rotatePDF,
  watermarkPDF,
  ocrExtract,
  imagesToPDF,
  inspectPDF,
  addPageNumbers,
  videoToMp3,
  downloadFile,
  triggerDownload,
} from '../../services/api';
import { POWER_TOOLS } from '../../utils/formats';
import { formatFileSize, saveToHistory } from '../../utils/helpers';
import './Tools.css';

const TOOL_ICONS = {
  merge: <Layers size={18} />,
  split: <Scissors size={18} />,
  compress: <Archive size={18} />,
  protect: <Lock size={18} />,
  unlock: <Unlock size={18} />,
  rotate: <RotateCw size={18} />,
  watermark: <Stamp size={18} />,
  ocr: <ScanText size={18} />,
  'images-to-pdf': <Images size={18} />,
  inspect: <Eye size={18} />,
  'page-numbers': <Hash size={18} />,
  'video-to-mp3': <Music size={18} />,
};

const PDF_ACCEPT = { 'application/pdf': ['.pdf'] };
const IMAGE_ACCEPT = {
  'image/jpeg': ['.jpg', '.jpeg'],
  'image/png': ['.png'],
  'image/webp': ['.webp'],
  'image/bmp': ['.bmp'],
  'image/tiff': ['.tiff'],
};
const MEDIA_ACCEPT = {
  'video/*': ['.mp4', '.mkv', '.mov', '.avi', '.webm', '.flv', '.m4v', '.wmv'],
  'audio/*': ['.wav', '.m4a', '.aac', '.ogg', '.flac'],
};

export default function Tools() {
  const { toolId } = useParams();
  const navigate = useNavigate();

  const [activeTool, setActiveTool] = useState(toolId || 'compress');
  const [files, setFiles] = useState([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [resultData, setResultData] = useState(null);
  const [copied, setCopied] = useState(false);

  // Tool-specific options
  const [splitMode, setSplitMode] = useState('range');
  const [splitPages, setSplitPages] = useState('1-2');
  const [compressQuality, setCompressQuality] = useState('medium');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rotateAngle, setRotateAngle] = useState(90);
  const [rotatePages, setRotatePages] = useState('all');
  const [watermarkText, setWatermarkText] = useState('CONFIDENTIAL');
  const [watermarkOpacity, setWatermarkOpacity] = useState(0.25);
  const [watermarkSize, setWatermarkSize] = useState(44);
  const [pageNumPos, setPageNumPos] = useState('bottom-center');
  const [pageNumFormat, setPageNumFormat] = useState('Page {n} of {total}');
  const [pageNumStart, setPageNumStart] = useState(1);
  const [pageNumSize, setPageNumSize] = useState(10);
  const [videoUrl, setVideoUrl] = useState('');
  const [mp3Bitrate, setMp3Bitrate] = useState('192k');

  useEffect(() => {
    if (toolId && POWER_TOOLS.some((t) => t.id === toolId)) {
      setActiveTool(toolId);
      setFiles([]);
      setResultData(null);
      setErrorMsg('');
    }
  }, [toolId]);

  const selectTool = (id) => {
    setActiveTool(id);
    setFiles([]);
    setResultData(null);
    setErrorMsg('');
    navigate(`/tools/${id}`);
  };

  const currentToolMeta = POWER_TOOLS.find((t) => t.id === activeTool) || POWER_TOOLS[0];
  const isMultiFile = activeTool === 'merge' || activeTool === 'images-to-pdf';

  const handleRunTool = async () => {
    if (files.length === 0 && !(activeTool === 'video-to-mp3' && videoUrl.trim())) return;
    setIsProcessing(true);
    setErrorMsg('');
    setResultData(null);

    try {
      let res;
      if (activeTool === 'merge') {
        res = await mergePDFs(files);
      } else if (activeTool === 'images-to-pdf') {
        res = await imagesToPDF(files);
      } else if (activeTool === 'split') {
        res = await splitPDF(files[0], splitMode === 'all' ? 'all' : splitPages, splitMode);
      } else if (activeTool === 'compress') {
        res = await compressPDF(files[0], compressQuality);
      } else if (activeTool === 'protect') {
        res = await protectPDF(files[0], password);
      } else if (activeTool === 'unlock') {
        res = await unlockPDF(files[0], password);
      } else if (activeTool === 'rotate') {
        res = await rotatePDF(files[0], rotateAngle, rotatePages);
      } else if (activeTool === 'watermark') {
        res = await watermarkPDF(files[0], watermarkText, watermarkOpacity, watermarkSize);
      } else if (activeTool === 'ocr') {
        res = await ocrExtract(files[0]);
      } else if (activeTool === 'inspect') {
        res = await inspectPDF(files[0], 12);
      } else if (activeTool === 'page-numbers') {
        res = await addPageNumbers(files[0], {
          position: pageNumPos,
          formatStyle: pageNumFormat,
          startNumber: pageNumStart,
          fontSize: pageNumSize,
        });
      } else if (activeTool === 'video-to-mp3') {
        res = await videoToMp3({
          file: files[0] || null,
          videoUrl: videoUrl.trim(),
          bitrate: mp3Bitrate,
        });
      }

      setResultData(res);

      if (res?.file_id) {
        const displayName =
          files.length > 1
            ? `${currentToolMeta.label} (${files.length} files)`
            : files[0]?.name || res.metadata?.title || videoUrl.trim();
        const outFmt = (
          res.metadata?.converted_format ||
          (activeTool === 'ocr' ? 'txt' : activeTool === 'video-to-mp3' ? 'mp3' : 'pdf')
        ).toUpperCase();
        saveToHistory({
          name: displayName,
          convertedName: res.metadata?.converted_name || `pdftool_${activeTool}.${outFmt.toLowerCase()}`,
          source: activeTool === 'images-to-pdf' ? 'IMG' : activeTool === 'video-to-mp3' ? (res.metadata?.source || 'VIDEO') : 'PDF',
          target: outFmt,
          status: 'complete',
          fileId: res.file_id,
          downloadUrl: res.download_url,
          originalSize: res.metadata?.original_size || files[0]?.size,
          convertedSize: res.metadata?.converted_size,
          tool: activeTool,
        });
      }
    } catch (err) {
      setErrorMsg(err.message || 'Operation failed');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleDownloadResult = async () => {
    if (!resultData?.file_id) return;
    try {
      const name = resultData.metadata?.converted_name || `pdftool_${activeTool}.pdf`;
      const resp = await downloadFile(resultData.file_id, name);
      triggerDownload(resp.data, name);
    } catch (err) {
      setErrorMsg('Download failed: ' + err.message);
    }
  };

  const handleCopyText = async () => {
    if (!resultData?.text_preview) return;
    await navigator.clipboard.writeText(resultData.text_preview);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const canRun = () => {
    if (isProcessing) return false;
    if (activeTool === 'video-to-mp3') {
      return files.length > 0 || Boolean(videoUrl.trim());
    }
    if (files.length === 0) return false;
    if (activeTool === 'merge' && files.length < 2) return false;
    if ((activeTool === 'protect' || activeTool === 'unlock') && !password.trim()) return false;
    if (activeTool === 'watermark' && !watermarkText.trim()) return false;
    return true;
  };

  return (
    <div className="tools-page">
      <div className="tools-header">
        <h1>PDF Power Toolkit</h1>
        <p>Merge, split, compress, encrypt, rotate, watermark, extract text, and inspect PDFs.</p>
      </div>

      <div className="tools-layout">
        {/* Sidebar tool selector */}
        <aside className="tools-sidebar" aria-label="PDF tools">
          {POWER_TOOLS.map((tool) => (
            <button
              key={tool.id}
              type="button"
              className={`tool-nav-btn ${activeTool === tool.id ? 'active' : ''}`}
              onClick={() => selectTool(tool.id)}
            >
              <span className="tool-nav-icon">{TOOL_ICONS[tool.id]}</span>
              <span className="tool-nav-label">{tool.label}</span>
              <span className="badge badge--outline">{tool.badge}</span>
            </button>
          ))}
        </aside>

        {/* Active tool workspace */}
        <section className="tools-workspace">
          <div className="tool-workspace-header">
            <div className="tool-workspace-title-row">
              <span className="tool-workspace-icon">{TOOL_ICONS[activeTool]}</span>
              <div>
                <h2>{currentToolMeta.label}</h2>
                <p>{currentToolMeta.description}</p>
              </div>
            </div>
          </div>

          <UploadZone
            files={files}
            onFilesChange={setFiles}
            multiple={isMultiFile}
            maxFiles={20}
            accept={
              activeTool === 'images-to-pdf'
                ? IMAGE_ACCEPT
                : activeTool === 'video-to-mp3'
                ? MEDIA_ACCEPT
                : PDF_ACCEPT
            }
            reorderable={isMultiFile}
            helperText={
              activeTool === 'merge'
                ? 'Select 2 or more PDF files'
                : activeTool === 'images-to-pdf'
                ? 'JPG, PNG, WebP, BMP, TIFF'
                : activeTool === 'video-to-mp3'
                ? 'MP4, MKV, MOV, AVI, WebM, WAV, M4A (or paste a link below)'
                : 'PDF files only'
            }
          />

          {activeTool === 'page-numbers' && (
            <div className="tool-options-panel">
              <div className="tool-field">
                <label htmlFor="pn-pos">Position</label>
                <select
                  id="pn-pos"
                  className="select"
                  value={pageNumPos}
                  onChange={(e) => setPageNumPos(e.target.value)}
                >
                  <option value="bottom-center">Bottom Center</option>
                  <option value="bottom-right">Bottom Right</option>
                  <option value="bottom-left">Bottom Left</option>
                  <option value="top-center">Top Center</option>
                  <option value="top-right">Top Right</option>
                </select>
              </div>
              <div className="tool-field">
                <label htmlFor="pn-fmt">Format</label>
                <select
                  id="pn-fmt"
                  className="select"
                  value={pageNumFormat}
                  onChange={(e) => setPageNumFormat(e.target.value)}
                >
                  <option value="Page {n} of {total}">Page 1 of N</option>
                  <option value="{n}">1</option>
                  <option value="Page {n}">Page 1</option>
                  <option value="{n} / {total}">1 / N</option>
                </select>
              </div>
              <div className="tool-field">
                <label htmlFor="pn-start">Start Number</label>
                <input
                  id="pn-start"
                  className="input"
                  type="number"
                  min={1}
                  value={pageNumStart}
                  onChange={(e) => setPageNumStart(Number(e.target.value) || 1)}
                />
              </div>
              <div className="tool-field">
                <label htmlFor="pn-size">Font Size ({pageNumSize}pt)</label>
                <input
                  id="pn-size"
                  type="range"
                  min={8}
                  max={20}
                  value={pageNumSize}
                  onChange={(e) => setPageNumSize(Number(e.target.value))}
                />
              </div>
            </div>
          )}

          {activeTool === 'video-to-mp3' && (
            <div className="tool-options-panel">
              <div className="tool-field tool-field--grow">
                <label htmlFor="mp3-url">
                  <LinkIcon size={12} style={{ display: 'inline', marginRight: 4 }} />
                  Or Paste Video / Media Link (Optional if uploading file above)
                </label>
                <input
                  id="mp3-url"
                  className="input"
                  type="url"
                  value={videoUrl}
                  onChange={(e) => setVideoUrl(e.target.value)}
                  placeholder="https://example.com/video.mp4 or video URL..."
                />
              </div>
              <div className="tool-field">
                <label htmlFor="mp3-bitrate">MP3 Audio Quality</label>
                <select
                  id="mp3-bitrate"
                  className="select"
                  value={mp3Bitrate}
                  onChange={(e) => setMp3Bitrate(e.target.value)}
                >
                  <option value="128k">128 kbps (Compact)</option>
                  <option value="192k">192 kbps (Standard)</option>
                  <option value="256k">256 kbps (High)</option>
                  <option value="320k">320 kbps (Studio)</option>
                </select>
              </div>
            </div>
          )}

          {/* Tool Options */}
          {activeTool === 'split' && (
            <div className="tool-options-panel">
              <div className="tool-field">
                <label htmlFor="split-mode">Split Mode</label>
                <select
                  id="split-mode"
                  className="select"
                  value={splitMode}
                  onChange={(e) => setSplitMode(e.target.value)}
                >
                  <option value="range">Extract Page Range → Single PDF</option>
                  <option value="all">Split Every Page → ZIP Archive</option>
                </select>
              </div>
              {splitMode === 'range' && (
                <div className="tool-field">
                  <label htmlFor="split-pages">Pages (e.g. 1-3, 5)</label>
                  <input
                    id="split-pages"
                    className="input"
                    type="text"
                    value={splitPages}
                    onChange={(e) => setSplitPages(e.target.value)}
                    placeholder="1-3, 5"
                  />
                </div>
              )}
            </div>
          )}

          {activeTool === 'compress' && (
            <div className="tool-options-panel">
              <div className="tool-field">
                <label htmlFor="compress-level">Compression Preset</label>
                <select
                  id="compress-level"
                  className="select"
                  value={compressQuality}
                  onChange={(e) => setCompressQuality(e.target.value)}
                >
                  <option value="high">High Quality (Lossless Structure Cleanup)</option>
                  <option value="medium">Balanced (144 DPI Image Optimization)</option>
                  <option value="low">Maximum Compression (96 DPI Compact)</option>
                </select>
              </div>
            </div>
          )}

          {(activeTool === 'protect' || activeTool === 'unlock') && (
            <div className="tool-options-panel">
              <div className="tool-field tool-field--grow">
                <label htmlFor="pdf-password">
                  {activeTool === 'protect' ? 'Set PDF Password (AES-256)' : 'Enter Current PDF Password'}
                </label>
                <div className="password-input-wrap">
                  <input
                    id="pdf-password"
                    className="input"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password..."
                  />
                  <button
                    type="button"
                    className="password-toggle-btn"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>
            </div>
          )}

          {activeTool === 'rotate' && (
            <div className="tool-options-panel">
              <div className="tool-field">
                <label htmlFor="rotate-angle">Rotation Angle</label>
                <select
                  id="rotate-angle"
                  className="select"
                  value={rotateAngle}
                  onChange={(e) => setRotateAngle(Number(e.target.value))}
                >
                  <option value={90}>90° Clockwise</option>
                  <option value={180}>180° Flip</option>
                  <option value={270}>270° (90° Counter-Clockwise)</option>
                </select>
              </div>
              <div className="tool-field">
                <label htmlFor="rotate-pages">Pages</label>
                <input
                  id="rotate-pages"
                  className="input"
                  type="text"
                  value={rotatePages}
                  onChange={(e) => setRotatePages(e.target.value)}
                  placeholder="all or 1-3, 5"
                />
              </div>
            </div>
          )}

          {activeTool === 'watermark' && (
            <div className="tool-options-panel">
              <div className="tool-field tool-field--grow">
                <label htmlFor="wm-text">Watermark Text</label>
                <input
                  id="wm-text"
                  className="input"
                  type="text"
                  value={watermarkText}
                  onChange={(e) => setWatermarkText(e.target.value)}
                  placeholder="CONFIDENTIAL"
                />
              </div>
              <div className="tool-field">
                <label htmlFor="wm-opacity">Opacity ({Math.round(watermarkOpacity * 100)}%)</label>
                <input
                  id="wm-opacity"
                  type="range"
                  min={0.1}
                  max={0.8}
                  step={0.05}
                  value={watermarkOpacity}
                  onChange={(e) => setWatermarkOpacity(Number(e.target.value))}
                />
              </div>
              <div className="tool-field">
                <label htmlFor="wm-size">Font Size ({watermarkSize}pt)</label>
                <input
                  id="wm-size"
                  type="range"
                  min={18}
                  max={84}
                  step={2}
                  value={watermarkSize}
                  onChange={(e) => setWatermarkSize(Number(e.target.value))}
                />
              </div>
            </div>
          )}

          <div className="tool-action-bar">
            <button
              type="button"
              className="btn btn-primary btn-lg"
              onClick={handleRunTool}
              disabled={!canRun()}
            >
              {isProcessing ? (
                <>
                  <RefreshCw size={18} className="animate-spin" /> Processing...
                </>
              ) : (
                `Run ${currentToolMeta.label}`
              )}
            </button>
          </div>

          {errorMsg && (
            <div className="tool-alert tool-alert--error">
              <AlertCircle size={18} />
              <span>{errorMsg}</span>
            </div>
          )}

          {resultData && activeTool !== 'inspect' && (
            <div className="tool-result-card">
              <div className="tool-result-header">
                <div className="tool-result-status">
                  <CheckCircle size={20} className="text-success" />
                  <div>
                    <h3>Ready for Download</h3>
                    <p>
                      {resultData.metadata?.converted_name || 'Output ready'}
                      {resultData.metadata?.converted_size
                        ? ` · ${formatFileSize(resultData.metadata.converted_size)}`
                        : ''}
                      {typeof resultData.metadata?.savings_percent === 'number'
                        ? ` (${resultData.metadata.savings_percent}% smaller)`
                        : ''}
                    </p>
                  </div>
                </div>
                <button type="button" className="btn btn-accent" onClick={handleDownloadResult}>
                  <Download size={16} /> Download File
                </button>
              </div>

              {activeTool === 'ocr' && resultData.text_preview && (
                <div className="ocr-preview-box">
                  <div className="ocr-preview-toolbar">
                    <span>
                      Extracted Text · {resultData.metadata?.page_count} page(s) ·{' '}
                      {resultData.metadata?.char_count} characters
                    </span>
                    <button type="button" className="btn btn-secondary" onClick={handleCopyText}>
                      {copied ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy Text</>}
                    </button>
                  </div>
                  <pre className="ocr-preview-text">{resultData.text_preview}</pre>
                </div>
              )}
            </div>
          )}

          {resultData && activeTool === 'inspect' && (
            <div className="tool-result-card">
              <div className="inspect-meta-grid">
                <div><strong>File:</strong> {resultData.filename}</div>
                <div><strong>Size:</strong> {formatFileSize(resultData.file_size)}</div>
                <div><strong>Pages:</strong> {resultData.page_count}</div>
                <div><strong>Encrypted:</strong> {resultData.is_encrypted ? 'Yes' : 'No'}</div>
                {resultData.metadata?.title && <div><strong>Title:</strong> {resultData.metadata.title}</div>}
                {resultData.metadata?.author && <div><strong>Author:</strong> {resultData.metadata.author}</div>}
                {resultData.metadata?.creator && <div><strong>Creator:</strong> {resultData.metadata.creator}</div>}
              </div>

              {resultData.thumbnails?.length > 0 && (
                <div className="inspect-thumbs-grid">
                  {resultData.thumbnails.map((thumb) => (
                    <div key={thumb.page} className="inspect-thumb-card">
                      <img src={thumb.thumbnail} alt={`Page ${thumb.page}`} />
                      <span>Page {thumb.page} ({thumb.width}×{thumb.height})</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
