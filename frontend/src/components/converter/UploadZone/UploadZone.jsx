/* ============================================================
   UploadZone Component — PDFtool
   Drag & drop file upload with reordering & PDF inspect trigger
   ============================================================ */

import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { UploadCloud, File, X, Plus, ArrowUp, ArrowDown, Eye } from 'lucide-react';
import { formatFileSize, getFileExtension } from '../../../utils/helpers';
import { MAX_FILE_SIZE } from '../../../utils/formats';
import './UploadZone.css';

export default function UploadZone({
  files = [],
  onFilesChange,
  multiple = false,
  maxFiles = 20,
  accept = undefined,
  reorderable = false,
  onInspect = null,
  helperText = '',
}) {
  const [rejectionMessage, setRejectionMessage] = useState('');

  const onDrop = useCallback(
    (acceptedFiles, rejectedFiles) => {
      if (rejectedFiles?.length > 0) {
        const firstErr = rejectedFiles[0]?.errors?.[0]?.message || 'File was rejected';
        setRejectionMessage(firstErr);
      } else {
        setRejectionMessage('');
      }

      if (acceptedFiles.length === 0) return;

      if (multiple) {
        const merged = [...files, ...acceptedFiles].slice(0, maxFiles);
        onFilesChange(merged);
      } else {
        onFilesChange([acceptedFiles[0]]);
      }
    },
    [files, multiple, maxFiles, onFilesChange]
  );

  const removeFile = (index) => {
    setRejectionMessage('');
    onFilesChange(files.filter((_, i) => i !== index));
  };

  const moveFile = (index, direction) => {
    const targetIdx = index + direction;
    if (targetIdx < 0 || targetIdx >= files.length) return;
    const next = [...files];
    [next[index], next[targetIdx]] = [next[targetIdx], next[index]];
    onFilesChange(next);
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept,
    multiple,
    maxSize: MAX_FILE_SIZE,
    maxFiles: multiple ? maxFiles : 1,
  });

  const hasFiles = files.length > 0;

  return (
    <div>
      {!hasFiles ? (
        <div
          {...getRootProps()}
          className={`dropzone ${isDragActive ? 'dropzone--active' : ''}`}
        >
          <input {...getInputProps()} />
          <div className="dropzone__icon">
            <UploadCloud size={28} />
          </div>
          <p className="dropzone__title">
            {isDragActive ? 'Drop your files here' : 'Drag & drop your file here'}
          </p>
          <p className="dropzone__subtitle">
            or <span className="dropzone__browse">browse</span> from your computer
            <br />
            {helperText ? `${helperText} · ` : ''}Max {formatFileSize(MAX_FILE_SIZE)} per file
          </p>
        </div>
      ) : (
        <div className="dropzone dropzone--has-file">
          <div className="dropzone__files-list">
            {files.map((file, index) => {
              const ext = getFileExtension(file.name);
              return (
                <div key={`${file.name}-${file.size}-${index}`} className="dropzone__file">
                  <div className="dropzone__file-icon">
                    <File size={20} />
                  </div>
                  <div className="dropzone__file-info">
                    <div className="dropzone__file-name">{file.name}</div>
                    <div className="dropzone__file-meta">
                      {ext ? ext.toUpperCase() : 'FILE'} · {formatFileSize(file.size)}
                    </div>
                  </div>

                  <div className="dropzone__file-actions">
                    {onInspect && ext === 'pdf' && (
                      <button
                        type="button"
                        className="dropzone__action-btn"
                        onClick={() => onInspect(file)}
                        title="Preview & inspect PDF"
                      >
                        <Eye size={14} />
                      </button>
                    )}

                    {reorderable && files.length > 1 && (
                      <>
                        <button
                          type="button"
                          className="dropzone__action-btn"
                          onClick={() => moveFile(index, -1)}
                          disabled={index === 0}
                          title="Move up"
                        >
                          <ArrowUp size={14} />
                        </button>
                        <button
                          type="button"
                          className="dropzone__action-btn"
                          onClick={() => moveFile(index, 1)}
                          disabled={index === files.length - 1}
                          title="Move down"
                        >
                          <ArrowDown size={14} />
                        </button>
                      </>
                    )}

                    <button
                      type="button"
                      className="dropzone__file-remove"
                      onClick={() => removeFile(index)}
                      title="Remove file"
                    >
                      <X size={14} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          {multiple && files.length < maxFiles && (
            <button type="button" {...getRootProps()} className="dropzone__add-more">
              <input {...getInputProps()} />
              <Plus size={16} />
              Add more files ({files.length}/{maxFiles})
            </button>
          )}
        </div>
      )}

      {rejectionMessage && (
        <p className="dropzone__error" role="alert">
          {rejectionMessage}
        </p>
      )}
    </div>
  );
}
