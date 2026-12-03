import React, { useState, useRef, useEffect } from 'react';
import { CdnIcon } from '../components/CdnIcon';
import { DocMindLogo } from '../components/DocMindLogo';
import { ChatInput } from '../components/ChatInput';
import { ChatMessage } from '../components/ChatMessage';
import { SourceDrawer } from '../components/SourceDrawer';
import { renderFileIcon } from '../utils/fileIcon';
import type { ChatMessage as ChatMessageType, ChatSource } from '../types';

interface ChatPageProps {
  messages: ChatMessageType[];
  isLoading: boolean;
  onSendMessage: (question: string) => void;
  onNewChat: () => void;
  onRetry?: () => void;
  selectedDocIds: string[];
  selectedFilenames?: string[];
  hasDocuments?: boolean;
  onOpenUploadModal: () => void;
}

export const ChatPage: React.FC<ChatPageProps> = ({
  messages,
  isLoading,
  onSendMessage,
  onNewChat,
  onRetry,
  selectedDocIds,
  selectedFilenames = [],
  hasDocuments = true,
  onOpenUploadModal,
}) => {
  const [activeSource, setActiveSource] = useState<ChatSource | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll on new message or loading state changes
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden overscroll-none relative bg-slate-50/60 dark:bg-slate-950/30 transition-colors duration-200">
      {/* Top Conversation Header */}
      <div className="h-12 border-b border-slate-200/70 dark:border-slate-800/60 bg-white/70 dark:bg-slate-950/60 px-6 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
        <div className="flex items-center gap-2 min-w-0 flex-1 mr-3">
          <span className="font-semibold text-slate-800 dark:text-slate-200 flex-shrink-0">Chat Session</span>
          {selectedDocIds.length > 0 ? (
            <div className="flex items-center gap-1.5 min-w-0">
              <span className="px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-500/10 border border-blue-200 dark:border-blue-500/20 text-blue-600 dark:text-blue-400 font-medium flex-shrink-0">
                {selectedDocIds.length} file{selectedDocIds.length > 1 ? 's' : ''} selected
              </span>
              {selectedFilenames.slice(0, 3).map((name, idx) => (
                <span
                  key={`${name}-${idx}`}
                  title={name}
                  className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-200 font-medium max-w-[210px] truncate"
                >
                  {renderFileIcon(name, 'w-3.5 h-3.5 flex-shrink-0')}
                  <span className="truncate">{name}</span>
                </span>
              ))}
              {selectedFilenames.length > 3 && (
                <span
                  title={selectedFilenames.slice(3).join(', ')}
                  className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 text-[11px] font-medium flex-shrink-0"
                >
                  +{selectedFilenames.length - 3} more
                </span>
              )}
            </div>
          ) : !hasDocuments ? (
            <span className="text-amber-600 dark:text-amber-400/90 font-medium">• Please upload your file to begin</span>
          ) : (
            <span className="text-amber-600 dark:text-amber-400/90 font-medium">• Please select a file from the sidebar</span>
          )}
        </div>

        {messages.length > 0 && (
          <button
            onClick={onNewChat}
            className="flex items-center gap-1 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800 px-2.5 py-1 rounded-lg transition-colors font-medium cursor-pointer"
          >
            <CdnIcon icon="solar:chat-round-plus-bold" className="w-3.5 h-3.5" />
            New Chat
          </button>
        )}
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden overscroll-contain px-4 py-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center p-6 text-center max-w-xl mx-auto space-y-4 animate-fadeIn">
            {/* Hero Icon */}
            <div className="w-14 h-14 rounded-2xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 flex items-center justify-center shadow-lg shadow-blue-500/5 dark:shadow-blue-500/10">
              <DocMindLogo className="w-8 h-8" />
            </div>

            <div className="space-y-1.5">
              <h2 className="text-2xl font-semibold text-slate-900 dark:text-slate-100 tracking-tight">
                How can I help you today?
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Ask questions, analyze datasets and spreadsheets, or chat naturally with your files.
              </p>
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto w-full space-y-4">
            {messages.map((msg, index) => {
              const isLatestAssistant = index === messages.length - 1 && msg.role === 'assistant';
              return (
                <ChatMessage
                  key={msg.id}
                  message={msg}
                  isLatestAssistant={isLatestAssistant}
                  onSelectSource={(src) => setActiveSource(src)}
                  onRetry={onRetry}
                />
              );
            })}

            {/* Typing Loader Indicator */}
            {isLoading && (
              <div className="flex gap-3.5 justify-start w-full animate-fadeIn">
                <div className="w-8 h-8 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 flex items-center justify-center shadow-xs">
                  <DocMindLogo className="w-4.5 h-4.5 animate-pulse" />
                </div>
                <div className="bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 rounded-2xl rounded-tl-xs p-4 flex items-center gap-3 text-xs text-slate-500 dark:text-slate-400 shadow-xs dark:shadow-none">
                  <span>Searching Qdrant & synthesizing answer</span>
                  <span className="flex gap-1 items-center">
                    <span
                      className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce"
                      style={{ animationDelay: '0ms' }}
                    />
                    <span
                      className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce"
                      style={{ animationDelay: '150ms' }}
                    />
                    <span
                      className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce"
                      style={{ animationDelay: '300ms' }}
                    />
                  </span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input Section */}
      <div className="border-t border-slate-200/70 dark:border-slate-800/60 bg-white/80 dark:bg-slate-950/80 backdrop-blur-md pt-2 transition-colors duration-200">
        <ChatInput
          onSendMessage={onSendMessage}
          isLoading={isLoading}
          onOpenUpload={onOpenUploadModal}
        />
      </div>

      {/* Slide-over Source Drawer */}
      <SourceDrawer source={activeSource} onClose={() => setActiveSource(null)} />
    </div>
  );
};

