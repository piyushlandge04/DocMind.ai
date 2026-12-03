import React from 'react';
import { CdnIcon } from './CdnIcon';
import { DocMindLogo } from './DocMindLogo';

interface FooterProps {
  onEnterWorkspace: () => void;
  onOpenUpload: () => void;
}

export const Footer: React.FC<FooterProps> = ({
  onEnterWorkspace,
  onOpenUpload,
}) => {
  const scrollToSection = (id?: string) => {
    if (!id) {
      document.getElementById('landing-scroll-root')?.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <footer className="border-t border-slate-200/80 dark:border-slate-800/80 bg-white/80 dark:bg-[#070b13] text-slate-600 dark:text-slate-400 transition-colors duration-200">
      <div className="max-w-6xl mx-auto px-5 sm:px-8 py-12 space-y-10">
        {/* Top CTA Strip */}
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/80 dark:bg-[#0d1322] px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="text-center sm:text-left space-y-0.5">
            <h3 className="text-sm sm:text-base font-semibold text-slate-900 dark:text-white">
              Ready to explore your documents?
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Upload files up to 50 MB or open the workspace directly.
            </p>
          </div>
          <div className="flex items-center gap-2.5 flex-shrink-0">
            <button
              type="button"
              onClick={onOpenUpload}
              className="h-9 px-4 rounded-lg bg-white hover:bg-slate-100 dark:bg-slate-900 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700/80 text-slate-800 dark:text-slate-200 text-xs font-medium inline-flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              Upload Files
            </button>
            <button
              type="button"
              onClick={onEnterWorkspace}
              className="h-9 px-4 rounded-lg bg-slate-900 hover:bg-slate-800 text-white dark:bg-slate-100 dark:hover:bg-white dark:text-slate-950 text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              <span>Launch Workspace</span>
              <CdnIcon icon="solar:arrow-right-linear" className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* 4-Column Footer Links Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8 text-xs">
          {/* Brand Column */}
          <div className="space-y-3">
            <div className="flex items-center gap-2.5">
              <div className="w-7 h-7 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-center">
                <DocMindLogo className="w-4 h-4" />
              </div>
              <span className="font-semibold text-sm text-slate-900 dark:text-slate-100 tracking-tight">
                DocMind<span className="text-blue-600 dark:text-blue-400">.AI</span>
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Enterprise Document Intelligence Platform combining 1024-D semantic search with deterministic Pandas analytics.
            </p>
          </div>

          {/* Navigation Column */}
          <div className="space-y-3">
            <h4 className="text-[11px] font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
              Platform
            </h4>
            <ul className="space-y-2">
              <li>
                <button
                  type="button"
                  onClick={() => scrollToSection()}
                  className="hover:text-slate-900 dark:hover:text-white transition-colors cursor-pointer"
                >
                  Home Overview
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => scrollToSection('workspace-preview')}
                  className="hover:text-slate-900 dark:hover:text-white transition-colors cursor-pointer"
                >
                  Workspace Preview
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={onEnterWorkspace}
                  className="hover:text-slate-900 dark:hover:text-white transition-colors cursor-pointer"
                >
                  Open Workspace
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={onOpenUpload}
                  className="hover:text-slate-900 dark:hover:text-white transition-colors cursor-pointer"
                >
                  Upload Documents
                </button>
              </li>
            </ul>
          </div>

          {/* Capabilities Column */}
          <div className="space-y-3">
            <h4 className="text-[11px] font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
              Capabilities
            </h4>
            <ul className="space-y-2 text-slate-500 dark:text-slate-400">
              <li>9 Multi-Modal Parsers</li>
              <li>Zero-eval Pandas Engine</li>
              <li>Hybrid Lexical Reranking</li>
              <li>Source - (filename) Citations</li>
            </ul>
          </div>

          {/* Architecture Column */}
          <div className="space-y-3">
            <h4 className="text-[11px] font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
              Stack
            </h4>
            <ul className="space-y-2 text-slate-500 dark:text-slate-400">
              <li>FastAPI + SQLAlchemy Async</li>
              <li>Qdrant Vector Store</li>
              <li>BAAI/bge-m3 (1024-D)</li>
              <li>React 19 + TypeScript</li>
            </ul>
          </div>
        </div>

        {/* Bottom Copyright & Credit Row */}
        <div className="pt-6 border-t border-slate-200/80 dark:border-slate-800/70 flex flex-col sm:flex-row items-center justify-between gap-3 text-[11px] text-slate-500 dark:text-slate-500">
          <p>
            © {new Date().getFullYear()} DocMind.AI — Enterprise Document Intelligence Platform.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-4">
            <span>Built by Piyush Landge</span>
            <a
              href="https://www.piyushlandge.site"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
            >
              <CdnIcon icon="solar:global-linear" className="w-3.5 h-3.5" />
              <span>Portfolio</span>
            </a>
            <a
              href="https://www.linkedin.com/in/piyushlandge04"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
            >
              <CdnIcon icon="mdi:linkedin" className="w-3.5 h-3.5" />
              <span>LinkedIn</span>
            </a>
            <a
              href="https://github.com/piyushlandge04/DocMind.ai"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
            >
              <CdnIcon icon="mdi:github" className="w-3.5 h-3.5" />
              <span>GitHub</span>
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
};
