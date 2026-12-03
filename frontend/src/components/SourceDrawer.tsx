import React from 'react';
import { CdnIcon } from './CdnIcon';
import type { ChatSource } from '../types';
import { getFileTypeBadge } from '../utils/formatters';

interface SourceDrawerProps {
  source: ChatSource | null;
  onClose: () => void;
}

export const SourceDrawer: React.FC<SourceDrawerProps> = ({ source, onClose }) => {
  if (!source) return null;

  const ext = source.filename.split('.').pop()?.toLowerCase() || 'doc';
  const badge = getFileTypeBadge(ext);
  const scorePercent = Math.round(source.score * 100);

  return (
    <div className="fixed inset-0 z-50 overflow-hidden bg-black/40 dark:bg-black/60 backdrop-blur-xs flex justify-end animate-fadeIn">
      <div className="w-full max-w-md bg-white dark:bg-slate-900 border-l border-slate-200 dark:border-slate-800 h-full flex flex-col shadow-2xl animate-slideLeft">
        {/* Header */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50 dark:bg-slate-950/50">
          <div className="flex items-center gap-2">
            <span className={`text-xs px-2 py-0.5 rounded border font-semibold ${badge.bg}`}>
              {badge.label}
            </span>
            <h3 className="font-semibold text-sm text-slate-900 dark:text-slate-200 truncate max-w-[240px]">
              {source.filename}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          >
            <CdnIcon icon="solar:close-circle-linear" className="w-4 h-4" />
          </button>
        </div>

        {/* Content Details */}
        <div className="p-6 space-y-6 flex-1 overflow-y-auto">
          {/* Similarity Score Card */}
          <div className="bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800/80 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                <CdnIcon icon="solar:shield-check-bold-duotone" className="w-4 h-4 text-indigo-500 dark:text-indigo-400" />
                Retrieval Relevance
              </span>
              <span className="font-bold text-indigo-600 dark:text-indigo-400">{scorePercent}% Match</span>
            </div>
            <div className="w-full bg-slate-200 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
              <div
                className="bg-gradient-to-r from-blue-500 to-indigo-500 h-full rounded-full transition-all duration-500"
                style={{ width: `${scorePercent}%` }}
              />
            </div>
          </div>

          {/* Location Metadata Grid */}
          <div className="grid grid-cols-2 gap-3 text-xs">
            {source.page && (
              <div className="bg-slate-50 dark:bg-slate-950/60 p-3 rounded-xl border border-slate-200 dark:border-slate-800/60">
                <span className="text-slate-500 block">Page Number</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200 text-sm">Page {source.page}</span>
              </div>
            )}
            {source.sheet && (
              <div className="bg-slate-50 dark:bg-slate-950/60 p-3 rounded-xl border border-slate-200 dark:border-slate-800/60">
                <span className="text-slate-500 block">Worksheet</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200 text-sm">{source.sheet}</span>
              </div>
            )}
            {source.row && (
              <div className="bg-slate-50 dark:bg-slate-950/60 p-3 rounded-xl border border-slate-200 dark:border-slate-800/60">
                <span className="text-slate-500 block">Table Row</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200 text-sm">Row {source.row}</span>
              </div>
            )}
            {source.slide && (
              <div className="bg-slate-50 dark:bg-slate-950/60 p-3 rounded-xl border border-slate-200 dark:border-slate-800/60">
                <span className="text-slate-500 block">Presentation Slide</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200 text-sm">Slide {source.slide}</span>
              </div>
            )}
          </div>

          {/* Document ID */}
          <div className="text-xs text-slate-500 space-y-1">
            <span>Document ID</span>
            <code className="block bg-slate-50 dark:bg-slate-950 p-2 rounded border border-slate-200 dark:border-slate-800 text-[11px] text-slate-600 dark:text-slate-400 font-mono select-all">
              {source.document_id}
            </code>
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/50 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white bg-slate-200/80 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 rounded-lg transition-colors cursor-pointer"
          >
            Close Drawer
          </button>
        </div>
      </div>
    </div>
  );
};
