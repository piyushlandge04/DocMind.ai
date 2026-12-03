import React, { useState } from 'react';
import { CdnIcon } from './CdnIcon';
import type { ConversationThread, DocumentItem } from '../types';
import { getFileTypeBadge } from '../utils/formatters';

interface SidebarProps {
  conversations: ConversationThread[];
  currentConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onNewChat: () => void;
  onRenameConversation?: (id: string, newTitle: string) => void;
  onDeleteConversation?: (id: string) => void;
  documents: DocumentItem[];
  selectedDocIds: string[];
  onToggleDocFilter: (docId: string) => void;
  onDeleteDocument?: (docId: string) => void;
  deletingDocId?: string | null;
  onSelectAllDocs?: () => void;
  onClearDocFilters?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewChat,
  onRenameConversation,
  onDeleteConversation,
  documents,
  selectedDocIds,
  onToggleDocFilter,
  onDeleteDocument,
  deletingDocId = null,
  onSelectAllDocs,
  onClearDocFilters,
}) => {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState('');
  const [isCollapsed, setIsCollapsed] = useState(false);

  const startRename = (conv: ConversationThread, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setEditingTitle(conv.title);
  };

  const handleSaveRename = (id: string, e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (editingTitle.trim() && onRenameConversation) {
      onRenameConversation(id, editingTitle.trim());
    }
    setEditingId(null);
  };

  const handleCancelRename = () => {
    setEditingId(null);
    setEditingTitle('');
  };

  const allSelected = documents.length > 0 && selectedDocIds.length === documents.length;

  if (isCollapsed) {
    return (
      <aside className="w-14 border-r border-slate-200/80 dark:border-slate-800/70 bg-white dark:bg-[#0a0f1a]/95 flex flex-col items-center py-3 gap-2.5 h-full flex-shrink-0 select-text transition-colors duration-200">
        <button
          type="button"
          onClick={() => setIsCollapsed(false)}
          className="w-9 h-9 rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/70 flex items-center justify-center transition-colors cursor-pointer"
          title="Expand sidebar"
          aria-label="Expand sidebar"
        >
          <CdnIcon icon="solar:sidebar-minimalistic-linear" className="w-4.5 h-4.5" />
        </button>

        <button
          type="button"
          onClick={onNewChat}
          className="w-9 h-9 rounded-lg bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-900 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700/80 text-slate-700 dark:text-slate-200 flex items-center justify-center transition-colors cursor-pointer"
          title="New Chat"
          aria-label="New Chat"
        >
          <CdnIcon icon="solar:pen-new-square-linear" className="w-4 h-4" />
        </button>

        <div className="mt-auto flex flex-col items-center gap-2 pb-1">
          <span
            className="w-2 h-2 rounded-full bg-emerald-500 dark:bg-emerald-400"
            title="Local Workspace Active"
          />
        </div>
      </aside>
    );
  }

  return (
    <aside className="w-72 border-r border-slate-200/80 dark:border-slate-800/70 bg-white dark:bg-[#0a0f1a]/95 flex flex-col h-full overflow-hidden flex-shrink-0 select-text transition-colors duration-200">
      {/* Top Bar: New Chat + Collapse Toggle */}
      <div className="p-3 border-b border-slate-200/70 dark:border-slate-800/60 flex items-center gap-2">
        <button
          type="button"
          onClick={onNewChat}
          className="flex-1 h-9 px-3 rounded-lg bg-slate-100 hover:bg-slate-200/80 dark:bg-slate-900 dark:hover:bg-slate-800/90 border border-slate-200 dark:border-slate-700/80 text-slate-800 dark:text-slate-100 text-xs font-medium flex items-center justify-center gap-2 transition-colors active:scale-[0.98] cursor-pointer"
        >
          <CdnIcon icon="solar:pen-new-square-linear" className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <span>New Chat</span>
        </button>

        <button
          type="button"
          onClick={() => setIsCollapsed(true)}
          className="w-9 h-9 rounded-lg text-slate-400 hover:text-slate-700 dark:text-slate-500 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70 flex items-center justify-center transition-colors cursor-pointer flex-shrink-0"
          title="Collapse sidebar"
          aria-label="Collapse sidebar"
        >
          <CdnIcon icon="solar:sidebar-minimalistic-linear" className="w-4 h-4" />
        </button>
      </div>

      {/* Scrollable Sections */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden overscroll-contain p-3 space-y-6">
        {/* Section 1: Files */}
        <section>
          <div className="flex items-center justify-between px-1.5 mb-2">
            <div className="flex items-center gap-1.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Files
              </span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400 font-medium">
                {selectedDocIds.length}/{documents.length}
              </span>
            </div>

            {documents.length > 0 && (onSelectAllDocs || onClearDocFilters) && (
              <button
                type="button"
                onClick={allSelected ? onClearDocFilters : onSelectAllDocs}
                className="text-[11px] text-slate-500 hover:text-blue-600 dark:hover:text-blue-400 transition-colors cursor-pointer"
              >
                {allSelected ? 'Clear' : 'Select all'}
              </button>
            )}
          </div>

          <div className="space-y-1 max-h-52 overflow-y-auto pr-0.5">
            {documents.length === 0 ? (
              <p className="text-xs text-slate-400 dark:text-slate-500 px-2 py-1">No files uploaded yet</p>
            ) : (
              documents.map((doc) => {
                const isSelected = selectedDocIds.includes(doc.id);
                const isDeleting = deletingDocId === doc.id;
                const badge = getFileTypeBadge(doc.file_type);
                return (
                  <div
                    key={doc.id}
                    className={`w-full flex items-center gap-1.5 px-2 py-1.5 rounded-lg text-xs transition-colors group ${
                      isSelected
                        ? 'bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/30 text-slate-900 dark:text-slate-100'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900/70 hover:text-slate-900 dark:hover:text-slate-200 border border-transparent'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => onToggleDocFilter(doc.id)}
                      className="flex items-center gap-2 flex-1 min-w-0 text-left cursor-pointer"
                    >
                      <span
                        className={`w-3.5 h-3.5 rounded flex items-center justify-center flex-shrink-0 border transition-colors ${
                          isSelected
                            ? 'bg-blue-600 dark:bg-blue-500 border-blue-600 dark:border-blue-500 text-white'
                            : 'border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900/80 group-hover:border-slate-400 dark:group-hover:border-slate-500'
                        }`}
                      >
                        {isSelected && (
                          <CdnIcon icon="solar:check-read-linear" className="w-2.5 h-2.5" />
                        )}
                      </span>
                      <span className="truncate flex-1 font-medium" title={doc.original_filename}>
                        {doc.original_filename}
                      </span>
                    </button>

                    <span className={`text-[9px] px-1 py-0.5 rounded border flex-shrink-0 ${badge.bg}`}>
                      {badge.label}
                    </span>

                    {onDeleteDocument && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteDocument(doc.id);
                        }}
                        disabled={isDeleting}
                        className="p-1 text-slate-400 dark:text-slate-500 hover:text-rose-600 dark:hover:text-rose-400 rounded opacity-70 group-hover:opacity-100 transition-all disabled:opacity-40 cursor-pointer flex-shrink-0"
                        title={`Delete ${doc.original_filename}`}
                        aria-label={`Delete ${doc.original_filename}`}
                      >
                        <CdnIcon
                          icon={isDeleting ? 'solar:refresh-circle-linear' : 'solar:trash-bin-trash-linear'}
                          className={`w-3.5 h-3.5 ${isDeleting ? 'animate-spin text-rose-500 dark:text-rose-400' : ''}`}
                        />
                      </button>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </section>

        {/* Section 2: Recent Chats */}
        <section>
          <div className="flex items-center justify-between px-1.5 mb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Chats
            </span>
            <span className="text-[10px] text-slate-400 dark:text-slate-500 font-medium">
              {conversations.length}
            </span>
          </div>

          <div className="space-y-0.5">
            {conversations.length === 0 ? (
              <p className="text-xs text-slate-400 dark:text-slate-600 px-2 py-1">No recent conversations</p>
            ) : (
              conversations.map((conv) => {
                const isActive = currentConversationId === conv.id;
                const isEditing = editingId === conv.id;

                if (isEditing) {
                  return (
                    <form
                      key={conv.id}
                      onSubmit={(e) => handleSaveRename(conv.id, e)}
                      className="flex items-center gap-1 bg-slate-100 dark:bg-slate-900 border border-blue-500/60 rounded-lg p-1"
                    >
                      <input
                        type="text"
                        autoFocus
                        value={editingTitle}
                        onChange={(e) => setEditingTitle(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Escape') handleCancelRename();
                        }}
                        className="flex-1 min-w-0 bg-transparent px-2 py-0.5 text-xs text-slate-900 dark:text-slate-100 focus:outline-none"
                      />
                      <button
                        type="submit"
                        className="p-1 text-emerald-600 dark:text-emerald-400 hover:bg-slate-200 dark:hover:bg-slate-800 rounded cursor-pointer"
                        title="Save title"
                      >
                        <CdnIcon icon="solar:check-read-linear" className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        onClick={handleCancelRename}
                        className="p-1 text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800 rounded cursor-pointer"
                        title="Cancel"
                      >
                        <CdnIcon icon="solar:close-circle-linear" className="w-3 h-3" />
                      </button>
                    </form>
                  );
                }

                return (
                  <div
                    key={conv.id}
                    className={`group flex items-center justify-between px-2.5 py-1.5 rounded-lg text-xs transition-colors ${
                      isActive
                        ? 'bg-slate-100 dark:bg-slate-800/80 text-slate-900 dark:text-slate-100 border border-slate-200 dark:border-slate-700/70 font-medium'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100/70 dark:hover:bg-slate-900/60 hover:text-slate-900 dark:hover:text-slate-200 border border-transparent'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => onSelectConversation(conv.id)}
                      className="flex items-center gap-2 truncate flex-1 min-w-0 text-left cursor-pointer"
                    >
                      <CdnIcon
                        icon="solar:chat-line-linear"
                        className={`w-3.5 h-3.5 flex-shrink-0 ${
                          isActive ? 'text-blue-600 dark:text-blue-400' : 'text-slate-400 dark:text-slate-500'
                        }`}
                      />
                      <span className="truncate" title={conv.title}>
                        {conv.title}
                      </span>
                    </button>

                    <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0">
                      {onRenameConversation && (
                        <button
                          type="button"
                          onClick={(e) => startRename(conv, e)}
                          className="p-1 text-slate-400 dark:text-slate-500 hover:text-blue-600 dark:hover:text-blue-400 rounded transition-colors cursor-pointer"
                          title="Rename Thread"
                        >
                          <CdnIcon icon="solar:pen-linear" className="w-3 h-3" />
                        </button>
                      )}

                      {onDeleteConversation && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onDeleteConversation(conv.id);
                          }}
                          className="p-1 text-slate-400 dark:text-slate-500 hover:text-rose-600 dark:hover:text-rose-400 rounded transition-colors cursor-pointer"
                          title="Delete Thread"
                        >
                          <CdnIcon icon="solar:trash-bin-trash-linear" className="w-3 h-3" />
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </section>
      </div>

      {/* Minimal Workspace Footer */}
      <div className="px-3.5 py-2.5 border-t border-slate-200/70 dark:border-slate-800/60 bg-slate-50 dark:bg-[#080c15] flex items-center justify-between text-[11px] text-slate-500">
        <span className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 dark:bg-emerald-400" />
          <span>Local Workspace</span>
        </span>
        <span className="text-slate-500 font-medium">
          {documents.length} {documents.length === 1 ? 'file' : 'files'}
        </span>
      </div>
    </aside>
  );
};
