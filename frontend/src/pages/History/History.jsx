import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Trash2, Search, History as HistoryIcon, AlertCircle } from 'lucide-react';
import {
  getHistory,
  removeHistoryItem,
  clearHistory,
  formatFileSize,
  formatTimestamp,
} from '../../utils/helpers';
import { downloadFile, triggerDownload } from '../../services/api';
import './History.css';

export default function History() {
  const [items, setItems] = useState(() => getHistory());
  const [query, setQuery] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [notice, setNotice] = useState('');

  const filtered = items.filter((item) => {
    const matchesSearch =
      !query.trim() ||
      (item.name || '').toLowerCase().includes(query.toLowerCase()) ||
      (item.target || '').toLowerCase().includes(query.toLowerCase());
    const isTool = item.tool && !['convert', 'batch'].includes(item.tool);
    if (filterType === 'conversions') return matchesSearch && !isTool;
    if (filterType === 'tools') return matchesSearch && isTool;
    return matchesSearch;
  });

  const handleRedownload = async (item) => {
    setNotice('');
    if (!item.fileId) return;
    try {
      const name = item.convertedName || `${item.name}.${(item.target || 'pdf').toLowerCase()}`;
      const res = await downloadFile(item.fileId, name);
      triggerDownload(res.data, name);
    } catch (err) {
      setNotice(`Could not download "${item.name}": ${err.message} (files expire after 1 hour).`);
    }
  };

  const handleDelete = (historyId) => {
    setItems(removeHistoryItem(historyId));
  };

  const handleClearAll = () => {
    clearHistory();
    setItems([]);
  };

  return (
    <div className="history-page">
      <div className="history-header">
        <div>
          <h1>Conversion History</h1>
          <p>Recent conversions and PDF tool runs stored locally in your browser (files remain downloadable for 1 hour).</p>
        </div>
        {items.length > 0 && (
          <button type="button" className="btn btn-outline" onClick={handleClearAll}>
            <Trash2 size={16} /> Clear History
          </button>
        )}
      </div>

      <div className="history-controls">
        <div className="history-search">
          <Search size={16} />
          <input
            type="text"
            className="input"
            placeholder="Search by file name or format..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>

        <div className="category-pills">
          {[
            { id: 'all', label: 'All' },
            { id: 'conversions', label: 'Conversions' },
            { id: 'tools', label: 'Power Tools' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={`category-pill ${filterType === tab.id ? 'active' : ''}`}
              onClick={() => setFilterType(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {notice && (
        <div className="tool-alert tool-alert--error" style={{ marginBottom: '1.25rem' }}>
          <AlertCircle size={18} />
          <span>{notice}</span>
        </div>
      )}

      {filtered.length === 0 ? (
        <div className="history-empty-card">
          <HistoryIcon size={36} />
          <h3>No history entries yet</h3>
          <p>Convert a file or run a PDF power tool to see your recent outputs here.</p>
          <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem' }}>
            <Link to="/convert" className="btn btn-primary">Open Converter</Link>
            <Link to="/tools" className="btn btn-secondary">Open PDF Tools</Link>
          </div>
        </div>
      ) : (
        <div className="queue-table-container">
          <table className="queue-table">
            <thead>
              <tr>
                <th>FILE / TASK</th>
                <th>ROUTE</th>
                <th>SIZE</th>
                <th>TIME</th>
                <th className="text-right">ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((item) => (
                <tr key={item.historyId || item.id}>
                  <td className="file-name">{item.name || item.convertedName || 'Document'}</td>
                  <td className="format-cell">
                    {item.source || '—'} → {item.target || '—'}
                  </td>
                  <td className="format-cell">
                    {item.convertedSize ? formatFileSize(item.convertedSize) : '—'}
                  </td>
                  <td className="format-cell">{formatTimestamp(item.timestamp)}</td>
                  <td className="text-right">
                    <div className="history-row-actions">
                      {item.fileId && (
                        <button
                          type="button"
                          className="btn-download"
                          onClick={() => handleRedownload(item)}
                        >
                          <Download size={14} /> Download
                        </button>
                      )}
                      <button
                        type="button"
                        className="dropzone__file-remove"
                        onClick={() => handleDelete(item.historyId)}
                        title="Remove from history"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
