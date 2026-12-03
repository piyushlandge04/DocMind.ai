import React, { useState } from 'react';
import { CdnIcon } from '../components/CdnIcon';
import { DocMindLogo } from '../components/DocMindLogo';
import { Footer } from '../components/Footer';
import { renderFileIcon } from '../utils/fileIcon';

interface LandingPageProps {
  onEnterWorkspace: () => void;
  onOpenUpload: () => void;
  documentCount: number;
}

type PreviewTab = 'tabular' | 'rag' | 'pipeline';

const FORMATS = [
  { ext: 'pdf', desc: 'Page-aware text & layout', sample: 'report.pdf' },
  { ext: 'docx', desc: 'Headings, prose & tables', sample: 'contract.docx' },
  { ext: 'xlsx', desc: 'Multi-sheet workbooks', sample: 'budgets.xlsx' },
  { ext: 'xls', desc: 'Legacy BIFF spreadsheets', sample: 'legacy.xls' },
  { ext: 'csv', desc: 'Exact Pandas analytics', sample: 'sales.csv' },
  { ext: 'pptx', desc: 'Slides & speaker notes', sample: 'roadmap.pptx' },
  { ext: 'json', desc: 'Nested key-value records', sample: 'config.json' },
  { ext: 'md', desc: 'Structured documentation', sample: 'policy.md' },
  { ext: 'txt', desc: 'Logs, notes & runbooks', sample: 'runbook.txt' },
];

const PIPELINE_STEPS = [
  { label: 'Upload', detail: '50 MB validated stream', icon: 'solar:cloud-upload-linear' },
  { label: 'Parse', detail: 'Format-native extractors', icon: 'solar:document-text-linear' },
  { label: 'Chunk', detail: '512-char / 64 overlap', icon: 'solar:layers-linear' },
  { label: 'Embed', detail: '1024-D BGE-M3 dense', icon: 'solar:cpu-bolt-linear' },
  { label: 'Index', detail: 'Qdrant HNSW vectors', icon: 'solar:database-linear' },
  { label: 'Ready', detail: 'Tenant-scoped retrieval', icon: 'solar:bolt-linear' },
];

const HERO_STATS = [
  { value: '9 Formats', label: 'Universal Document & Sheet Parsing' },
  { value: '1024-D', label: 'BAAI/bge-m3 Dense Embeddings' },
  { value: 'Zero-eval', label: 'Deterministic Pandas Engine' },
  { value: '50 MB', label: 'Batch Multi-File Ingestion' },
];

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Upload & Vectorize',
    desc: 'Drop PDFs, Word docs, spreadsheets, presentations, or JSON. Every file is parsed, chunked, and indexed locally or in cloud storage.',
  },
  {
    step: '02',
    title: 'Scope Your Context',
    desc: 'Select exact files in the workspace sidebar. Built-in file guards ensure answers never pull unverified context.',
  },
  {
    step: '03',
    title: 'Ask & Verify Sources',
    desc: 'Analytical math runs in Pandas; qualitative questions search Qdrant. Every answer cites Source - (<filename>).',
  },
];

const CAPABILITIES = [
  {
    icon: 'solar:magnifer-linear',
    title: 'Hybrid Semantic Retrieval',
    desc: 'Dense BGE-M3 vector search in Qdrant paired with adaptive threshold fallback and exact lexical keyword reranking.',
    meta: 'BGE-M3 · Qdrant HNSW',
  },
  {
    icon: 'solar:chart-square-linear',
    title: 'Deterministic Tabular Analytics',
    desc: 'Sums, averages, Top-N rankings, and filters compile into validated Pydantic plans executed via bounded Pandas APIs.',
    meta: 'SafeDataExecutor · Pandas',
  },
  {
    icon: 'solar:shield-check-linear',
    title: 'Strict Grounding & Control',
    desc: 'Missing facts return clear refusals rather than hallucinations, with 3-store cascade delete across disk, vector store, and DB.',
    meta: 'Source - (<filename>)',
  },
];

export const LandingPage: React.FC<LandingPageProps> = ({
  onEnterWorkspace,
  onOpenUpload,
  documentCount,
}) => {
  const [previewTab, setPreviewTab] = useState<PreviewTab>('tabular');

  return (
    <div
      id="landing-scroll-root"
      className="flex-1 w-full overflow-y-auto overflow-x-hidden overscroll-contain bg-slate-50 dark:bg-[#090d16] text-slate-900 dark:text-slate-100 transition-colors duration-200 relative"
    >
      {/* Subtle Ambient Hero Backdrop */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-[540px] overflow-hidden"
      >
        <div className="absolute left-1/2 -top-32 -translate-x-1/2 w-[780px] h-[420px] rounded-full bg-gradient-to-tr from-blue-500/12 via-indigo-500/10 to-cyan-400/10 dark:from-blue-600/15 dark:via-indigo-500/12 dark:to-cyan-500/10 blur-3xl" />
      </div>

      <div className="relative max-w-6xl mx-auto px-5 sm:px-8 pb-6 space-y-4">
        {/* ── Window 1: Flagship Hero Section (Centered Full Viewport) ──────── */}
        <section className="min-h-[calc(100dvh-4.5rem)] w-full flex flex-col items-center justify-center gap-10 py-8">
          <div className="text-center max-w-3xl mx-auto space-y-6">
            {/* Eyebrow Label */}
            <div className="inline-flex items-center gap-2 text-[11px] font-medium text-slate-600 dark:text-slate-300">
              <span className="w-2 h-2 rounded-full bg-emerald-500 dark:bg-emerald-400 animate-pulse" />
              <span>Enterprise Document Intelligence Platform</span>
              <span className="text-slate-300 dark:text-slate-700">|</span>
              <span className="text-blue-600 dark:text-blue-400 font-semibold">Hybrid RAG + Pandas</span>
            </div>

            {/* Headline */}
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-slate-950 dark:text-white leading-[1.08]">
              Turn every file into{' '}
              <span className="bg-gradient-to-r from-blue-600 via-indigo-500 to-cyan-500 dark:from-blue-400 dark:via-indigo-300 dark:to-cyan-300 bg-clip-text text-transparent">
                verifiable intelligence.
              </span>
            </h1>

            {/* Subtitle */}
            <p className="text-sm sm:text-base lg:text-lg text-slate-600 dark:text-slate-400 max-w-2xl mx-auto leading-relaxed">
              Upload PDFs, spreadsheets, presentations, and structured data. Query your selected corpus with 1024-D semantic search, deterministic math, and exact file attribution.
            </p>

            {/* Primary Action Cluster */}
            <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
              <button
                type="button"
                onClick={onEnterWorkspace}
                className="h-11 px-6 rounded-xl bg-slate-900 hover:bg-slate-800 text-white dark:bg-slate-100 dark:hover:bg-white dark:text-slate-950 text-sm font-semibold inline-flex items-center gap-2 shadow-md shadow-slate-900/10 dark:shadow-none transition-all active:scale-[0.98] cursor-pointer"
              >
                <span>Open Workspace</span>
                <CdnIcon icon="solar:arrow-right-linear" className="w-4 h-4" />
              </button>

              <button
                type="button"
                onClick={onOpenUpload}
                className="h-11 px-6 rounded-xl bg-white hover:bg-slate-100 text-slate-800 dark:bg-slate-900/90 dark:hover:bg-slate-800 dark:text-slate-100 border border-slate-200 dark:border-slate-700/80 text-sm font-medium inline-flex items-center gap-2 shadow-xs transition-colors cursor-pointer"
              >
                <CdnIcon icon="solar:upload-minimalistic-linear" className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                <span>Upload Documents</span>
              </button>
            </div>

            {documentCount > 0 && (
              <div className="inline-flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
                <CdnIcon icon="solar:check-circle-bold" className="w-3.5 h-3.5 text-emerald-500 dark:text-emerald-400" />
                <span>
                  <strong className="font-semibold text-slate-800 dark:text-slate-200">{documentCount}</strong>{' '}
                  indexed {documentCount === 1 ? 'file' : 'files'} currently active in your workspace
                </span>
              </div>
            )}
          </div>

          {/* Metrics Strip */}
          <div className="w-full max-w-4xl mx-auto grid grid-cols-2 md:grid-cols-4 gap-3">
            {HERO_STATS.map((stat) => (
              <div
                key={stat.value}
                className="rounded-xl border border-slate-200 dark:border-slate-800/80 bg-white dark:bg-slate-900/50 px-4 py-3.5 text-center"
              >
                <div className="text-lg sm:text-xl font-bold tracking-tight text-slate-900 dark:text-white">
                  {stat.value}
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  {stat.label}
                </div>
              </div>
            ))}
          </div>

          <div className="flex justify-center">
            <button
              type="button"
              onClick={() =>
                document.getElementById('workspace-preview')?.scrollIntoView({ behavior: 'smooth' })
              }
              className="group inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/90 dark:bg-slate-900/85 border border-slate-200 dark:border-slate-800 hover:border-blue-400/70 dark:hover:border-blue-500/50 text-xs font-medium text-slate-600 hover:text-slate-950 dark:text-slate-300 dark:hover:text-white shadow-xs hover:shadow-md hover:shadow-blue-500/5 transition-all cursor-pointer"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-blue-500 dark:bg-cyan-400" />
              <span>See Workspace Preview</span>
              <CdnIcon
                icon="solar:alt-arrow-down-linear"
                className="w-3.5 h-3.5 text-slate-400 group-hover:text-blue-500 dark:group-hover:text-cyan-400 group-hover:translate-y-0.5 transition-all"
              />
            </button>
          </div>
        </section>

        {/* ── Window 2: Interactive Workspace Preview + Workflow ────────────── */}
        <section
          id="workspace-preview"
          className="min-h-[calc(100dvh-4.5rem)] flex flex-col justify-center space-y-6 py-6"
        >
          <div className="text-center max-w-2xl mx-auto space-y-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-blue-600 dark:text-blue-400">
              Interactive Preview
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              Experience the intelligent workspace
            </h2>
            <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400">
              Switch modes to preview deterministic math, RAG, or ingestion
            </p>
          </div>

          {/* Interactive Product Preview Frame */}
          <div className="rounded-2xl border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-[#0d1322] shadow-xl shadow-slate-900/5 dark:shadow-2xl overflow-hidden">
            {/* Window Titlebar + Interactive Mode Switcher */}
            <div className="px-4 sm:px-5 py-3 border-b border-slate-200/80 dark:border-slate-800 bg-slate-50/90 dark:bg-[#0a0f1c] flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <div className="flex items-center gap-1.5" aria-hidden="true">
                  <span className="w-2.5 h-2.5 rounded-full bg-[#ff5f57] ring-1 ring-black/10 dark:ring-white/10" />
                  <span className="w-2.5 h-2.5 rounded-full bg-[#febc2e] ring-1 ring-black/10 dark:ring-white/10" />
                  <span className="w-2.5 h-2.5 rounded-full bg-[#28c840] ring-1 ring-black/10 dark:ring-white/10" />
                </div>
                <span className="ml-2 text-[11px] font-medium text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                  <DocMindLogo className="w-3.5 h-3.5" />
                  <span>DocMind.AI Workspace Preview</span>
                </span>
              </div>

              <div className="flex items-center p-0.5 rounded-lg bg-slate-200/70 dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                {[
                  { id: 'tabular' as const, label: 'Spreadsheet Math' },
                  { id: 'rag' as const, label: 'Document RAG' },
                  { id: 'pipeline' as const, label: 'Ingestion Engine' },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setPreviewTab(tab.id)}
                    className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-all cursor-pointer ${previewTab === tab.id
                      ? 'bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                      }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Interactive Preview Body */}
            <div className="grid grid-cols-1 lg:grid-cols-12">
              {/* Left Interactive Mock Sidebar */}
              <div className="lg:col-span-4 border-b lg:border-b-0 lg:border-r border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-[#090e1a] p-4 flex flex-col justify-between gap-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    <span>Active Context</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                      1/3 selected
                    </span>
                  </div>

                  <div className="space-y-1.5 text-xs">
                    {[
                      {
                        tab: 'tabular' as const,
                        name: 'enterprise_budgets.xlsx',
                        type: 'XLSX',
                        active: previewTab === 'tabular',
                      },
                      {
                        tab: 'rag' as const,
                        name: 'architecture_sla.pdf',
                        type: 'PDF',
                        active: previewTab === 'rag',
                      },
                      {
                        tab: 'pipeline' as const,
                        name: 'security_policy.md',
                        type: 'MD',
                        active: previewTab === 'pipeline',
                      },
                    ].map((item) => (
                      <button
                        key={item.name}
                        type="button"
                        onClick={() => setPreviewTab(item.tab)}
                        className={`w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg border text-left transition-all cursor-pointer ${item.active
                          ? 'bg-blue-50 dark:bg-blue-500/10 border-blue-200 dark:border-blue-500/30 text-slate-900 dark:text-slate-100 font-medium shadow-xs'
                          : 'bg-white/60 dark:bg-slate-900/40 border-slate-200/70 dark:border-slate-800/70 text-slate-500 dark:text-slate-400 hover:bg-slate-100/80 dark:hover:bg-slate-900/80 hover:text-slate-800 dark:hover:text-slate-200'
                          }`}
                      >
                        <span className="flex items-center gap-2 min-w-0">
                          <span
                            className={`w-3.5 h-3.5 rounded flex items-center justify-center flex-shrink-0 border ${item.active
                              ? 'bg-blue-600 dark:bg-blue-500 border-blue-600 dark:border-blue-500 text-white'
                              : 'border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900'
                              }`}
                          >
                            {item.active && <CdnIcon icon="solar:check-read-linear" className="w-2.5 h-2.5" />}
                          </span>
                          {renderFileIcon(item.name, 'w-4 h-4 flex-shrink-0')}
                          <span className="truncate">{item.name}</span>
                        </span>
                        <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 flex-shrink-0">
                          {item.type}
                        </span>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="pt-2.5 border-t border-slate-200/70 dark:border-slate-800/70 text-[11px] text-slate-500 flex items-center justify-between">
                  <span className="flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 dark:bg-emerald-400" />
                    Strict File-Scoped Mode
                  </span>
                  <button
                    type="button"
                    onClick={onEnterWorkspace}
                    className="font-medium text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
                  >
                    Try live →
                  </button>
                </div>
              </div>

              {/* Right Mock Stage Content */}
              <div className="lg:col-span-8 flex flex-col justify-between min-h-[290px]">
                {/* Mini Chat Session Top Strip */}
                <div className="px-5 py-2.5 border-b border-slate-200/70 dark:border-slate-800/70 bg-slate-50/40 dark:bg-slate-950/30 flex items-center justify-between text-[11px]">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="font-semibold text-slate-700 dark:text-slate-200">Chat Session</span>
                    <span className="px-1.5 py-0.5 rounded bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/20 text-blue-600 dark:text-blue-400 font-medium">
                      1 file selected
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 truncate max-w-[170px]">
                      {previewTab === 'tabular'
                        ? 'enterprise_budgets.xlsx'
                        : previewTab === 'rag'
                          ? 'architecture_sla.pdf'
                          : 'security_policy.md'}
                    </span>
                  </div>
                  <span className="hidden sm:inline font-mono text-[10px] text-emerald-600 dark:text-emerald-400">
                    Grounded
                  </span>
                </div>

                <div className="p-5 sm:p-6 flex-1 flex flex-col justify-center">
                  {previewTab === 'tabular' && (
                    <div className="space-y-3.5 text-xs sm:text-sm">
                      <div className="flex justify-end">
                        <div className="px-4 py-2.5 rounded-2xl rounded-tr-xs bg-blue-50 dark:bg-blue-600/15 border border-blue-200 dark:border-blue-500/30 text-slate-900 dark:text-slate-100 font-medium">
                          Which department has the highest AnnualBudget?
                        </div>
                      </div>

                      <div className="p-4 rounded-2xl rounded-tl-xs bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 space-y-2.5">
                        <div className="flex items-center justify-between text-[11px]">
                          <span className="flex items-center gap-1.5 font-semibold text-slate-800 dark:text-slate-200">
                            <DocMindLogo className="w-3.5 h-3.5" />
                            <span>DocMind.AI · Deterministic Pandas</span>
                          </span>
                          <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-medium">
                            Op: TOP_N (limit=1)
                          </span>
                        </div>
                        <p className="text-slate-700 dark:text-slate-200 leading-relaxed">
                          The <strong className="text-slate-950 dark:text-white">Cloud Infra</strong> department has the highest AnnualBudget at <strong className="text-slate-950 dark:text-white">$620,000</strong>.
                        </p>
                        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                          <span className="text-xs font-medium text-blue-600 dark:text-blue-400">
                            Source - (enterprise_budgets.xlsx)
                          </span>
                          <span className="text-[10px] px-2 py-0.5 rounded-md bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 font-medium">
                            Sheet: Budgets · 100% Exact
                          </span>
                        </div>
                      </div>
                    </div>
                  )}

                  {previewTab === 'rag' && (
                    <div className="space-y-3.5 text-xs sm:text-sm">
                      <div className="flex justify-end">
                        <div className="px-4 py-2.5 rounded-2xl rounded-tr-xs bg-blue-50 dark:bg-blue-600/15 border border-blue-200 dark:border-blue-500/30 text-slate-900 dark:text-slate-100 font-medium">
                          What is the Latency SLA Target p99 and failover RTO?
                        </div>
                      </div>

                      <div className="p-4 rounded-2xl rounded-tl-xs bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 space-y-2.5">
                        <div className="flex items-center justify-between text-[11px]">
                          <span className="flex items-center gap-1.5 font-semibold text-slate-800 dark:text-slate-200">
                            <DocMindLogo className="w-3.5 h-3.5" />
                            <span>DocMind.AI · BGE-M3 + Qdrant</span>
                          </span>
                          <span className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-medium">
                            Cosine + Lexical Rerank
                          </span>
                        </div>
                        <p className="text-slate-700 dark:text-slate-200 leading-relaxed">
                          The Latency SLA Target p99 is <strong className="text-slate-950 dark:text-white">42 milliseconds</strong>, and the failover RTO is <strong className="text-slate-950 dark:text-white">15 minutes</strong>.
                        </p>
                        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                          <span className="text-xs font-medium text-blue-600 dark:text-blue-400">
                            Source - (architecture_sla.pdf)
                          </span>
                          <span className="text-[10px] px-2 py-0.5 rounded-md bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 font-medium">
                            Page 2 · 94% Match
                          </span>
                        </div>
                      </div>
                    </div>
                  )}

                  {previewTab === 'pipeline' && (
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                          6-Stage Multi-Modal Ingestion Pipeline
                        </span>
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-emerald-600 dark:text-emerald-400">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 dark:bg-emerald-400" />
                          100% Vectorized · 14 chunks
                        </span>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                        {PIPELINE_STEPS.map((step, i) => (
                          <div
                            key={step.label}
                            className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 space-y-1"
                          >
                            <div className="flex items-center justify-between">
                              <CdnIcon
                                icon={step.icon}
                                className="w-4 h-4 text-emerald-600 dark:text-emerald-400"
                              />
                              <span className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400">0{i + 1} ✓</span>
                            </div>
                            <div className="text-xs font-semibold text-slate-900 dark:text-slate-100">
                              {step.label}
                            </div>
                            <div className="text-[11px] text-slate-500 dark:text-slate-400">
                              {step.detail}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* Bottom Mock Prompt Bar */}
                <div className="px-5 py-2.5 border-t border-slate-200/70 dark:border-slate-800/70 bg-slate-50/40 dark:bg-slate-950/30 flex items-center justify-between gap-3">
                  <span className="text-[11px] text-slate-400 dark:text-slate-500 truncate">
                    Ask a question about{' '}
                    <span className="text-slate-600 dark:text-slate-300 font-medium">
                      {previewTab === 'tabular'
                        ? 'enterprise_budgets.xlsx'
                        : previewTab === 'rag'
                          ? 'architecture_sla.pdf'
                          : 'security_policy.md'}
                    </span>
                    ...
                  </span>
                  <button
                    type="button"
                    onClick={onEnterWorkspace}
                    className="h-7 px-3 rounded-lg bg-slate-900 hover:bg-slate-800 dark:bg-slate-100 dark:hover:bg-white text-white dark:text-slate-950 text-[11px] font-medium inline-flex items-center gap-1 flex-shrink-0 cursor-pointer"
                  >
                    <span>Open Chat</span>
                    <CdnIcon icon="solar:arrow-right-linear" className="w-3 h-3" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Embedded 3-Step Workflow Strip inside Window 2 */}
          <div className="space-y-3 pt-2">
            <div className="text-center max-w-2xl mx-auto">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-blue-600 dark:text-blue-400">
                Workflow
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
              {WORKFLOW_STEPS.map((item) => (
                <div
                  key={item.step}
                  className="rounded-xl border border-slate-200 dark:border-slate-800/80 bg-white dark:bg-slate-900/50 p-4 space-y-2"
                >
                  <span className="inline-block text-[11px] font-mono font-semibold text-blue-600 dark:text-blue-400 px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/20">
                    Step {item.step}
                  </span>
                  <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {item.title}
                  </h4>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    {item.desc}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Window 3: Universal Parsers + Capabilities + Footer ───────────── */}
        <section className="min-h-[calc(100dvh-4.5rem)] flex flex-col justify-center space-y-5 py-6">
          <div className="text-center max-w-2xl mx-auto space-y-1">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Universal Parsers
            </span>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              9 Supported Document Formats
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Up to 50 MB per file · Single or batch upload
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            {FORMATS.map((fmt) => (
              <div
                key={fmt.ext}
                className="flex items-center gap-3 px-3.5 py-2.5 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 hover:border-slate-300 dark:hover:border-slate-700 transition-colors"
              >
                <div className="w-8 h-8 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200/80 dark:border-slate-800 flex items-center justify-center flex-shrink-0">
                  {renderFileIcon(fmt.sample, 'w-4.5 h-4.5')}
                </div>
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-slate-900 dark:text-slate-100">
                    .{fmt.ext.toUpperCase()}
                  </div>
                  <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                    {fmt.desc}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Core Architecture Pillars */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
            {CAPABILITIES.map((cap) => (
              <div
                key={cap.title}
                className="rounded-xl border border-slate-200 dark:border-slate-800/80 bg-white dark:bg-slate-900/50 p-4 flex flex-col justify-between gap-3"
              >
                <div className="space-y-2">
                  <div className="flex items-center gap-2.5">
                    <div className="w-8 h-8 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-center text-blue-600 dark:text-blue-400 flex-shrink-0">
                      <CdnIcon icon={cap.icon} className="w-4 h-4" />
                    </div>
                    <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {cap.title}
                    </h3>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    {cap.desc}
                  </p>
                </div>
                <div className="pt-2 border-t border-slate-100 dark:border-slate-800/60 text-[11px] font-medium text-slate-500">
                  {cap.meta}
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Site Footer */}
      <Footer
        onEnterWorkspace={onEnterWorkspace}
        onOpenUpload={onOpenUpload}
      />
    </div>
  );
};
