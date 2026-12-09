import { useState, useEffect, useMemo } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import {
  CheckCircle, Download, RefreshCw, FileText, Layout,
  FileSpreadsheet, Image as ImageIcon, Terminal, Zap,
  AlertCircle, ArrowRight, Eye, X, Lock,
} from 'lucide-react';
import UploadZone from '../../components/converter/UploadZone/UploadZone';
import {
  convertFile,
  batchConvert,
  mergePDFs,
  imagesToPDF,
  inspectPDF,
  triggerDownload,
  downloadFile as downloadFileService,
} from '../../services/api';
import {
  CONVERSION_PATHWAYS,
  FORMAT_CATEGORIES,
  getAvailableSources,
  getTargetFormats,
  isValidPathway,
} from '../../utils/formats';
import { saveToHistory, generateId, formatFileSize } from '../../utils/helpers';
import './Converter.css';

const getCardIcon = (source, target) => {
  if (source === 'xlsx' || target === 'xlsx' || source === 'csv' || target === 'csv') {
    return <FileSpreadsheet size={22} />;
  }
  if (source === 'pptx' || target === 'pptx') return <Layout size={22} />;
  if (['jpg', 'jpeg', 'png', 'webp', 'svg'].includes(source) || ['jpg', 'jpeg', 'png', 'webp', 'svg'].includes(target)) {
    return <ImageIcon size={22} />;
  }
  if (['txt', 'html', 'md'].includes(source) || ['txt', 'html'].includes(target)) {
    return <Terminal size={22} />;
  }
  return <FileText size={22} />;
};

export default function Converter({ defaultTab = 'single' }) {
  const { source, target } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const initialSource = source || searchParams.get('source') || 'pdf';
  const initialTarget = target || searchParams.get('target') || 'docx';
  const initialTab = searchParams.get('tab') || defaultTab;

  const [activeTab, setActiveTab] = useState(initialTab);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [sourceFormat, setSourceFormat] = useState(initialSource);
  const [targetFormat, setTargetFormat] = useState(initialTarget);
  const [activeCategory, setActiveCategory] = useState('ALL');
  const [isProcessing, setIsProcessing] = useState(false);
  const [queue, setQueue] = useState([]);

  // Conversion options
  const [dpi, setDpi] = useState(150);
  const [quality, setQuality] = useState(90);
  const [pages, setPages] = useState('all');

  // PDF Inspector modal state
  const [inspecting, setInspecting] = useState(false);
  const [inspectData, setInspectData] = useState(null);
  const [inspectError, setInspectError] = useState('');

  useEffect(() => {
    setActiveTab(searchParams.get('tab') || defaultTab);
  }, [defaultTab, searchParams]);

  useEffect(() => {
    const nextSrc = source || searchParams.get('source');
    const nextTgt = target || searchParams.get('target');
    if (nextSrc) setSourceFormat(nextSrc.toLowerCase());
    if (nextTgt) setTargetFormat(nextTgt.toLowerCase());
  }, [source, target, searchParams]);

  const availableSources = useMemo(() => getAvailableSources(), []);
  const availableTargets = useMemo(() => getTargetFormats(sourceFormat), [sourceFormat]);

  const handleSourceChange = (nextSource) => {
    setSourceFormat(nextSource);
    const validTargets = getTargetFormats(nextSource);
    const nextTarget = validTargets.some((t) => t.id === targetFormat)
      ? targetFormat
      : validTargets[0]?.id || 'pdf';
    setTargetFormat(nextTarget);
    navigate(`/convert/${nextSource}/${nextTarget}`);
  };

  const handleTargetChange = (nextTarget) => {
    setTargetFormat(nextTarget);
    navigate(`/convert/${sourceFormat}/${nextTarget}`);
  };

  const handleOptionClick = (option) => {
    setActiveTab('single');
    setSourceFormat(option.source);
    setTargetFormat(option.target);
    navigate(`/convert/${option.source}/${option.target}`);
  };

  const filteredPathways = useMemo(() => {
    if (activeCategory === 'ALL') return CONVERSION_PATHWAYS;
    return CONVERSION_PATHWAYS.filter((p) => p.category === activeCategory);
  }, [activeCategory]);

  const updateQueueStatus = (id, patch) => {
    setQueue((prev) => prev.map((item) => (item.id === id ? { ...item, ...patch } : item)));
  };

  const handleInspectPdf = async (file) => {
    setInspecting(true);
    setInspectError('');
    setInspectData(null);
    try {
      const data = await inspectPDF(file, 6);
      setInspectData(data);
    } catch (err) {
      setInspectError(err.message || 'Could not inspect PDF');
    } finally {
      setInspecting(false);
    }
  };

  const startConversion = async () => {
    if (selectedFiles.length === 0) return;

    setIsProcessing(true);

    if (activeTab === 'merge' || activeTab === 'images-to-pdf') {
      const isMerge = activeTab === 'merge';
      const label = isMerge
        ? `Merged (${selectedFiles.length} PDFs)`
        : `Combined (${selectedFiles.length} Images)`;
      const queueId = generateId();
      const newItem = {
        id: queueId,
        name: label,
        source: isMerge ? 'PDF' : 'IMG',
        target: 'PDF',
        status: 'converting',
        timestamp: new Date().toISOString(),
      };
      setQueue((prev) => [newItem, ...prev]);

      try {
        const result = isMerge
          ? await mergePDFs(selectedFiles)
          : await imagesToPDF(selectedFiles);
        const convertedName = result.metadata?.converted_name || (isMerge ? 'merged_document.pdf' : 'images_combined.pdf');
        updateQueueStatus(queueId, {
          status: 'complete',
          fileId: result.file_id,
          downloadUrl: result.download_url,
          convertedName,
          convertedSize: result.metadata?.converted_size,
        });
        saveToHistory({
          name: label,
          convertedName,
          source: newItem.source,
          target: 'PDF',
          status: 'complete',
          fileId: result.file_id,
          downloadUrl: result.download_url,
          convertedSize: result.metadata?.converted_size,
          tool: activeTab,
        });
      } catch (error) {
        updateQueueStatus(queueId, { status: 'failed', error: error.message });
      }
    } else if (activeTab === 'batch') {
      const newItems = selectedFiles.map((file) => ({
        id: generateId(),
        name: file.name,
        source: (file.name.split('.').pop() || sourceFormat).toUpperCase(),
        target: targetFormat.toUpperCase(),
        status: 'converting',
        timestamp: new Date().toISOString(),
      }));
      setQueue((prev) => [...newItems, ...prev]);

      try {
        const result = await batchConvert(selectedFiles, targetFormat, { dpi, quality, pages });
        if (result.results) {
          result.results.forEach((res, idx) => {
            if (idx >= newItems.length) return;
            const item = newItems[idx];
            if (res.success) {
              const actualFmt = (res.converted_format || targetFormat).toUpperCase();
              updateQueueStatus(item.id, {
                status: 'complete',
                target: actualFmt,
                fileId: res.file_id,
                downloadUrl: res.download_url,
                convertedName: res.converted_name,
                originalSize: res.original_size,
                convertedSize: res.converted_size,
              });
              saveToHistory({
                name: item.name,
                convertedName: res.converted_name,
                source: item.source,
                target: actualFmt,
                status: 'complete',
                fileId: res.file_id,
                downloadUrl: res.download_url,
                originalSize: res.original_size,
                convertedSize: res.converted_size,
                tool: 'batch',
              });
            } else {
              updateQueueStatus(item.id, { status: 'failed', error: res.error });
            }
          });
        }
      } catch (error) {
        newItems.forEach((item) => {
          updateQueueStatus(item.id, { status: 'failed', error: error.message });
        });
      }
    } else {
      const newItems = selectedFiles.map((file) => ({
        id: generateId(),
        name: file.name,
        source: sourceFormat.toUpperCase(),
        target: targetFormat.toUpperCase(),
        status: 'converting',
        timestamp: new Date().toISOString(),
      }));
      setQueue((prev) => [...newItems, ...prev]);

      for (let i = 0; i < selectedFiles.length; i++) {
        const file = selectedFiles[i];
        const queueItem = newItems[i];
        try {
          const result = await convertFile(file, sourceFormat, targetFormat, { dpi, quality, pages });
          const actualFmt = (result.metadata?.converted_format || targetFormat).toUpperCase();
          updateQueueStatus(queueItem.id, {
            status: 'complete',
            target: actualFmt,
            fileId: result.file_id,
            downloadUrl: result.download_url,
            convertedName: result.metadata?.converted_name,
            originalSize: result.metadata?.original_size,
            convertedSize: result.metadata?.converted_size,
          });
          saveToHistory({
            name: file.name,
            convertedName: result.metadata?.converted_name,
            source: sourceFormat.toUpperCase(),
            target: actualFmt,
            status: 'complete',
            fileId: result.file_id,
            downloadUrl: result.download_url,
            originalSize: result.metadata?.original_size,
            convertedSize: result.metadata?.converted_size,
            tool: 'convert',
          });
        } catch (error) {
          updateQueueStatus(queueItem.id, { status: 'failed', error: error.message });
        }
      }
    }

    setIsProcessing(false);
    setSelectedFiles([]);
  };

  const handleDownload = async (item) => {
    if (!item.fileId) return;
    try {
      const fallbackName = `pdftool_${item.name.split('.')[0]}.${item.target.toLowerCase()}`;
      const dlName = item.convertedName || fallbackName;
      const response = await downloadFileService(item.fileId, dlName);
      triggerDownload(response.data, dlName);
    } catch (err) {
      alert('Download failed: ' + err.message);
    }
  };

  const showImageOptions =
    (activeTab === 'single' || activeTab === 'batch') &&
    ((sourceFormat === 'pdf' && ['png', 'jpg', 'jpeg', 'webp', 'svg'].includes(targetFormat)) ||
      (['png', 'jpg', 'jpeg', 'webp'].includes(sourceFormat) &&
        ['png', 'jpg', 'jpeg', 'webp'].includes(targetFormat)));

  const isMultiFileTab = activeTab !== 'single';
  const isReorderable = activeTab === 'merge' || activeTab === 'images-to-pdf';
  const pathwayValid = activeTab !== 'single' || isValidPathway(sourceFormat, targetFormat);

  return (
    <div className="converter-page">
      <div className="converter-tabs">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'single' ? 'active' : ''}`}
          onClick={() => { setActiveTab('single'); setSelectedFiles([]); }}
        >
          Single File
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'batch' ? 'active' : ''}`}
          onClick={() => { setActiveTab('batch'); setSelectedFiles([]); }}
        >
          Batch Convert
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'merge' ? 'active' : ''}`}
          onClick={() => { setActiveTab('merge'); setSelectedFiles([]); }}
        >
          Merge PDFs
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'images-to-pdf' ? 'active' : ''}`}
          onClick={() => { setActiveTab('images-to-pdf'); setSelectedFiles([]); }}
        >
          Images → PDF
        </button>
      </div>

      <div className="converter-workspace">
        <div className="workspace-header">
          <h1 className="workspace-title">
            {activeTab === 'merge'
              ? 'Merge Multiple PDFs'
              : activeTab === 'images-to-pdf'
              ? 'Combine Images into PDF'
              : activeTab === 'batch'
              ? `Batch Convert to ${targetFormat.toUpperCase()}`
              : `Convert ${sourceFormat.toUpperCase()} to ${targetFormat.toUpperCase()}`}
          </h1>
          <p className="workspace-subtitle">
            {activeTab === 'merge'
              ? 'Upload 2 or more PDF files and reorder them before merging.'
              : activeTab === 'images-to-pdf'
              ? 'Upload JPG, PNG, WebP, BMP, or TIFF images and combine them into one PDF.'
              : 'Upload your files and we will convert them cleanly on the server.'}
          </p>
        </div>

        {(activeTab === 'single' || activeTab === 'batch') && (
          <div className="format-selector-bar">
            {activeTab === 'single' && (
              <>
                <div className="format-select-group">
                  <label htmlFor="src-fmt">From</label>
                  <select
                    id="src-fmt"
                    className="select"
                    value={sourceFormat}
                    onChange={(e) => handleSourceChange(e.target.value)}
                  >
                    {availableSources.map((fmt) => (
                      <option key={fmt.id} value={fmt.id}>
                        {fmt.label} ({fmt.ext})
                      </option>
                    ))}
                  </select>
                </div>
                <ArrowRight size={18} className="format-arrow" />
              </>
            )}

            <div className="format-select-group">
              <label htmlFor="tgt-fmt">To</label>
              <select
                id="tgt-fmt"
                className="select"
                value={targetFormat}
                onChange={(e) => handleTargetChange(e.target.value)}
              >
                {(activeTab === 'single'
                  ? availableTargets
                  : Object.values(
                      CONVERSION_PATHWAYS.reduce((acc, p) => {
                        acc[p.target] = { id: p.target, label: p.target.toUpperCase() };
                        return acc;
                      }, {})
                    )
                ).map((fmt) => (
                  <option key={fmt.id} value={fmt.id}>
                    {fmt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        {showImageOptions && (
          <div className="conversion-settings-row">
            {sourceFormat === 'pdf' && (
              <>
                <div className="setting-field">
                  <label htmlFor="opt-dpi">Render DPI</label>
                  <select
                    id="opt-dpi"
                    className="select"
                    value={dpi}
                    onChange={(e) => setDpi(Number(e.target.value))}
                  >
                    <option value={96}>96 DPI (Fast)</option>
                    <option value={150}>150 DPI (Standard)</option>
                    <option value={200}>200 DPI (High)</option>
                    <option value={300}>300 DPI (Print)</option>
                  </select>
                </div>
                <div className="setting-field">
                  <label htmlFor="opt-pages">Page Range</label>
                  <input
                    id="opt-pages"
                    className="input"
                    type="text"
                    value={pages}
                    onChange={(e) => setPages(e.target.value)}
                    placeholder="all or 1-3, 5"
                  />
                </div>
              </>
            )}
            {sourceFormat !== 'pdf' && (
              <div className="setting-field">
                <label htmlFor="opt-quality">Image Quality: {quality}%</label>
                <input
                  id="opt-quality"
                  type="range"
                  min={40}
                  max={100}
                  value={quality}
                  onChange={(e) => setQuality(Number(e.target.value))}
                />
              </div>
            )}
          </div>
        )}

        <UploadZone
          files={selectedFiles}
          onFilesChange={setSelectedFiles}
          multiple={isMultiFileTab}
          maxFiles={20}
          reorderable={isReorderable}
          onInspect={handleInspectPdf}
          helperText={
            activeTab === 'merge'
              ? 'Select 2+ PDF files'
              : activeTab === 'images-to-pdf'
              ? 'JPG, PNG, WebP, BMP, TIFF'
              : `Selected target: ${targetFormat.toUpperCase()}`
          }
        />

        {!pathwayValid && (
          <p className="pathway-warning">
            Pathway {sourceFormat.toUpperCase()} → {targetFormat.toUpperCase()} is not supported. Choose a valid target above.
          </p>
        )}

        {selectedFiles.length > 0 && (
          <div className="workspace-actions">
            <button
              type="button"
              className="btn btn-primary btn-lg"
              onClick={startConversion}
              disabled={isProcessing || !pathwayValid || (activeTab === 'merge' && selectedFiles.length < 2)}
            >
              {isProcessing ? (
                <>
                  <RefreshCw size={18} className="animate-spin" /> Processing...
                </>
              ) : (
                <>
                  <Zap size={18} />{' '}
                  {activeTab === 'merge'
                    ? `Merge ${selectedFiles.length} PDFs`
                    : activeTab === 'images-to-pdf'
                    ? `Create PDF (${selectedFiles.length} images)`
                    : 'Start Conversion'}
                </>
              )}
            </button>
          </div>
        )}
      </div>

      {/* Category Filter Pills + Pathways Grid */}
      <div className="pathways-header-section">
        <h2 className="queue-title">Supported Conversion Pathways</h2>
        <div className="category-pills">
          {Object.values(FORMAT_CATEGORIES).map((cat) => (
            <button
              key={cat.id}
              type="button"
              className={`category-pill ${activeCategory === cat.id ? 'active' : ''}`}
              onClick={() => setActiveCategory(cat.id)}
            >
              {cat.label}
            </button>
          ))}
        </div>
      </div>

      <div className="conversion-options-grid">
        {filteredPathways.map((option) => (
          <div
            key={`${option.source}-${option.target}`}
            className={`option-card ${
              sourceFormat === option.source && targetFormat === option.target ? 'active' : ''
            }`}
            onClick={() => handleOptionClick(option)}
          >
            <div className="option-icon">{getCardIcon(option.source, option.target)}</div>
            <div className="option-content">
              <div className="option-title-row">
                <h3 className="option-title">{option.title}</h3>
                <span className="badge badge--outline">
                  {option.source.toUpperCase()} → {option.target.toUpperCase()}
                </span>
              </div>
              <p className="option-desc">{option.desc}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Conversion Queue */}
      <div className="queue-section">
        <h2 className="queue-title">Conversion Queue</h2>
        <div className="queue-table-container">
          <table className="queue-table">
            <thead>
              <tr>
                <th>FILE NAME</th>
                <th>SOURCE</th>
                <th>TARGET</th>
                <th>SIZE</th>
                <th>STATUS</th>
                <th className="text-right">ACTION</th>
              </tr>
            </thead>
            <tbody>
              {queue.length === 0 ? (
                <tr>
                  <td colSpan="6" className="queue-empty">
                    No active conversions. Upload a file above to get started.
                  </td>
                </tr>
              ) : (
                queue.map((item) => (
                  <tr key={item.id}>
                    <td className="file-name">{item.name}</td>
                    <td className="format-cell">{item.source}</td>
                    <td className="format-cell">{item.target}</td>
                    <td className="format-cell">
                      {item.convertedSize ? formatFileSize(item.convertedSize) : '—'}
                    </td>
                    <td>
                      <span className={`status-badge ${item.status}`}>
                        {item.status === 'converting' && (
                          <>
                            <RefreshCw size={12} className="animate-spin" /> Converting...
                          </>
                        )}
                        {item.status === 'complete' && (
                          <>
                            <CheckCircle size={12} /> Complete
                          </>
                        )}
                        {item.status === 'failed' && (
                          <>
                            <AlertCircle size={12} /> Failed
                          </>
                        )}
                      </span>
                    </td>
                    <td className="text-right">
                      {item.status === 'complete' ? (
                        <button type="button" className="btn-download" onClick={() => handleDownload(item)}>
                          <Download size={14} /> Download
                        </button>
                      ) : item.status === 'failed' ? (
                        <span className="error-hint" title={item.error || 'Conversion failed'}>
                          {item.error || 'Failed'}
                        </span>
                      ) : (
                        <span className="format-cell">Working...</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* PDF Inspector Modal */}
      {(inspecting || inspectData || inspectError) && (
        <div className="inspect-modal-backdrop" onClick={() => { setInspectData(null); setInspectError(''); }}>
          <div className="inspect-modal" onClick={(e) => e.stopPropagation()}>
            <div className="inspect-modal-header">
              <h3>
                <Eye size={18} /> PDF Preview &amp; Metadata
              </h3>
              <button
                type="button"
                className="dropzone__file-remove"
                onClick={() => { setInspectData(null); setInspectError(''); }}
              >
                <X size={16} />
              </button>
            </div>

            {inspecting && <p>Analyzing PDF...</p>}
            {inspectError && <p className="pathway-warning">{inspectError}</p>}

            {inspectData && (
              <div className="inspect-modal-body">
                <div className="inspect-meta-grid">
                  <div><strong>File:</strong> {inspectData.filename}</div>
                  <div><strong>Size:</strong> {formatFileSize(inspectData.file_size)}</div>
                  <div><strong>Pages:</strong> {inspectData.page_count}</div>
                  <div>
                    <strong>Encrypted:</strong>{' '}
                    {inspectData.is_encrypted ? (
                      <span className="badge badge--warning"><Lock size={12} /> Yes</span>
                    ) : 'No'}
                  </div>
                  {inspectData.metadata?.title && <div><strong>Title:</strong> {inspectData.metadata.title}</div>}
                  {inspectData.metadata?.author && <div><strong>Author:</strong> {inspectData.metadata.author}</div>}
                </div>

                {inspectData.thumbnails?.length > 0 && (
                  <div className="inspect-thumbs-grid">
                    {inspectData.thumbnails.map((thumb) => (
                      <div key={thumb.page} className="inspect-thumb-card">
                        <img src={thumb.thumbnail} alt={`Page ${thumb.page}`} />
                        <span>Page {thumb.page}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
