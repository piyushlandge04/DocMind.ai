import React from 'react';
import {
  FileText,
  FileSpreadsheet,
  Presentation,
  FileCode,
  Sparkles,
  ChevronRight,
} from 'lucide-react';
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

  const getFileIcon = (filename: string) => {
    const cleanName = getCleanFilename(filename);
    const ext = cleanName.split('.').pop()?.toLowerCase() || '';
    if (['xlsx', 'xls', 'csv'].includes(ext)) {
      return <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0" />;
    }
    if (ext === 'pptx') {
      return <Presentation className="w-3.5 h-3.5 text-orange-400 flex-shrink-0" />;
    }
    if (ext === 'json') {
      return <FileCode className="w-3.5 h-3.5 text-amber-400 flex-shrink-0" />;
    }
    return <FileText className="w-3.5 h-3.5 text-blue-400 flex-shrink-0" />;
  };

  return (
    <div className="pt-3 mt-3 border-t border-slate-800/60 space-y-2">
      {/* Subtle Header */}
      <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400">
        <Sparkles className="w-3 h-3 text-indigo-400" />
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
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-950/80 hover:bg-slate-900 border border-slate-800 hover:border-blue-500/40 text-left transition-all group cursor-pointer shadow-xs hover:shadow-md"
              title={`Click to view context from ${cleanName}`}
            >
              {/* File Icon & Name */}
              <div className="flex items-center gap-1.5 min-w-0">
                {getFileIcon(source.filename)}
                <span className="text-xs font-medium text-slate-300 group-hover:text-blue-300 truncate max-w-[160px]">
                  {cleanName}
                </span>
              </div>

              {/* Coordinate Metadata Tag (Sheet / Row / Page / Slide) */}
              {source.sheet && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-emerald-500/10 text-emerald-400 font-medium">
                  <span>{source.sheet}</span>
                </span>
              )}
              {source.row !== null && source.row !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-emerald-500/10 text-emerald-400 font-medium">
                  Row <span>{source.row}</span>
                </span>
              )}
              {source.page !== null && source.page !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-blue-500/10 text-blue-400 font-medium">
                  Page <span>{source.page}</span>
                </span>
              )}
              {source.slide !== null && source.slide !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-orange-500/10 text-orange-400 font-medium">
                  Slide <span>{source.slide}</span>
                </span>
              )}

              {/* Relevance Score Badge */}
              <span className="text-[10px] font-semibold px-1.5 py-0.2 rounded bg-slate-800 text-indigo-300 group-hover:bg-blue-500/20 group-hover:text-blue-300 ml-auto">
                {scorePercent}%
              </span>

              <ChevronRight className="w-3 h-3 text-slate-600 group-hover:text-blue-400 group-hover:translate-x-0.5 transition-transform" />
            </button>
          );
        })}
      </div>
    </div>
  );
};

