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
}) => {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState('');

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

  return (
    <aside className="w-72 border-r border-slate-800/80 bg-slate-950/70 flex flex-col h-full overflow-hidden select-none">
      {/* New Conversation Button */}
      <div className="p-4 border-b border-slate-800/60">
        <button
          onClick={onNewChat}
          className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-semibold py-2.5 px-4 rounded-xl shadow-lg shadow-blue-600/20 transition-all active:scale-[0.98] cursor-pointer"
        >
          <CdnIcon icon="solar:chat-round-plus-bold" className="w-4 h-4" />
          New Chat
        </button>
      </div>

      {/* Main Scrollable Area */}
      <div className="flex-1 overflow-y-auto p-3 space-y-6">
        {/* Document Search Filter Context */}
        <div>
          <div className="flex items-center justify-between px-2 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Active Context ({selectedDocIds.length === 0 ? 'All' : selectedDocIds.length})
            </span>
          </div>

          <div className="space-y-1">
            {documents.length === 0 ? (
              <p className="text-xs text-slate-500 px-2 py-1 italic">No documents uploaded yet</p>
            ) : (
              documents.slice(0, 6).map((doc) => {
                const isSelected = selectedDocIds.includes(doc.id);
                const badge = getFileTypeBadge(doc.file_type);
                return (
                  <button
                    key={doc.id}
                    onClick={() => onToggleDocFilter(doc.id)}
                    className={`w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs transition-colors text-left group cursor-pointer ${
                      isSelected
                        ? 'bg-blue-500/10 border border-blue-500/30 text-blue-300'
                        : 'text-slate-400 hover:bg-slate-900/60 hover:text-slate-200 border border-transparent'
                    }`}
                  >
                    {isSelected ? (
                      <CdnIcon icon="solar:check-square-bold" className="w-3.5 h-3.5 text-blue-400 flex-shrink-0" />
                    ) : (
                      <CdnIcon icon="solar:stop-linear" className="w-3.5 h-3.5 text-slate-600 group-hover:text-slate-400 flex-shrink-0" />
                    )}
                    <span className="truncate flex-1 font-medium">{doc.original_filename}</span>
                    <span className={`text-[9px] px-1 py-0.5 rounded border ${badge.bg}`}>
                      {badge.label}
                    </span>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Conversation History Threads from PostgreSQL */}
        <div>
          <div className="flex items-center justify-between px-2 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Recent Threads ({conversations.length})
            </span>
          </div>

          <div className="space-y-1">
            {conversations.length === 0 ? (
              <p className="text-xs text-slate-500 px-2 py-1 italic">No previous threads</p>
            ) : (
              conversations.map((conv) => {
                const isActive = currentConversationId === conv.id;
                const isEditing = editingId === conv.id;

                if (isEditing) {
                  return (
                    <form
                      key={conv.id}
                      onSubmit={(e) => handleSaveRename(conv.id, e)}
                      className="flex items-center gap-1 bg-slate-900 border border-blue-500/60 rounded-lg p-1"
                    >
                      <input
                        type="text"
                        autoFocus
                        value={editingTitle}
                        onChange={(e) => setEditingTitle(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Escape') handleCancelRename();
                        }}
                        className="flex-1 bg-transparent px-2 py-0.5 text-xs text-slate-100 focus:outline-none"
                      />
                      <button
                        type="submit"
                        className="p-1 text-emerald-400 hover:bg-slate-800 rounded"
                        title="Save title"
                      >
                        <CdnIcon icon="solar:check-read-linear" className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        onClick={handleCancelRename}
                        className="p-1 text-slate-400 hover:bg-slate-800 rounded"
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
                    className={`group flex items-center justify-between px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                      isActive
                        ? 'bg-slate-800/90 text-blue-400 border border-slate-700'
                        : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
                    }`}
                  >
                    <button
                      onClick={() => onSelectConversation(conv.id)}
                      className="flex items-center gap-2 truncate flex-1 text-left cursor-pointer"
                    >
                      <CdnIcon icon="solar:chat-round-dots-linear" className="w-3.5 h-3.5 flex-shrink-0" />
                      <span className="truncate" title={conv.title}>
                        {conv.title}
                      </span>
                    </button>

                    {/* Actions: Rename & Delete */}
                    <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                      {onRenameConversation && (
                        <button
                          onClick={(e) => startRename(conv, e)}
                          className="p-1 text-slate-500 hover:text-blue-400 rounded transition-colors"
                          title="Rename Thread"
                        >
                          <CdnIcon icon="solar:pen-linear" className="w-3 h-3" />
                        </button>
                      )}

                      {onDeleteConversation && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onDeleteConversation(conv.id);
                          }}
                          className="p-1 text-slate-500 hover:text-rose-400 rounded transition-colors"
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
        </div>
      </div>

      {/* Sidebar Footer with Workspace Status */}
      <div className="p-3 border-t border-slate-800/60 bg-slate-950/90 flex flex-col gap-2">
        <div className="flex items-center justify-between text-[11px] text-slate-500">
          <span className="flex items-center gap-1.5">
            <CdnIcon icon="solar:database-bold-duotone" className="w-3.5 h-3.5 text-slate-400" />
            Indexed Corpus
          </span>
          <span className="font-semibold text-slate-300">{documents.length} Files</span>
        </div>

        <div className="flex items-center gap-2 pt-2 border-t border-slate-800/40 text-[11px] text-slate-400">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          <span className="truncate font-medium text-slate-300">Local Workspace Active</span>
        </div>
      </div>
    </aside>
  );
};
