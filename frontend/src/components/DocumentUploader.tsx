import React, { useState, useRef } from 'react';
import {
  UploadCloud,
  FileText,
  FileSpreadsheet,
  Presentation,
  FileCode,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Trash2,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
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
  const fileInputRef = useRef<HTMLInputElement>(null);

  const getFileIcon = (filename: string) => {
    const ext = filename.split('.').pop()?.toLowerCase() || '';
    if (['xlsx', 'xls', 'csv'].includes(ext)) {
      return <FileSpreadsheet className="w-5 h-5 text-emerald-400" />;
    }
    if (ext === 'pptx') {
      return <Presentation className="w-5 h-5 text-orange-400" />;
    }
    if (ext === 'json') {
      return <FileCode className="w-5 h-5 text-amber-400" />;
    }
    return <FileText className="w-5 h-5 text-blue-400" />;
  };

  const handleAddFiles = (files: FileList | File[]) => {
    const newItems: UploadQueueItem[] = [];
    const filesArray = Array.from(files);

    for (const file of filesArray) {
      const ext = file.name.split('.').pop()?.toLowerCase() || '';
      if (!SUPPORTED_EXTENSIONS.includes(ext)) {
        alert(`File format ".${ext}" is not supported. Supported formats: ${SUPPORTED_EXTENSIONS.join(', ')}`);
        continue;
      }
      if (file.size > 52428800) {
        alert(`File "${file.name}" exceeds the 50MB maximum size limit.`);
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
      // 1. Stage: Uploading to POST /api/v1/documents/upload
      setQueue((prev) =>
        prev.map((q) => (q.id === item.id ? { ...q, status: 'uploading', uploadProgress: 40 } : q))
      );

      try {
        const uploadRes = await documentService.uploadFiles([item.file]);
        const docRecord = Array.isArray(uploadRes) ? uploadRes[0] : uploadRes;
        const docId = docRecord.document_id;

        // 2. Stage: Uploaded
        setQueue((prev) =>
          prev.map((q) =>
            q.id === item.id
              ? { ...q, status: 'uploaded', documentId: docId, uploadProgress: 75 }
              : q
          )
        );

        // 3. Stage: Processing Embeddings & Vectorizing to POST /api/v1/documents/{id}/process
        setQueue((prev) =>
          prev.map((q) => (q.id === item.id ? { ...q, status: 'processing', uploadProgress: 90 } : q))
        );

        const processRes = await documentService.processDocument(docId);

        if (processRes.status === 'completed') {
          // 4. Stage: Completed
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
          // Failed in parser/embedding step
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
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
            <CheckCircle2 className="w-3.5 h-3.5" />
            Completed
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-indigo-500/10 border border-indigo-500/30 text-indigo-400">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            Vectorizing...
          </span>
        );
      case 'uploaded':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-blue-500/10 border border-blue-500/30 text-blue-400">
            <RefreshCw className="w-3.5 h-3.5 animate-spin" />
            Uploaded
          </span>
        );
      case 'uploading':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-sky-500/10 border border-sky-500/30 text-sky-400">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            Uploading...
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-bold bg-rose-500/10 border border-rose-500/30 text-rose-400">
            <AlertCircle className="w-3.5 h-3.5" />
            Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-800 text-slate-400">
            Ready to Upload
          </span>
        );
    }
  };

  const pendingCount = queue.filter((q) => q.status === 'pending' || q.status === 'failed').length;
  const completedCount = queue.filter((q) => q.status === 'completed').length;

  return (
    <div className="w-full space-y-6">
      {/* Dropzone Container */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`relative border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all flex flex-col items-center justify-center gap-3 group ${
          isDragging
            ? 'border-blue-500 bg-blue-500/10 scale-[1.01]'
            : 'border-slate-700/80 hover:border-blue-500/60 bg-slate-950/60 hover:bg-slate-900/80'
        }`}
      >
        <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-blue-600/20 to-indigo-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400 group-hover:scale-110 transition-transform shadow-lg shadow-blue-500/10">
          <UploadCloud className="w-7 h-7" />
        </div>

        <div className="space-y-1">
          <p className="text-sm font-semibold text-slate-100">
            Drag & drop files here, or <span className="text-blue-400 underline font-bold">browse your computer</span>
          </p>
          <p className="text-xs text-slate-400">
            Supports multiple file uploads up to 50MB per file
          </p>
        </div>

        {/* Supported File Formats Badges */}
        <div className="flex flex-wrap items-center justify-center gap-1.5 pt-2 max-w-xl">
          {SUPPORTED_EXTENSIONS.map((ext) => {
            const badge = getFileTypeBadge(ext);
            return (
              <span
                key={ext}
                className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded-md border ${badge.bg}`}
              >
                {badge.label}
              </span>
            );
          })}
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

      {/* Upload Queue Section */}
      {queue.length > 0 && (
        <div className="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-5 space-y-4 shadow-xl">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                Upload & Processing Queue ({queue.length})
              </span>
              {completedCount > 0 && (
                <span className="text-xs text-emerald-400 font-semibold">
                  • {completedCount} indexed
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setQueue([])}
                disabled={isProcessingQueue}
                className="text-xs text-slate-400 hover:text-slate-200 px-3 py-1.5 rounded-lg hover:bg-slate-800 transition-colors disabled:opacity-50"
              >
                Clear Queue
              </button>

              {pendingCount > 0 && (
                <button
                  onClick={startUploadAndIngestion}
                  disabled={isProcessingQueue}
                  className="inline-flex items-center gap-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold py-1.5 px-4 rounded-xl shadow-lg shadow-blue-600/30 transition-all disabled:opacity-50 active:scale-98"
                >
                  {isProcessingQueue ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-3.5 h-3.5" />
                      Upload & Ingest ({pendingCount})
                    </>
                  )}
                </button>
              )}
            </div>
          </div>

          {/* Queue Items List */}
          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {queue.map((item) => {
              const badge = getFileTypeBadge(item.type);
              return (
                <div
                  key={item.id}
                  className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-3.5 space-y-2 transition-all"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      {getFileIcon(item.name)}
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-semibold text-slate-100 truncate">
                            {item.name}
                          </span>
                          <span className={`text-[9px] font-bold px-1.5 py-0.2 rounded border ${badge.bg}`}>
                            {badge.label}
                          </span>
                        </div>
                        <span className="text-[11px] text-slate-400 block">
                          {formatBytes(item.size)}
                          {item.totalChunks !== undefined && (
                            <span className="text-slate-300 font-medium ml-2">
                              • {item.totalChunks} chunks vectorized
                            </span>
                          )}
                          {item.pageCount ? ` • ${item.pageCount} units` : ''}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 flex-shrink-0">
                      {getStatusBadge(item)}

                      {!isProcessingQueue && (item.status === 'pending' || item.status === 'failed') && (
                        <button
                          onClick={() => removeQueueItem(item.id)}
                          className="p-1 rounded text-slate-500 hover:text-rose-400 hover:bg-slate-800 transition-colors"
                          title="Remove file"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Processing Animation — replaces plain progress bar for active/completed/failed items */}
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
