import React, { useState, useEffect } from 'react';
import { CdnIcon } from './CdnIcon';
import { DocMindLogo } from './DocMindLogo';
import type { ChatMessage as ChatMessageType, ChatSource } from '../types';
import { MarkdownRenderer } from './MarkdownRenderer';

interface ChatMessageProps {
  message: ChatMessageType;
  onSelectSource?: (source: ChatSource) => void;
  onRetry?: () => void;
  isLatestAssistant?: boolean;
}

export const ChatMessage: React.FC<ChatMessageProps> = ({
  message,
  onRetry,
  isLatestAssistant = false,
}) => {
  const isUser = message.role === 'user';
  const isError = message.role === 'system' || message.content.startsWith('⚠️');
  const [copied, setCopied] = useState(false);

  // Typewriter effect state
  const [displayedLength, setDisplayedLength] = useState(() => {
    return !isUser && isLatestAssistant && !isError ? 0 : message.content.length;
  });
  const [isTyping, setIsTyping] = useState(() => {
    return !isUser && isLatestAssistant && !isError && message.content.length > 0;
  });

  const fullContent = message.content || '';
  const typedContent = fullContent.slice(0, displayedLength);

  useEffect(() => {
    if (isUser || isError || !isLatestAssistant || !fullContent) {
      setDisplayedLength(fullContent.length);
      setIsTyping(false);
      return;
    }

    setDisplayedLength(0);
    setIsTyping(true);

    let current = 0;
    const total = fullContent.length;
    // Dynamic chunk sizing for natural feel: 1-4 chars per tick
    const chunkSize = Math.max(1, Math.min(6, Math.floor(total / 60)));

    const interval = setInterval(() => {
      current += chunkSize;
      if (current >= total) {
        setDisplayedLength(total);
        setIsTyping(false);
        clearInterval(interval);
      } else {
        setDisplayedLength(current);
      }
    }, 15);

    return () => clearInterval(interval);
  }, [message.id, fullContent, isUser, isError, isLatestAssistant]);

  const handleSkipTyping = () => {
    if (isTyping) {
      setDisplayedLength(fullContent.length);
      setIsTyping(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div
      onClick={handleSkipTyping}
      className={`flex gap-3.5 ${isUser ? 'justify-end' : 'justify-start'} w-full group transition-all`}
    >
      {/* AI / Error Avatar (on left) */}
      {!isUser && (
        <div className="flex-shrink-0 pt-1">
          {isError ? (
            <div className="w-8 h-8 rounded-xl bg-rose-100 dark:bg-rose-600/20 border border-rose-200 dark:border-rose-500/40 flex items-center justify-center text-rose-600 dark:text-rose-400 shadow-xs">
              <CdnIcon icon="solar:danger-triangle-bold" className="w-4 h-4" />
            </div>
          ) : (
            <div className="w-8 h-8 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 flex items-center justify-center shadow-sm dark:shadow-md dark:shadow-blue-500/10">
              <DocMindLogo className="w-4.5 h-4.5" />
            </div>
          )}
        </div>
      )}

      {/* Message Card Body */}
      <div
        className={`max-w-[85%] md:max-w-[80%] rounded-2xl p-4 md:p-5 shadow-xs transition-all ${
          isUser
            ? 'bg-blue-50 dark:bg-blue-600/15 border border-blue-200 dark:border-blue-500/30 text-slate-900 dark:text-slate-100 rounded-tr-xs'
            : isError
            ? 'bg-rose-50 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-500/30 text-slate-800 dark:text-slate-200 rounded-tl-xs'
            : 'bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 text-slate-800 dark:text-slate-200 rounded-tl-xs'
        }`}
      >
        {/* Card Header (Meta & Actions) */}
        <div className="flex items-center justify-between gap-3 mb-2">
          <div className="flex items-center gap-2">
            <span className={`text-xs font-bold ${isUser ? 'text-blue-700 dark:text-blue-300' : isError ? 'text-rose-600 dark:text-rose-300' : 'text-slate-900 dark:text-slate-200'}`}>
              {isUser ? 'You' : 'DocMind.AI'}
            </span>
            <span className="text-[10px] text-slate-400 dark:text-slate-500 font-medium">{message.timestamp}</span>
            {isTyping && (
              <span className="text-[10px] text-blue-600 dark:text-blue-400 font-medium animate-pulse">
                typing...
              </span>
            )}
          </div>

          <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100 transition-opacity">
            {!isUser && !isError && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleCopy();
                }}
                className="p-1 rounded-lg text-slate-400 dark:text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
                title="Copy response"
              >
                {copied ? <CdnIcon icon="solar:check-read-linear" className="w-3.5 h-3.5 text-emerald-500 dark:text-emerald-400" /> : <CdnIcon icon="solar:copy-linear" className="w-3.5 h-3.5" />}
              </button>
            )}
            {isError && onRetry && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onRetry();
                }}
                className="flex items-center gap-1 text-[11px] font-semibold text-rose-600 dark:text-rose-400 hover:text-rose-700 dark:hover:text-rose-300 bg-rose-100 dark:bg-rose-500/10 hover:bg-rose-200/70 dark:hover:bg-rose-500/20 px-2 py-0.5 rounded-md transition-colors cursor-pointer"
              >
                <CdnIcon icon="solar:restart-bold" className="w-3 h-3" />
                Retry
              </button>
            )}
          </div>
        </div>

        {/* Message Content with Typing Effect */}
        <div className="text-sm text-slate-800 dark:text-slate-200 leading-relaxed font-normal select-text selection:bg-blue-500/20 dark:selection:bg-blue-500/30">
          {isUser ? (
            <p className="whitespace-pre-wrap font-medium">{message.content}</p>
          ) : (
            <div className="inline">
              <MarkdownRenderer content={typedContent} />
              {isTyping && (
                <span className="inline-block w-1.5 h-4 ml-0.5 bg-blue-500 dark:bg-blue-400 animate-pulse rounded-xs align-middle" />
              )}
            </div>
          )}
        </div>
      </div>

      {/* User Avatar (on right) */}
      {isUser && (
        <div className="flex-shrink-0 pt-1">
          <div className="w-8 h-8 rounded-xl bg-slate-200 dark:bg-gradient-to-tr dark:from-slate-700 dark:to-slate-800 border border-slate-300/70 dark:border-slate-600/40 flex items-center justify-center text-slate-700 dark:text-slate-200 shadow-xs">
            <CdnIcon icon="solar:user-bold-duotone" className="w-4 h-4" />
          </div>
        </div>
      )}
    </div>
  );
};


