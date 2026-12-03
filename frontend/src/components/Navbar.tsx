import React from 'react';
import { CdnIcon } from './CdnIcon';
import { DocMindLogo } from './DocMindLogo';
import { useTheme } from '../context/ThemeContext';

export type AppPage = 'home' | 'workspace';

interface NavbarProps {
  activePage?: AppPage;
  onNavigate?: (page: AppPage) => void;
  onOpenUpload?: () => void;
  documentCount?: number;
  selectedCount?: number;
}

export const Navbar: React.FC<NavbarProps> = ({
  activePage = 'workspace',
  onNavigate,
  onOpenUpload,
  documentCount,
  selectedCount,
}) => {
  const { theme, toggleTheme } = useTheme();
  const hasDocs = typeof documentCount === 'number' && documentCount > 0;
  const isHome = activePage === 'home';

  return (
    <header className="h-18 flex-shrink-0 border-b border-slate-200/80 dark:border-slate-800/70 bg-white/90 dark:bg-[#090d16]/90 backdrop-blur-md px-5 sm:px-6 flex items-center justify-between sticky top-0 z-30 select-text transition-colors duration-200">
      {/* Left: Brand Identity */}
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={() => onNavigate?.('home')}
          disabled={!onNavigate}
          className={`flex items-center gap-2.5 text-left ${
            onNavigate ? 'cursor-pointer hover:opacity-90 transition-opacity' : 'cursor-default'
          }`}
          title="DocMind.AI Home"
        >
          <div className="w-9 h-9 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-center shadow-xs">
            <DocMindLogo className="w-5 h-5" />
          </div>

          <div className="flex items-baseline gap-2">
            <h1 className="font-semibold text-slate-900 dark:text-slate-100 tracking-tight text-sm sm:text-base whitespace-nowrap">
              DocMind<span className="text-blue-600 dark:text-blue-400">.AI</span>
            </h1>
            <span className="hidden sm:inline text-xs font-normal text-slate-500 dark:text-slate-400 whitespace-nowrap">
              Enterprise Document Intelligence Platform
            </span>
          </div>
        </button>

        {/* Minimal 2-Page Navigation Switcher: Home | Workspace */}
        {onNavigate && (
          <nav
            aria-label="Primary Navigation"
            className="flex items-center p-0.5 rounded-lg bg-slate-100 dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800"
          >
            <button
              type="button"
              onClick={() => onNavigate('home')}
              aria-current={isHome ? 'page' : undefined}
              className={`h-7 px-3 rounded-md text-xs font-medium inline-flex items-center gap-1.5 transition-all cursor-pointer ${
                isHome
                  ? 'bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <CdnIcon icon="solar:home-2-linear" className="w-3.5 h-3.5" />
              <span>Home</span>
            </button>

            <button
              type="button"
              onClick={() => onNavigate('workspace')}
              aria-current={!isHome ? 'page' : undefined}
              className={`h-7 px-3 rounded-md text-xs font-medium inline-flex items-center gap-1.5 transition-all cursor-pointer ${
                !isHome
                  ? 'bg-white dark:bg-slate-800 text-slate-900 dark:text-white shadow-xs'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <CdnIcon icon="solar:chat-square-code-linear" className="w-3.5 h-3.5" />
              <span>Workspace</span>
            </button>
          </nav>
        )}
      </div>

      {/* Right: Context Counter, Theme Toggle & Action */}
      <div className="flex items-center gap-2.5">
        {!isHome && typeof documentCount === 'number' && (
          <div className="hidden sm:flex items-center gap-2 px-2.5 py-1 rounded-md bg-slate-100/80 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800/80 text-[11px] text-slate-500 dark:text-slate-400">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                hasDocs && selectedCount && selectedCount > 0
                  ? 'bg-emerald-500 dark:bg-emerald-400'
                  : hasDocs
                  ? 'bg-amber-500 dark:bg-amber-400'
                  : 'bg-slate-400 dark:bg-slate-600'
              }`}
            />
            <span>
              <strong className="font-medium text-slate-800 dark:text-slate-200">{documentCount}</strong>{' '}
              {documentCount === 1 ? 'file' : 'files'}
              {typeof selectedCount === 'number' && hasDocs && (
                <span className="text-slate-400 dark:text-slate-500"> · {selectedCount} selected</span>
              )}
            </span>
          </div>
        )}

        {/* Light / Dark Mode Switcher */}
        <button
          type="button"
          onClick={toggleTheme}
          aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
          title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
          className="w-9 h-9 rounded-lg bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-900 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-800 text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white flex items-center justify-center transition-colors cursor-pointer"
        >
          <CdnIcon
            icon={theme === 'dark' ? 'solar:sun-2-linear' : 'solar:moon-linear'}
            className="w-4 h-4"
          />
        </button>

        {isHome && onNavigate ? (
          <button
            type="button"
            onClick={() => onNavigate('workspace')}
            className="h-9 px-4 rounded-lg bg-slate-900 hover:bg-slate-800 text-white dark:bg-slate-100 dark:hover:bg-white dark:text-slate-950 text-xs font-medium inline-flex items-center gap-1.5 transition-colors active:scale-[0.98] cursor-pointer shadow-xs"
          >
            <span>Open Workspace</span>
            <CdnIcon icon="solar:arrow-right-linear" className="w-3.5 h-3.5" />
          </button>
        ) : (
          onOpenUpload && (
            <button
              type="button"
              onClick={onOpenUpload}
              className="h-9 px-4 rounded-lg bg-slate-900 hover:bg-slate-800 text-white dark:bg-slate-100 dark:hover:bg-white dark:text-slate-950 text-xs font-medium inline-flex items-center gap-1.5 transition-colors active:scale-[0.98] cursor-pointer shadow-xs"
              title="Upload and index a document"
            >
              <CdnIcon icon="solar:upload-minimalistic-linear" className="w-3.5 h-3.5" />
              <span>Upload File</span>
            </button>
          )
        )}
      </div>
    </header>
  );
};
