import React, { useEffect } from 'react';
import { CdnIcon } from './CdnIcon';
import { DocumentUploader } from './DocumentUploader';

interface FileUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onUploadSuccess: () => void;
}

export const FileUploadModal: React.FC<FileUploadModalProps> = ({
  isOpen,
  onClose,
  onUploadSuccess,
}) => {
  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 bg-black/50 dark:bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-white dark:bg-[#0d1322] border border-slate-200 dark:border-slate-800/90 w-full max-w-xl rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[88vh]"
      >
        {/* Minimal Header */}
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800/70 flex items-center justify-between bg-slate-50 dark:bg-[#0a0f1c]">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-center text-blue-600 dark:text-blue-400">
              <CdnIcon icon="solar:upload-minimalistic-linear" className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900 dark:text-slate-100 text-sm tracking-tight">
                Upload Documents
              </h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Index files & spreadsheets up to 50 MB each
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="w-8 h-8 rounded-lg text-slate-400 hover:text-slate-800 dark:hover:text-slate-100 hover:bg-slate-200/70 dark:hover:bg-slate-800/80 flex items-center justify-center transition-colors cursor-pointer"
          >
            <CdnIcon icon="solar:close-circle-linear" className="w-4.5 h-4.5" />
          </button>
        </div>

        {/* Scrollable Uploader Body */}
        <div className="p-5 overflow-y-auto overscroll-contain">
          <DocumentUploader
            onAllCompleted={() => {
              onUploadSuccess();
            }}
          />
        </div>

        {/* Minimal Footer */}
        <div className="px-5 py-3 border-t border-slate-200 dark:border-slate-800/70 bg-slate-50 dark:bg-[#0a0f1c] flex items-center justify-between">
          <span className="text-[11px] text-slate-500">
            Processed locally into vectors & tabular schema
          </span>
          <button
            type="button"
            onClick={onClose}
            className="h-8 px-4 text-xs font-medium text-slate-700 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white bg-white dark:bg-slate-900 hover:bg-slate-100 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700/80 rounded-lg transition-colors cursor-pointer"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
