import React, { useState, useEffect } from 'react';
import { CdnIcon } from '../components/CdnIcon';
import { renderFileIcon } from '../utils/fileIcon';
import { documentService } from '../services/documentService';
import type { DocumentItem } from '../types';
import { formatBytes, formatDate, getFileTypeBadge } from '../utils/formatters';

interface DocumentsPageProps {
  documents: DocumentItem[];
  isLoading?: boolean;
  onOpenUploadModal: () => void;
  onDeleteDocument: (id: string) => void;
  onReprocessDocument: (id: string) => void;
}

export const DocumentsPage: React.FC<DocumentsPageProps> = ({
  documents: initialDocs,
  onOpenUploadModal,
}) => {
  const [documents, setDocuments] = useState<DocumentItem[]>(initialDocs);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedFileType, setSelectedFileType] = useState<string>('all');
  const [selectedStatus, setSelectedStatus] = useState<string>('all');
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [reprocessingId, setReprocessingId] = useState<string | null>(null);

  const fetchDocuments = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = {};
      if (selectedStatus !== 'all') params.status = selectedStatus;
      if (selectedFileType !== 'all') params.file_type = selectedFileType;

      const data = await documentService.listDocuments(params);
      setDocuments(data);
    } catch (err: any) {
      setError(err.response?.data?.message || err.message || 'Failed to fetch documents from server.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, [selectedFileType, selectedStatus]);

  const handleDelete = async (docId: string, filename: string) => {
    if (!window.confirm(`Are you sure you want to delete "${filename}" and purge all its vectors from Qdrant?`)) {
      return;
    }

    setDeletingId(docId);
    try {
      await documentService.deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
    } catch (err: any) {
      alert(`Failed to delete document: ${err.response?.data?.message || err.message}`);
    } finally {
      setDeletingId(null);
    }
  };

  const handleReprocess = async (docId: string) => {
    setReprocessingId(docId);
    try {
      await documentService.processDocument(docId);
      await fetchDocuments();
    } catch (err: any) {
      alert(`Failed to reprocess document: ${err.response?.data?.message || err.message}`);
    } finally {
      setReprocessingId(null);
    }
  };

  // Client-side search query filtering
  const filteredDocs = documents.filter((doc) =>
    doc.original_filename.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Storage and summary calculations
  const totalSizeBytes = documents.reduce((acc, doc) => acc + (doc.file_size || 0), 0);
  const completedDocsCount = documents.filter((d) => d.status === 'completed').length;
  const totalPages = documents.reduce((acc, doc) => acc + (doc.page_count || 0), 0);

  const getFileIcon = (filename: string) => renderFileIcon(filename, 'w-4 h-4');

  const getStatusBadge = (status: string, errorMsg?: string) => {
    switch (status.toLowerCase()) {
      case 'completed':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
            <CdnIcon icon="solar:check-circle-bold" className="w-3.5 h-3.5" />
            Completed
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-500/10 border border-blue-500/20 text-blue-400">
            <CdnIcon icon="solar:refresh-circle-linear" className="w-3.5 h-3.5 animate-spin" />
            Processing
          </span>
        );
      case 'failed':
        return (
          <span
            title={errorMsg || 'Processing failed'}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/10 border border-rose-500/20 text-rose-400 cursor-help"
          >
            <CdnIcon icon="solar:danger-triangle-bold" className="w-3.5 h-3.5" />
            Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/10 border border-amber-500/20 text-amber-400">
            <CdnIcon icon="solar:clock-circle-linear" className="w-3.5 h-3.5" />
            Uploaded
          </span>
        );
    }
  };

  return (
    <div className="flex-1 p-6 md:p-8 overflow-y-auto max-w-7xl mx-auto w-full space-y-6">
      {/* Top Banner & Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-slate-900/60 border border-slate-800/80 p-6 rounded-2xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-100 tracking-tight">Document Management</h2>
            <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
              PostgreSQL + Qdrant
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            DocMind.AI knowledge base supporting PDF, DOCX, XLSX, XLS, CSV, TXT, JSON, MD, and PPTX.
          </p>
        </div>

        <button
          onClick={onOpenUploadModal}
          className="inline-flex items-center justify-center gap-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-semibold py-2.5 px-5 rounded-xl shadow-lg shadow-blue-600/20 transition-all active:scale-[0.98]"
        >
          <CdnIcon icon="solar:cloud-upload-bold-duotone" className="w-4 h-4" />
          Upload Documents
        </button>
      </div>

      {/* Metrics Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-slate-900/60 border border-slate-800/80 p-4 rounded-xl space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Total Documents</span>
            <CdnIcon icon="solar:database-bold-duotone" className="w-4 h-4 text-blue-400" />
          </div>
          <p className="text-xl font-bold text-slate-100">{documents.length}</p>
          <span className="text-[10px] text-slate-500">{completedDocsCount} indexed in Qdrant</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800/80 p-4 rounded-xl space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Storage Consumed</span>
            <CdnIcon icon="solar:server-square-bold-duotone" className="w-4 h-4 text-indigo-400" />
          </div>
          <p className="text-xl font-bold text-slate-100">{formatBytes(totalSizeBytes)}</p>
          <span className="text-[10px] text-slate-500">Raw binaries in storage</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800/80 p-4 rounded-xl space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Pages & Units</span>
            <CdnIcon icon="solar:layers-bold-duotone" className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="text-xl font-bold text-slate-100">{totalPages}</p>
          <span className="text-[10px] text-slate-500">Pages, sheets & slides</span>
        </div>

        <div className="bg-slate-900/60 border border-slate-800/80 p-4 rounded-xl space-y-1">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Vector Status</span>
            <CdnIcon icon="solar:stars-minimalistic-bold-duotone" className="w-4 h-4 text-amber-400" />
          </div>
          <p className="text-xl font-bold text-slate-100">1024-D</p>
          <span className="text-[10px] text-slate-500">BAAI/bge-m3 dense</span>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="bg-rose-500/10 border border-rose-500/20 text-rose-400 p-4 rounded-xl text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CdnIcon icon="solar:danger-circle-bold" className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={fetchDocuments}
            className="px-3 py-1 bg-rose-500/20 hover:bg-rose-500/30 rounded-lg text-rose-300 font-semibold"
          >
            Retry
          </button>
        </div>
      )}

      {/* Controls & Filter Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/40 border border-slate-800/80 p-4 rounded-2xl">
        {/* Search */}
        <div className="relative flex-1 max-w-sm">
          <CdnIcon icon="solar:magnifier-linear" className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by filename..."
            className="w-full bg-slate-950/80 border border-slate-800 rounded-xl pl-10 pr-4 py-2 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
        </div>

        {/* Dropdown Filters */}
        <div className="flex flex-wrap items-center gap-3">
          {/* File Type Filter */}
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <CdnIcon icon="solar:filter-linear" className="w-3.5 h-3.5" />
            <select
              value={selectedFileType}
              onChange={(e) => setSelectedFileType(e.target.value)}
              className="bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
            >
              <option value="all">All Formats</option>
              <option value="pdf">PDF (.pdf)</option>
              <option value="docx">DOCX (.docx)</option>
              <option value="xlsx">Excel (.xlsx)</option>
              <option value="xls">Excel Legacy (.xls)</option>
              <option value="csv">CSV (.csv)</option>
              <option value="json">JSON (.json)</option>
              <option value="md">Markdown (.md)</option>
              <option value="pptx">PowerPoint (.pptx)</option>
              <option value="txt">Plain Text (.txt)</option>
            </select>
          </div>

          {/* Status Filter */}
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
            >
              <option value="all">All Statuses</option>
              <option value="completed">Completed</option>
              <option value="processing">Processing</option>
              <option value="pending">Uploaded / Pending</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          {/* Refresh Button */}
          <button
            onClick={fetchDocuments}
            disabled={isLoading}
            className="p-2 rounded-xl bg-slate-950/80 border border-slate-800 hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
            title="Refresh document list"
          >
            <CdnIcon icon="solar:refresh-circle-linear" className={`w-4 h-4 ${isLoading ? 'animate-spin text-blue-400' : ''}`} />
          </button>
        </div>
      </div>

      {/* Main Documents Table */}
      <div className="bg-slate-900/40 border border-slate-800/80 rounded-2xl overflow-hidden shadow-xl">
        {isLoading ? (
          /* Loading Skeleton */
          <div className="divide-y divide-slate-800/60 p-6 space-y-4">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="flex items-center justify-between py-3 animate-pulse">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-slate-800" />
                  <div className="space-y-1.5">
                    <div className="w-44 h-3 bg-slate-800 rounded" />
                    <div className="w-24 h-2.5 bg-slate-800/60 rounded" />
                  </div>
                </div>
                <div className="w-20 h-5 bg-slate-800 rounded-full" />
              </div>
            ))}
          </div>
        ) : filteredDocs.length === 0 ? (
          /* Empty State */
          <div className="text-center py-16 px-4 space-y-4">
            <div className="w-14 h-14 rounded-2xl bg-slate-800/60 border border-slate-700 flex items-center justify-center mx-auto text-slate-400 shadow-inner">
              <CdnIcon icon="solar:database-bold-duotone" className="w-7 h-7" />
            </div>
            <div className="space-y-1 max-w-md mx-auto">
              <h4 className="text-sm font-bold text-slate-200">No documents found</h4>
              <p className="text-xs text-slate-400">
                {searchQuery || selectedFileType !== 'all' || selectedStatus !== 'all'
                  ? 'No documents match your active filter criteria. Try clearing your filters.'
                  : 'Upload PDF, Word, Excel, CSV, PPTX, or JSON files to start building your knowledge base.'}
              </p>
            </div>
            <button
              onClick={onOpenUploadModal}
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold py-2 px-4 rounded-xl shadow-md transition-all active:scale-98"
            >
              <CdnIcon icon="solar:cloud-upload-bold-duotone" className="w-4 h-4" />
              Upload your first document
            </button>
          </div>
        ) : (
          /* Data Table */
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950/60 border-b border-slate-800 text-slate-400 uppercase tracking-wider text-[10px] font-bold">
                <tr>
                  <th className="py-3.5 px-4">Filename</th>
                  <th className="py-3.5 px-4">Type</th>
                  <th className="py-3.5 px-4">Size</th>
                  <th className="py-3.5 px-4">Pages / Sheets</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Uploaded</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-normal">
                {filteredDocs.map((doc) => {
                  const badge = getFileTypeBadge(doc.file_type);
                  const isDeleting = deletingId === doc.id;
                  const isReprocessing = reprocessingId === doc.id;
                  const errorMsg = doc.file_metadata?.error;

                  return (
                    <tr key={doc.id} className="hover:bg-slate-900/80 transition-colors">
                      {/* Filename */}
                      <td className="py-3.5 px-4 font-medium text-slate-100 flex items-center gap-2.5 truncate max-w-xs">
                        {getFileIcon(doc.original_filename)}
                        <span className="truncate" title={doc.original_filename}>
                          {doc.original_filename}
                        </span>
                      </td>

                      {/* File Type */}
                      <td className="py-3.5 px-4">
                        <span className={`px-2 py-0.5 rounded border text-[10px] font-bold ${badge.bg}`}>
                          {badge.label}
                        </span>
                      </td>

                      {/* Size */}
                      <td className="py-3.5 px-4 text-slate-400 font-mono text-[11px]">
                        {formatBytes(doc.file_size)}
                      </td>

                      {/* Pages / Units */}
                      <td className="py-3.5 px-4 text-slate-400">
                        {doc.page_count !== null && doc.page_count !== undefined ? (
                          <span className="font-medium text-slate-300">{doc.page_count} units</span>
                        ) : (
                          '—'
                        )}
                      </td>

                      {/* Status */}
                      <td className="py-3.5 px-4">{getStatusBadge(doc.status, errorMsg)}</td>

                      {/* Upload Date */}
                      <td className="py-3.5 px-4 text-slate-400 text-[11px] whitespace-nowrap">
                        {formatDate(doc.created_at)}
                      </td>

                      {/* Actions */}
                      <td className="py-3.5 px-4 text-right space-x-1 whitespace-nowrap">
                        <button
                          onClick={() => handleReprocess(doc.id)}
                          disabled={isReprocessing || doc.status === 'processing'}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-blue-400 hover:bg-slate-800 transition-colors disabled:opacity-40"
                          title="Re-process Embeddings"
                        >
                          <CdnIcon icon="solar:refresh-circle-linear" className={`w-3.5 h-3.5 ${isReprocessing ? 'animate-spin text-blue-400' : ''}`} />
                        </button>
                        <button
                          onClick={() => handleDelete(doc.id, doc.original_filename)}
                          disabled={isDeleting}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition-colors disabled:opacity-40"
                          title="Delete Document"
                        >
                          <CdnIcon icon="solar:trash-bin-trash-linear" className={`w-3.5 h-3.5 ${isDeleting ? 'animate-spin text-rose-400' : ''}`} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
