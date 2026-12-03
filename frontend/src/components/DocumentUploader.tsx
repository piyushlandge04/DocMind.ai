import React, { useState, useRef } from 'react';
import { CdnIcon } from './CdnIcon';
import { renderFileIcon } from '../utils/fileIcon';
import { documentService } from '../services/documentService';
import { formatBytes, getFileTypeBadge } from '../utils/formatters';
import { DocumentProcessingAnimation } from './DocumentProcessingAnimation';

export interface UploadQueueItem {
  id: string;
  file: File;
  name: string;
  size: number;
  type: string;
  uploadProgress: number;
  status: 'pending' | 'uploading' | 'uploaded' | 'processing' | 'completed' | 'failed';
  documentId?: string;
  totalChunks?: number;
  pageCount?: number | null;
  errorMessage?: string;
}

interface DocumentUploaderProps {
  onAllCompleted?: () => void;
}

const SUPPORTED_EXTENSIONS = ['pdf', 'docx', 'xlsx', 'xls', 'csv', 'txt', 'json', 'md', 'pptx'];

export const DocumentUploader: React.FC<DocumentUploaderProps> = ({
  onAllCompleted,
}) => {
  const [queue, setQueue] = useState<UploadQueueItem[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessingQueue, setIsProcessingQueue] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleAddFiles = (files: FileList | File[]) => {
    setValidationError(null);
    const newItems: UploadQueueItem[] = [];
    const filesArray = Array.from(files);

    for (const file of filesArray) {
      const ext = file.name.split('.').pop()?.toLowerCase() || '';
      if (!SUPPORTED_EXTENSIONS.includes(ext)) {
        setValidationError(
          `Unsupported format ".${ext || 'unknown'}". Allowed: ${SUPPORTED_EXTENSIONS.join(', ').toUpperCase()}.`
        );
        continue;
      }
      if (file.size > 52428800) {
        setValidationError(`"${file.name}" exceeds the 50 MB per-file size limit.`);
        continue;
      }

      newItems.push({
        id: `${file.name}-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`,
        file,
        name: file.name,
        size: file.size,
        type: ext,
        uploadProgress: 0,
        status: 'pending',
      });
    }

    if (newItems.length > 0) {
      setQueue((prev) => [...prev, ...newItems]);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleAddFiles(e.dataTransfer.files);
    }
  };

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      handleAddFiles(e.target.files);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const removeQueueItem = (id: string) => {
    setQueue((prev) => prev.filter((item) => item.id !== id));
  };

  const startUploadAndIngestion = async () => {
    if (queue.length === 0 || isProcessingQueue) return;
    setIsProcessingQueue(true);

    const pendingItems = queue.filter((item) => item.status === 'pending' || item.status === 'failed');

    for (const item of pendingItems) {
      setQueue((prev) =>
        prev.map((q) => (q.id === item.id ? { ...q, status: 'uploading', uploadProgress: 40 } : q))
      );

      try {
        const uploadRes = await documentService.uploadFiles([item.file]);
        const docRecord = Array.isArray(uploadRes) ? uploadRes[0] : uploadRes;
        const docId = docRecord.document_id;

        setQueue((prev) =>
          prev.map((q) =>
            q.id === item.id
              ? { ...q, status: 'uploaded', documentId: docId, uploadProgress: 75 }
              : q
          )
        );

        setQueue((prev) =>
          prev.map((q) => (q.id === item.id ? { ...q, status: 'processing', uploadProgress: 90 } : q))
        );

        const processRes = await documentService.processDocument(docId);

        if (processRes.status === 'completed') {
          setQueue((prev) =>
            prev.map((q) =>
              q.id === item.id
                ? {
                    ...q,
                    status: 'completed',
                    uploadProgress: 100,
                    totalChunks: processRes.total_chunks,
                    pageCount: processRes.page_count,
                  }
                : q
            )
          );
        } else {
          setQueue((prev) =>
            prev.map((q) =>
              q.id === item.id
                ? {
                    ...q,
                    status: 'failed',
                    errorMessage: processRes.error || 'Ingestion processing failed',
                  }
                : q
            )
          );
        }
      } catch (err: any) {
        const errorMsg = err.response?.data?.message || err.message || 'Upload failed';
        setQueue((prev) =>
          prev.map((q) => (q.id === item.id ? { ...q, status: 'failed', errorMessage: errorMsg } : q))
        );
      }
    }

    setIsProcessingQueue(false);
    if (onAllCompleted) {
      onAllCompleted();
    }
  };

  const getStatusBadge = (item: UploadQueueItem) => {
    switch (item.status) {
      case 'completed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-emerald-500/10 border border-emerald-500/25 text-emerald-400">
            <CdnIcon icon="solar:check-circle-bold" className="w-3 h-3" />
            Indexed
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-indigo-500/10 border border-indigo-500/25 text-indigo-400">
            <CdnIcon icon="solar:refresh-circle-linear" className="w-3 h-3 animate-spin" />
            Vectorizing
          </span>
        );
      case 'uploaded':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-blue-500/10 border border-blue-500/25 text-blue-400">
            <CdnIcon icon="solar:refresh-circle-linear" className="w-3 h-3 animate-spin" />
            Uploaded
          </span>
        );
      case 'uploading':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-sky-500/10 border border-sky-500/25 text-sky-400">
            <CdnIcon icon="solar:refresh-circle-linear" className="w-3 h-3 animate-spin" />
            Uploading
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-rose-500/10 border border-rose-500/25 text-rose-400">
            <CdnIcon icon="solar:danger-circle-bold" className="w-3 h-3" />
            Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-800/90 text-slate-400 border border-slate-700/60">
            Ready to Upload
          </span>
        );
    }
  };

  const pendingCount = queue.filter((q) => q.status === 'pending' || q.status === 'failed').length;
  const completedCount = queue.filter((q) => q.status === 'completed').length;

  return (
    <div className="w-full space-y-4">
      {/* Inline Validation Alert */}
      {validationError && (
        <div className="flex items-center justify-between gap-2 px-3 py-2 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">
          <span className="flex items-center gap-2">
            <CdnIcon icon="solar:danger-triangle-linear" className="w-4 h-4 text-rose-400 flex-shrink-0" />
            {validationError}
          </span>
          <button
            type="button"
            onClick={() => setValidationError(null)}
            className="text-rose-400 hover:text-rose-200 cursor-pointer"
          >
            <CdnIcon icon="solar:close-circle-linear" className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Minimal Dropzone Surface */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`relative border border-dashed rounded-xl px-6 py-7 text-center cursor-pointer transition-all flex flex-col items-center justify-center gap-3 group ${
          isDragging
            ? 'border-blue-500 dark:border-blue-400 bg-blue-50 dark:bg-blue-500/10'
            : 'border-slate-300 dark:border-slate-700/80 hover:border-slate-400 dark:hover:border-slate-500 bg-slate-50/70 dark:bg-slate-950/50 hover:bg-slate-100/70 dark:hover:bg-slate-900/60'
        }`}
      >
        <div className="w-11 h-11 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-center text-slate-600 dark:text-slate-300 group-hover:text-blue-600 dark:group-hover:text-blue-400 group-hover:border-slate-300 dark:group-hover:border-slate-700 transition-colors">
          <CdnIcon icon="solar:cloud-upload-linear" className="w-5 h-5" />
        </div>

        <div className="space-y-1">
          <p className="text-sm font-medium text-slate-800 dark:text-slate-100">
            Drag & drop files here, or{' '}
            <span className="text-blue-600 dark:text-blue-400 hover:text-blue-500 dark:hover:text-blue-300 underline underline-offset-2 font-semibold">
              browse your computer
            </span>
          </p>
          <p className="text-xs text-slate-500">
            Multiple files supported · Max 50 MB per file
          </p>
        </div>

        {/* Clean Monochrome Extension Chips */}
        <div className="flex flex-wrap items-center justify-center gap-1.5 pt-1">
          {SUPPORTED_EXTENSIONS.map((ext) => (
            <span
              key={ext}
              className="text-[10px] font-medium uppercase tracking-wide px-2 py-0.5 rounded bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400"
            >
              {ext.toUpperCase()}
            </span>
          ))}
        </div>

        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.xlsx,.xls,.csv,.txt,.json,.md,.pptx"
          className="hidden"
          onChange={handleFileInputChange}
        />
      </div>

      {/* Minimal Queue Panel */}
      {queue.length > 0 && (
        <div className="bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                Queue ({queue.length})
              </span>
              {completedCount > 0 && (
                <span className="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
                  · {completedCount} indexed
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setQueue([])}
                disabled={isProcessingQueue}
                className="text-xs text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200 px-2.5 py-1 rounded-lg hover:bg-slate-200/70 dark:hover:bg-slate-800/80 transition-colors disabled:opacity-50 cursor-pointer"
              >
                Clear
              </button>

              {pendingCount > 0 && (
                <button
                  type="button"
                  onClick={startUploadAndIngestion}
                  disabled={isProcessingQueue}
                  className="h-8 px-3.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white dark:bg-slate-100 dark:hover:bg-white dark:text-slate-950 text-xs font-medium inline-flex items-center gap-1.5 transition-colors disabled:opacity-50 cursor-pointer"
                >
                  {isProcessingQueue ? (
                    <>
                      <CdnIcon icon="solar:refresh-circle-linear" className="w-3.5 h-3.5 animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      <CdnIcon icon="solar:upload-minimalistic-linear" className="w-3.5 h-3.5" />
                      Upload & Ingest ({pendingCount})
                    </>
                  )}
                </button>
              )}
            </div>
          </div>

          <div className="space-y-2 max-h-64 overflow-y-auto overscroll-contain pr-0.5">
            {queue.map((item) => {
              const badge = getFileTypeBadge(item.type);
              return (
                <div
                  key={item.id}
                  className="bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800/80 rounded-lg p-3 space-y-2"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5 min-w-0">
                      {renderFileIcon(item.name, 'w-4.5 h-4.5 flex-shrink-0')}
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-medium text-slate-900 dark:text-slate-100 truncate">
                            {item.name}
                          </span>
                          <span className={`text-[9px] font-semibold px-1.5 py-0.5 rounded border ${badge.bg}`}>
                            {badge.label}
                          </span>
                        </div>
                        <span className="text-[11px] text-slate-500 dark:text-slate-400 block">
                          {formatBytes(item.size)}
                          {item.totalChunks !== undefined && (
                            <span className="text-slate-700 dark:text-slate-300 ml-1.5">
                              · {item.totalChunks} chunks
                            </span>
                          )}
                          {item.pageCount ? ` · ${item.pageCount} units` : ''}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 flex-shrink-0">
                      {getStatusBadge(item)}

                      {!isProcessingQueue && (item.status === 'pending' || item.status === 'failed') && (
                        <button
                          type="button"
                          onClick={() => removeQueueItem(item.id)}
                          className="p-1 rounded text-slate-400 dark:text-slate-500 hover:text-rose-600 dark:hover:text-rose-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
                          title="Remove file"
                        >
                          <CdnIcon icon="solar:trash-bin-trash-linear" className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  <DocumentProcessingAnimation item={item} />
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
