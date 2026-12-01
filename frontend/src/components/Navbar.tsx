import React from 'react';

interface NavbarProps {
  onOpenUpload?: () => void;
  documentCount?: number;
}

const ICONS = {
  brand: 'https://api.iconify.design/fluent-color/bot-sparkle-24.svg',
  gemini: 'https://api.iconify.design/logos/google-gemini.svg',
  huggingface: 'https://api.iconify.design/logos/hugging-face-icon.svg',
  qdrant: 'https://api.iconify.design/logos/qdrant-icon.svg',
  upload: 'https://api.iconify.design/solar/cloud-upload-bold-duotone.svg?color=%23ffffff',
};

export const Navbar: React.FC<NavbarProps> = ({ onOpenUpload, documentCount }) => {
  return (
    <header className="h-16 border-b border-slate-800/80 bg-slate-950/85 backdrop-blur-xl px-5 sm:px-6 flex items-center justify-between sticky top-0 z-30 select-none transition-all">
      {/* Left: Brand Identity */}
      <div className="flex items-center gap-3.5">
        <div className="relative group">
          <div className="w-10 h-10 rounded-xl bg-slate-900/90 border border-slate-700/80 flex items-center justify-center shadow-lg shadow-blue-600/15 transition-transform duration-300 group-hover:scale-105">
            <img
              src={ICONS.brand}
              alt="DocMind.AI Logo"
              className="w-6 h-6 object-contain"
            />
          </div>
        </div>

        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-bold text-slate-100 tracking-tight text-base sm:text-lg flex items-center">
              DocMind
              <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-cyan-300 bg-clip-text text-transparent ml-0.5">
                .AI
              </span>
            </h1>
            <span className="text-[10px] font-semibold tracking-wider px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/25 shadow-sm">
              PRO
            </span>
          </div>
          <p className="text-[11px] text-slate-400 hidden sm:block">
            Intelligent Multi-Modal Document RAG
          </p>
        </div>
      </div>

      {/* Middle: Architecture & Intelligence Engine Capsules (Hidden on small screens) */}
      <div className="hidden lg:flex items-center gap-2.5">
        {/* Active LLM Capsule */}
        <div
          className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-300 text-xs font-medium shadow-sm"
          title="Conversational LLM Engine"
        >
          <img
            src={ICONS.gemini}
            alt="Google Gemini"
            className="w-3.5 h-3.5 object-contain"
          />
          <span>Gemini 3 Flash</span>
        </div>

        {/* Vector Embeddings Capsule */}
        <div
          className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/25 text-indigo-300 text-xs font-medium shadow-sm"
          title="Dense Vector Embedding Model"
        >
          <img
            src={ICONS.huggingface}
            alt="Hugging Face BGE-M3"
            className="w-3.5 h-3.5 object-contain"
          />
          <span>BGE-M3 (1024-D)</span>
        </div>

        {/* Qdrant Vector DB Capsule */}
        <div
          className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/25 text-cyan-300 text-xs font-medium shadow-sm"
          title="Qdrant Vector Database Engine"
        >
          <img
            src={ICONS.qdrant}
            alt="Qdrant"
            className="w-3.5 h-3.5 object-contain"
          />
          <span>Qdrant Local</span>
        </div>

        {typeof documentCount === 'number' && (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-slate-400 text-xs font-medium">
            <span className="text-slate-300 font-semibold">{documentCount}</span>
            <span>files indexed</span>
          </div>
        )}
      </div>

      {/* Right: Quick Actions */}
      <div className="flex items-center gap-2.5 sm:gap-3">
        {/* Upload Document Primary Action Button */}
        {onOpenUpload && (
          <button
            onClick={onOpenUpload}
            className="flex items-center gap-2 px-3.5 py-1.5 sm:py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-semibold shadow-lg shadow-blue-600/30 hover:shadow-blue-600/40 border border-white/10 active:scale-95 transition-all cursor-pointer"
            title="Upload and ingest documents into vector database"
          >
            <img
              src={ICONS.upload}
              alt=""
              className="w-4 h-4 object-contain"
            />
            <span>Upload Document</span>
          </button>
        )}
      </div>
    </header>
  );
};
