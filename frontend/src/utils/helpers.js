/* ============================================================
   Utility helpers — PDFtool
   ============================================================ */

export const formatFileSize = (bytes) => {
  if (!bytes || bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(i > 0 ? 1 : 0)} ${units[i]}`;
};

export const getFileExtension = (filename) => {
  return filename?.split('.').pop()?.toLowerCase() || '';
};

export const generateId = () => {
  return `${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
};

export const formatTimestamp = (isoString) => {
  if (!isoString) return '';
  return new Date(isoString).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

/* ── Conversion history (localStorage) ── */
const HISTORY_KEY = 'pdftool_history';
const MAX_HISTORY = 50;

export const saveToHistory = (entry) => {
  const history = getHistory();
  history.unshift({
    ...entry,
    historyId: generateId(),
    timestamp: entry.timestamp || new Date().toISOString(),
  });
  localStorage.setItem(HISTORY_KEY, JSON.stringify(history.slice(0, MAX_HISTORY)));
};

export const getHistory = () => {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
  } catch {
    return [];
  }
};

export const removeHistoryItem = (historyId) => {
  const next = getHistory().filter((item) => item.historyId !== historyId);
  localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
  return next;
};

export const clearHistory = () => {
  localStorage.setItem(HISTORY_KEY, '[]');
};

/* ── Theme persistence ── */
const THEME_KEY = 'pdftool_theme';

export const getStoredTheme = () => {
  const stored = localStorage.getItem(THEME_KEY);
  return stored === 'light' ? 'light' : 'dark';
};

export const setStoredTheme = (theme) => {
  const safeTheme = theme === 'light' ? 'light' : 'dark';
  localStorage.setItem(THEME_KEY, safeTheme);
  document.documentElement.setAttribute('data-theme', safeTheme);
};
