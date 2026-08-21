import React, { useEffect, useState, useRef } from 'react';
import {
  FileText, FileSpreadsheet, Presentation, FileCode,
  CheckCircle2, AlertCircle, Loader2, UploadCloud,
  Cpu, Layers, Zap, Database, Check,
} from 'lucide-react';
import type { UploadQueueItem } from './DocumentUploader';

// ── File icon (mirrors DocumentUploader logic) ────────────────────────────────
function FileIcon({ filename, className }: { filename: string; className?: string }) {
  const ext = filename.split('.').pop()?.toLowerCase() || '';
  const cls = className ?? 'w-4 h-4';
  if (['xlsx', 'xls', 'csv'].includes(ext)) return <FileSpreadsheet className={`${cls} text-emerald-400`} />;
  if (ext === 'pptx') return <Presentation className={`${cls} text-orange-400`} />;
  if (['json', 'md', 'txt'].includes(ext)) return <FileCode className={`${cls} text-amber-400`} />;
  return <FileText className={`${cls} text-blue-400`} />;
}

// ── Stage types ───────────────────────────────────────────────────────────────
type StageStatus = 'waiting' | 'active' | 'done' | 'error';

interface Stage {
  key: string;
  label: string;
  icon: React.ReactNode;
  activeStatuses: UploadQueueItem['status'][];
  completedAfter: UploadQueueItem['status'][];
}

const STAGES: Stage[] = [
  { key: 'upload', label: 'Upload',    icon: <UploadCloud className="w-3.5 h-3.5" />, activeStatuses: ['uploading'],  completedAfter: ['uploaded', 'processing', 'completed'] },
  { key: 'parse',  label: 'Parse',     icon: <FileText    className="w-3.5 h-3.5" />, activeStatuses: ['uploaded'],   completedAfter: ['processing', 'completed'] },
  { key: 'chunk',  label: 'Chunk',     icon: <Layers      className="w-3.5 h-3.5" />, activeStatuses: ['processing'], completedAfter: ['completed'] },
  { key: 'embed',  label: 'Embed',     icon: <Cpu         className="w-3.5 h-3.5" />, activeStatuses: ['processing'], completedAfter: ['completed'] },
  { key: 'index',  label: 'Index',     icon: <Database    className="w-3.5 h-3.5" />, activeStatuses: ['processing'], completedAfter: ['completed'] },
  { key: 'ready',  label: 'Ready',     icon: <Zap         className="w-3.5 h-3.5" />, activeStatuses: [],             completedAfter: ['completed'] },
];

function resolveStage(
  stage: Stage,
  status: UploadQueueItem['status'],
  failed: boolean,
  idx: number,
): StageStatus {
  if (failed) {
    if (idx <= 1) return 'done';
    if (idx <= 4) return 'error';
    return 'waiting';
  }
  if (stage.completedAfter.includes(status)) return 'done';
  if (stage.activeStatuses.includes(status)) return 'active';
  if (status === 'processing' && ['chunk', 'embed', 'index'].includes(stage.key)) return 'active';
  return 'waiting';
}

// ── CSS injection (runs once, respects prefers-reduced-motion) ─────────────────
const STYLE_ID = 'docmind-anim-styles';
function injectStyles() {
  if (document.getElementById(STYLE_ID)) return;
  const s = document.createElement('style');
  s.id = STYLE_ID;
  s.textContent = `
    @keyframes dmTravel {
      0%  { transform:translateY(-16px) scale(.9); opacity:0 }
      20% { transform:translateY(0) scale(1.03);   opacity:1 }
      80% { transform:translateY(0) scale(1);      opacity:1 }
      100%{ transform:translateY(6px) scale(.97);  opacity:0 }
    }
    @keyframes dmGlow {
      0%,100%{ box-shadow:0 0 0 0 rgba(99,102,241,0) }
      50%    { box-shadow:0 0 14px 3px rgba(99,102,241,.3) }
    }
    @keyframes dmPulse  { 0%,100%{opacity:1}  50%{opacity:.5} }
    @keyframes dmPop    { 0%{transform:scale(.7);opacity:0} 60%{transform:scale(1.12);opacity:1} 100%{transform:scale(1);opacity:1} }
    @keyframes dmTrail  { from{opacity:.6} to{opacity:0} }
    @keyframes dmBounce { 0%,80%,100%{transform:translateY(0)} 40%{transform:translateY(-3px)} }
    @media (prefers-reduced-motion:reduce){
      .dm-travel,.dm-glow,.dm-trail,.dm-pulse,.dm-pop,.dm-d1,.dm-d2,.dm-d3{animation:none!important}
    }
    .dm-travel{ animation:dmTravel 1.3s cubic-bezier(.4,0,.2,1) forwards }
    .dm-glow  { animation:dmGlow 1.6s ease-in-out infinite }
    .dm-trail { animation:dmTrail .6s ease-out forwards }
    .dm-pulse { animation:dmPulse 1.2s ease-in-out infinite }
    .dm-pop   { animation:dmPop .4s cubic-bezier(.34,1.56,.64,1) forwards }
    .dm-d1{ animation:dmBounce 1s .00s infinite }
    .dm-d2{ animation:dmBounce 1s .18s infinite }
    .dm-d3{ animation:dmBounce 1s .36s infinite }
  `;
  document.head.appendChild(s);
}

// ── Travelling document chip ──────────────────────────────────────────────────
function TravelDoc({ item, visible }: { item: UploadQueueItem; visible: boolean }) {
  if (!visible) return null;
  return (
    <div className="flex flex-col items-center gap-0.5 my-1 select-none pointer-events-none">
      <div
        className="dm-trail w-0.5 h-4 rounded-full"
        style={{ background: 'linear-gradient(to bottom,rgba(99,102,241,.5),transparent)' }}
      />
      <div
        className="dm-travel dm-glow flex items-center gap-2 px-3 py-1.5 rounded-xl border border-indigo-500/40 bg-slate-900 shadow-md"
        style={{ maxWidth: 200 }}
      >
        <FileIcon filename={item.name} className="w-3.5 h-3.5 flex-shrink-0" />
        <span className="text-[11px] font-semibold text-slate-100 truncate">{item.name}</span>
      </div>
      <div className="flex flex-col items-center mt-0.5 gap-0.5">
        <div className="w-0.5 h-3 bg-slate-700 rounded-full" />
        <div
          className="w-0 h-0"
          style={{ borderLeft:'3px solid transparent', borderRight:'3px solid transparent', borderTop:'4px solid #334155' }}
        />
      </div>
    </div>
  );
}

// ── Main export ───────────────────────────────────────────────────────────────
export interface DocumentProcessingAnimationProps {
  item: UploadQueueItem;
}

export const DocumentProcessingAnimation: React.FC<DocumentProcessingAnimationProps> = ({ item }) => {
  const [showTravel, setShowTravel] = useState(false);
  const prevRef = useRef<UploadQueueItem['status']>('pending');
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => { injectStyles(); }, []);

  useEffect(() => {
    const curr = item.status;
    if (prevRef.current !== curr && curr !== 'pending' && curr !== 'failed') {
      setShowTravel(true);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setShowTravel(false), 1400);
    }
    prevRef.current = curr;
    return () => { if (timer.current) clearTimeout(timer.current); };
  }, [item.status]);

  if (item.status === 'pending') return null;

  const failed    = item.status === 'failed';
  const completed = item.status === 'completed';
  const isActive  = ['uploading', 'uploaded', 'processing'].includes(item.status);

  return (
    <div
      className="mt-2.5 rounded-xl border border-slate-800/80 bg-slate-950/60 p-3.5 space-y-3 overflow-hidden"
      role="status"
      aria-label={`Processing ${item.name}: ${item.status}`}
    >
      {/* Top Travel / Notice Zone */}
      <div className="flex flex-col items-center justify-center min-h-[38px]">
        <TravelDoc item={item} visible={showTravel} />

        {completed && !showTravel && (
          <div className="dm-pop flex items-center gap-1.5 px-3 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/25">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0" />
            <span className="text-[11px] font-semibold text-emerald-400">Document indexed & ready</span>
          </div>
        )}

        {failed && !showTravel && (
          <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-rose-500/10 border border-rose-500/25">
            <AlertCircle className="w-3.5 h-3.5 text-rose-400 flex-shrink-0" />
            <span className="text-[11px] font-semibold text-rose-400">Unable to process document</span>
          </div>
        )}

        {isActive && !showTravel && (
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-400 flex-shrink-0" />
            <span className="font-medium">Processing document…</span>
          </div>
        )}
      </div>

      {/* ── Horizontal Pipeline Steps Tracker ─────────────────────── */}
      <div className="w-full pt-1">
        <div className="flex items-center justify-between relative">
          {STAGES.map((stage, idx) => {
            const status = resolveStage(stage, item.status, failed, idx);
            const isDone = status === 'done';
            const isStageActive = status === 'active';
            const isError = status === 'error';
            const isWaiting = status === 'waiting';
            const isLast = idx === STAGES.length - 1;

            return (
              <React.Fragment key={stage.key}>
                {/* Step Item */}
                <div className="flex flex-col items-center gap-1.5 z-10 min-w-[48px]">
                  {/* Step Circle Icon */}
                  <div className="w-7 h-7 flex items-center justify-center">
                    {isDone && (
                      <div className="dm-pop w-6 h-6 rounded-full bg-emerald-500/15 border border-emerald-500/50 flex items-center justify-center text-emerald-400 shadow-xs">
                        <Check className="w-3.5 h-3.5" />
                      </div>
                    )}
                    {isStageActive && (
                      <div className="dm-pulse w-6 h-6 rounded-full bg-blue-500/20 border border-blue-500/50 flex items-center justify-center text-blue-400 shadow-xs shadow-blue-500/20">
                        {stage.icon}
                      </div>
                    )}
                    {isError && (
                      <div className="w-6 h-6 rounded-full bg-rose-500/20 border border-rose-500/50 flex items-center justify-center text-rose-400">
                        <AlertCircle className="w-3.5 h-3.5" />
                      </div>
                    )}
                    {isWaiting && (
                      <div className="w-6 h-6 rounded-full border border-slate-800 bg-slate-900/80 flex items-center justify-center text-slate-600">
                        {stage.icon}
                      </div>
                    )}
                  </div>

                  {/* Step Label */}
                  <div className="flex flex-col items-center">
                    <span
                      className={`text-[10px] font-semibold tracking-tight transition-colors ${
                        isDone
                          ? 'text-emerald-400'
                          : isStageActive
                          ? 'text-blue-300'
                          : isError
                          ? 'text-rose-400'
                          : 'text-slate-500'
                      }`}
                    >
                      {stage.label}
                    </span>

                    {/* Micro pulsating dots for active stage */}
                    {isStageActive && (
                      <div className="flex items-center gap-0.5 mt-0.5">
                        <span className="dm-d1 w-1 h-1 rounded-full bg-blue-400 inline-block" />
                        <span className="dm-d2 w-1 h-1 rounded-full bg-blue-400 inline-block" />
                        <span className="dm-d3 w-1 h-1 rounded-full bg-blue-400 inline-block" />
                      </div>
                    )}
                  </div>
                </div>

                {/* Horizontal Connector Line Between Steps */}
                {!isLast && (
                  <div className="flex-1 h-0.5 mx-1 -mt-5 rounded-full overflow-hidden bg-slate-800 relative">
                    <div
                      className={`h-full transition-all duration-500 ${
                        isDone
                          ? 'bg-emerald-500/60 w-full'
                          : isStageActive
                          ? 'bg-gradient-to-r from-blue-500/60 to-slate-800 w-full'
                          : 'w-0'
                      }`}
                    />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Completion Details Metadata */}
      {completed && (item.totalChunks !== undefined || item.pageCount) && (
        <div className="pt-2 border-t border-slate-800/60 flex items-center justify-center gap-2 flex-wrap">
          {item.totalChunks !== undefined && (
            <span className="text-[10px] px-2 py-0.5 rounded-md bg-indigo-500/10 border border-indigo-500/25 text-indigo-400 font-semibold">
              {item.totalChunks} chunks vectorized
            </span>
          )}
          {item.pageCount ? (
            <span className="text-[10px] px-2 py-0.5 rounded-md bg-slate-800 border border-slate-700 text-slate-400 font-medium">
              {item.pageCount} pages / units
            </span>
          ) : null}
        </div>
      )}
    </div>
  );
};