import React from 'react';
import { CdnIcon } from './CdnIcon';
import { renderFileIcon } from '../utils/fileIcon';
import type { ChatSource } from '../types';

interface SourceCitationsProps {
  sources: ChatSource[];
  onSelectSource: (source: ChatSource) => void;
}

export const SourceCitations: React.FC<SourceCitationsProps> = ({
  sources,
  onSelectSource,
}) => {
  if (!sources || sources.length === 0) {
    return null;
  }

  const getCleanFilename = (name: string) => {
    return name.replace(/^[a-f0-9-]{36}_/, '');
  };

  const getFileIcon = (filename: string) => renderFileIcon(filename, 'w-3.5 h-3.5 flex-shrink-0');

  return (
    <div className="pt-3 mt-3 border-t border-slate-200 dark:border-slate-800/60 space-y-2">
      {/* Subtle Header */}
      <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-500 dark:text-slate-400">
        <CdnIcon icon="solar:stars-minimalistic-bold-duotone" className="w-3.5 h-3.5 text-indigo-500 dark:text-indigo-400" />
        <span>Sources ({sources.length})</span>
      </div>

      {/* Compact Interactive Source Pills */}
      <div className="flex flex-wrap gap-2">
        {sources.map((source, index) => {
          const scorePercent = Math.round(source.score * 100);
          const cleanName = getCleanFilename(source.filename);

          return (
            <button
              key={`${source.document_id || ''}-${source.filename}-${index}`}
              onClick={() => onSelectSource(source)}
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-950/80 hover:bg-slate-100 dark:hover:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-blue-400 dark:hover:border-blue-500/40 text-left transition-all group cursor-pointer shadow-xs hover:shadow-md"
              title={`Click to view context from ${cleanName}`}
            >
              {/* File Icon & Name */}
              <div className="flex items-center gap-1.5 min-w-0">
                {getFileIcon(source.filename)}
                <span className="text-xs font-medium text-slate-700 dark:text-slate-300 group-hover:text-blue-600 dark:group-hover:text-blue-300 truncate max-w-[160px]">
                  {cleanName}
                </span>
              </div>

              {/* Coordinate Metadata Tag (Sheet / Row / Page / Slide) */}
              {source.sheet && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-medium">
                  <span>{source.sheet}</span>
                </span>
              )}
              {source.row !== null && source.row !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-medium">
                  Row <span>{source.row}</span>
                </span>
              )}
              {source.page !== null && source.page !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-blue-500/10 text-blue-600 dark:text-blue-400 font-medium">
                  Page <span>{source.page}</span>
                </span>
              )}
              {source.slide !== null && source.slide !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-orange-500/10 text-orange-600 dark:text-orange-400 font-medium">
                  Slide <span>{source.slide}</span>
                </span>
              )}

              {/* Relevance Score Badge */}
              <span className="text-[10px] font-semibold px-1.5 py-0.2 rounded bg-slate-200/80 dark:bg-slate-800 text-indigo-700 dark:text-indigo-300 group-hover:bg-blue-500/20 group-hover:text-blue-700 dark:group-hover:text-blue-300 ml-auto">
                {scorePercent}%
              </span>

              <CdnIcon icon="solar:alt-arrow-right-linear" className="w-3 h-3 text-slate-400 dark:text-slate-600 group-hover:text-blue-500 dark:group-hover:text-blue-400 group-hover:translate-x-0.5 transition-transform" />
            </button>
          );
        })}
      </div>
    </div>
  );
};

