import React, { useEffect, useState, useRef } from 'react';
import { CdnIcon } from './CdnIcon';
import { renderFileIcon } from '../utils/fileIcon';
import type { UploadQueueItem } from './DocumentUploader';

function FileIcon({ filename, className }: { filename: string; className?: string }) {
  return <>{renderFileIcon(filename, className ?? 'w-4 h-4')}</>;
}

type StageStatus = 'waiting' | 'active' | 'done' | 'error';

interface Stage {
  key: string;
  label: string;
  subtitle: string;
  icon: React.ReactNode;
}

const STAGES: Stage[] = [
  {
    key: 'upload',
    label: 'Upload',
    subtitle: 'Transferring file safely to workspace…',
    icon: <CdnIcon icon="solar:cloud-upload-bold-duotone" className="w-3.5 h-3.5" />,
  },
  {
    key: 'parse',
    label: 'Parse',
    subtitle: 'Extracting document pages & schema…',
    icon: <CdnIcon icon="solar:document-text-bold-duotone" className="w-3.5 h-3.5" />,
  },
  {
    key: 'chunk',
    label: 'Chunk',
    subtitle: 'Splitting semantic windows with overlap…',
    icon: <CdnIcon icon="solar:layers-bold-duotone" className="w-3.5 h-3.5" />,
  },
  {
    key: 'embed',
    label: 'Embed',
    subtitle: 'Encoding 1024-D BGE-M3 dense vectors…',
    icon: <CdnIcon icon="solar:cpu-bolt-bold-duotone" className="w-3.5 h-3.5" />,
  },
  {
    key: 'index',
    label: 'Index',
    subtitle: 'Upserting HNSW vectors into Qdrant…',
    icon: <CdnIcon icon="solar:database-bold-duotone" className="w-3.5 h-3.5" />,
  },
  {
    key: 'ready',
    label: 'Ready',
    subtitle: 'Document indexed & ready for queries',
    icon: <CdnIcon icon="solar:bolt-bold-duotone" className="w-3.5 h-3.5" />,
  },
];

function getActiveIndex(status: UploadQueueItem['status'], procPhase: number): number {
  switch (status) {
    case 'uploading':
      return 0;
    case 'uploaded':
      return 1;
    case 'processing':
      return Math.min(4, 2 + procPhase);
    case 'completed':
      return 6;
    default:
      return -1;
  }
}

function resolveStage(
  idx: number,
  status: UploadQueueItem['status'],
  procPhase: number,
): StageStatus {
  if (status === 'failed') {
    if (idx <= 1) return 'done';
    if (idx <= 4) return 'error';
    return 'waiting';
  }
  if (status === 'completed') return 'done';

  const activeIdx = getActiveIndex(status, procPhase);
  if (idx < activeIdx) return 'done';
  if (idx === activeIdx) return 'active';
  return 'waiting';
}

const STYLE_ID = 'docmind-anim-styles-v2';
function injectStyles() {
  if (document.getElementById(STYLE_ID)) return;
  const s = document.createElement('style');
  s.id = STYLE_ID;
  s.textContent = `
    @keyframes dmBeamSweep {
      0% { transform: translateX(-100%); opacity: 0.25; }
      50% { opacity: 1; }
      100% { transform: translateX(220%); opacity: 0.25; }
    }
    @keyframes dmTopScan {
      0% { transform: translateX(-60%); }
      100% { transform: translateX(160%); }
    }
    @keyframes dmOrbitSpin {
      0% { transform: rotate(0deg); }
      100% { transform: rotate(360deg); }
    }
    @keyframes dmNodeGlow {
      0%, 100% {
        box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.35), 0 0 12px 1px rgba(99, 102, 241, 0.28);
        transform: scale(1);
      }
      50% {
        box-shadow: 0 0 0 5px rgba(59, 130, 246, 0.08), 0 0 20px 4px rgba(56, 189, 248, 0.45);
        transform: scale(1.08);
      }
    }
    @keyframes dmPopIn {
      0% { transform: scale(0.65); opacity: 0; }
      65% { transform: scale(1.14); opacity: 1; }
      100% { transform: scale(1); opacity: 1; }
    }
    @keyframes dmSlideUp {
      0% { transform: translateY(6px); opacity: 0; }
      100% { transform: translateY(0); opacity: 1; }
    }
    @keyframes dmReadyBurst {
      0% { transform: scale(0.85); opacity: 0.7; }
      100% { transform: scale(1.55); opacity: 0; }
    }
    @media (prefers-reduced-motion: reduce) {
      .dm-beam, .dm-top-scan, .dm-orbit, .dm-node-glow, .dm-pop-in, .dm-slide-up, .dm-ready-burst {
        animation: none !important;
      }
    }
    .dm-beam { animation: dmBeamSweep 1.15s cubic-bezier(0.4, 0, 0.2, 1) infinite; }
    .dm-top-scan { animation: dmTopScan 1.5s ease-in-out infinite; }
    .dm-orbit { animation: dmOrbitSpin 1.6s linear infinite; }
    .dm-node-glow { animation: dmNodeGlow 1.5s ease-in-out infinite; }
    .dm-pop-in { animation: dmPopIn 0.38s cubic-bezier(0.34, 1.56, 0.64, 1) forwards; }
    .dm-slide-up { animation: dmSlideUp 0.32s ease-out forwards; }
    .dm-ready-burst { animation: dmReadyBurst 0.9s ease-out forwards; }
  `;
  document.head.appendChild(s);
}

export interface DocumentProcessingAnimationProps {
  item: UploadQueueItem;
}

export const DocumentProcessingAnimation: React.FC<DocumentProcessingAnimationProps> = ({ item }) => {
  const [procPhase, setProcPhase] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    injectStyles();
  }, []);

  // Dynamically advance through Chunk (0) -> Embed (1) -> Index (2) while backend processes
  useEffect(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    if (item.status === 'processing') {
      setProcPhase(0);
      timerRef.current = setInterval(() => {
        setProcPhase((prev) => (prev + 1) % 3);
      }, 650);
    } else {
      setProcPhase(0);
    }

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [item.status]);

  if (item.status === 'pending') return null;

  const failed = item.status === 'failed';
  const completed = item.status === 'completed';
  const isActive = ['uploading', 'uploaded', 'processing'].includes(item.status);
  const activeStageIdx = getActiveIndex(item.status, procPhase);
  const activeStage = activeStageIdx >= 0 && activeStageIdx < STAGES.length ? STAGES[activeStageIdx] : null;
  const progressPct = completed
    ? 100
    : failed
    ? 50
    : Math.min(92, Math.max(12, ((activeStageIdx + 1) / STAGES.length) * 100));

  return (
    <div
      className="relative mt-2 rounded-xl border border-slate-200 dark:border-slate-800/90 bg-slate-50/90 dark:bg-[#080d18] p-3.5 space-y-3 overflow-hidden"
      role="status"
      aria-label={`Processing ${item.name}: ${item.status}`}
    >
      {/* Animated Top Edge Energy Bar when Active */}
      {isActive && (
        <div className="absolute top-0 inset-x-0 h-[2px] bg-slate-200 dark:bg-slate-900 overflow-hidden">
          <div className="dm-top-scan h-full w-2/5 bg-gradient-to-r from-transparent via-cyan-500 dark:via-cyan-400 to-indigo-500" />
        </div>
      )}
      {completed && (
        <div className="absolute top-0 inset-x-0 h-[2px] bg-gradient-to-r from-emerald-500/40 via-emerald-500 dark:via-emerald-400 to-teal-400/40" />
      )}

      {/* Status Header Banner */}
      <div className="flex items-center justify-between gap-3">
        {completed && (
          <div className="dm-slide-up flex items-center gap-2">
            <div className="relative flex items-center justify-center">
              <span className="dm-ready-burst absolute inset-0 rounded-full bg-emerald-400/40" />
              <CdnIcon icon="solar:check-circle-bold" className="w-4 h-4 text-emerald-600 dark:text-emerald-400 relative z-10" />
            </div>
            <span className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
              Document indexed & ready
            </span>
          </div>
        )}

        {failed && (
          <div className="flex items-center gap-2">
            <CdnIcon icon="solar:danger-circle-bold" className="w-4 h-4 text-rose-500 dark:text-rose-400 flex-shrink-0" />
            <span className="text-[11px] font-semibold text-rose-600 dark:text-rose-400">
              {item.errorMessage || 'Unable to process document'}
            </span>
          </div>
        )}

        {isActive && activeStage && (
          <div className="flex items-center gap-2 min-w-0">
            <div className="flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/30 text-blue-700 dark:text-blue-300 flex-shrink-0">
              <FileIcon filename={item.name} className="w-3.5 h-3.5" />
              <span className="text-[10px] font-semibold uppercase tracking-wider">
                {activeStage.label}
              </span>
            </div>
            <span className="text-[11px] text-slate-600 dark:text-slate-300 font-medium truncate">
              {activeStage.subtitle}
            </span>
          </div>
        )}

        <span className="text-[10px] font-mono font-semibold text-slate-400 dark:text-slate-500 flex-shrink-0">
          {Math.round(progressPct)}%
        </span>
      </div>

      {/* Horizontal 6-Stage Pipeline Tracker */}
      <div className="w-full pt-1">
        <div className="flex items-center justify-between relative">
          {STAGES.map((stage, idx) => {
            const status = resolveStage(idx, item.status, procPhase);
            const isDone = status === 'done';
            const isStageActive = status === 'active';
            const isError = status === 'error';
            const isLast = idx === STAGES.length - 1;

            return (
              <React.Fragment key={stage.key}>
                {/* Stage Node */}
                <div className="flex flex-col items-center gap-1.5 z-10 min-w-[44px]">
                  <div className="relative w-7 h-7 flex items-center justify-center">
                    {isStageActive && (
                      <span
                        className="dm-orbit absolute -inset-0.5 rounded-full border border-dashed border-cyan-500/80 dark:border-cyan-400/70"
                        aria-hidden="true"
                      />
                    )}

                    {isDone && (
                      <div className="dm-pop-in w-6 h-6 rounded-full bg-emerald-50 dark:bg-emerald-500/15 border border-emerald-500/60 dark:border-emerald-400/60 flex items-center justify-center text-emerald-600 dark:text-emerald-400 shadow-xs shadow-emerald-500/20">
                        <CdnIcon icon="solar:check-bold" className="w-3.5 h-3.5" />
                      </div>
                    )}

                    {isStageActive && (
                      <div className="dm-node-glow w-6 h-6 rounded-full bg-blue-50 dark:bg-gradient-to-br dark:from-blue-500/30 dark:to-indigo-500/30 border border-blue-500 dark:border-blue-400 flex items-center justify-center text-blue-600 dark:text-cyan-300">
                        {stage.icon}
                      </div>
                    )}

                    {isError && (
                      <div className="w-6 h-6 rounded-full bg-rose-50 dark:bg-rose-500/20 border border-rose-400 dark:border-rose-500/60 flex items-center justify-center text-rose-600 dark:text-rose-400">
                        <CdnIcon icon="solar:danger-circle-bold" className="w-3.5 h-3.5" />
                      </div>
                    )}

                    {status === 'waiting' && (
                      <div className="w-6 h-6 rounded-full border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/90 flex items-center justify-center text-slate-400 dark:text-slate-600">
                        {stage.icon}
                      </div>
                    )}
                  </div>

                  <span
                    className={`text-[10px] font-semibold tracking-tight transition-colors ${
                      isDone
                        ? 'text-emerald-600 dark:text-emerald-400'
                        : isStageActive
                        ? 'text-blue-600 dark:text-cyan-300'
                        : isError
                        ? 'text-rose-600 dark:text-rose-400'
                        : 'text-slate-400 dark:text-slate-500'
                    }`}
                  >
                    {stage.label}
                  </span>
                </div>

                {/* Animated Connector Track */}
                {!isLast && (
                  <div className="flex-1 h-[2px] mx-1 -mt-5 rounded-full overflow-hidden bg-slate-200 dark:bg-slate-800/90 relative">
                    {isDone && (
                      <div className="h-full w-full bg-gradient-to-r from-emerald-500/70 to-emerald-400/80 transition-all duration-300" />
                    )}
                    {isStageActive && (
                      <div className="dm-beam h-full w-1/2 bg-gradient-to-r from-transparent via-cyan-500 dark:via-cyan-400 to-blue-500 rounded-full" />
                    )}
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Completion Vectorization Pills */}
      {completed && (item.totalChunks !== undefined || item.pageCount) && (
        <div className="dm-slide-up pt-2 border-t border-slate-200/80 dark:border-slate-800/60 flex items-center justify-between gap-2 flex-wrap">
          <div className="flex items-center gap-2 flex-wrap">
            {item.totalChunks !== undefined && (
              <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-md bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-200 dark:border-indigo-500/30 text-indigo-700 dark:text-indigo-300 font-semibold">
                <CdnIcon icon="solar:layers-bold-duotone" className="w-3 h-3" />
                {item.totalChunks} chunks vectorized
              </span>
            )}
            {item.pageCount ? (
              <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-md bg-white dark:bg-slate-800/90 border border-slate-200 dark:border-slate-700/80 text-slate-600 dark:text-slate-300 font-medium">
                <CdnIcon icon="solar:document-text-linear" className="w-3 h-3 text-slate-400" />
                {item.pageCount} pages / units
              </span>
            ) : null}
          </div>
          <span className="text-[10px] text-emerald-600 dark:text-emerald-400/80 font-medium">
            Ready in Qdrant
          </span>
        </div>
      )}
    </div>
  );
};
