import React, { useState, useRef, useEffect } from 'react';
import { CdnIcon } from './CdnIcon';

interface ChatInputProps {
  onSendMessage: (question: string) => void;
  isLoading: boolean;
  disabled?: boolean;
  onOpenUpload?: () => void;
}

export const ChatInput: React.FC<ChatInputProps> = ({
  onSendMessage,
  isLoading,
  disabled,
  onOpenUpload,
}) => {
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-focus on initial mount
  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  // Re-focus whenever loading finishes or disabled state changes
  useEffect(() => {
    if (!disabled) {
      textareaRef.current?.focus();
    }
  }, [isLoading, disabled]);

  // Adjust textarea height on text change
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [text]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!text.trim() || isLoading || disabled) return;
    const query = text.trim();
    onSendMessage(query);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.focus();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="max-w-3xl mx-auto w-full px-4 pb-3">
      {/* Input Form Box */}
      <form
        onSubmit={handleSubmit}
        className={`relative bg-white dark:bg-slate-900/90 border rounded-2xl shadow-sm dark:shadow-xl transition-all duration-200 flex items-center ${
          text.trim()
            ? 'border-blue-500/60 dark:border-blue-500/50 shadow-blue-500/10 ring-2 ring-blue-500/20'
            : 'border-slate-200 dark:border-slate-800 focus-within:border-blue-500/60 dark:focus-within:border-blue-500/50 focus-within:ring-2 focus-within:ring-blue-500/20'
        }`}
      >
        {/* + File Upload Button */}
        {onOpenUpload && (
          <button
            type="button"
            onClick={onOpenUpload}
            title="Upload documents (PDF, DOCX, XLSX, XLS, CSV, TXT, JSON, MD, PPTX)"
            className="ml-3 p-2 rounded-xl text-slate-400 hover:text-blue-600 dark:hover:text-blue-300 hover:bg-slate-100 dark:hover:bg-slate-800/80 active:scale-95 transition-all flex items-center justify-center cursor-pointer flex-shrink-0"
          >
            <CdnIcon icon="solar:add-circle-linear" className="w-5 h-5" />
          </button>
        )}

        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your uploaded documents or spreadsheets..."
          rows={1}
          disabled={disabled}
          autoFocus
          className={`w-full bg-transparent py-3.5 pr-14 text-sm text-slate-900 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none resize-none max-h-44 ${
            onOpenUpload ? 'pl-2' : 'px-4'
          }`}
        />

        <button
          type="submit"
          disabled={!text.trim() || isLoading || disabled}
          className={`absolute right-3 bottom-2.5 w-8 h-8 rounded-xl text-white flex items-center justify-center transition-all cursor-pointer ${
            text.trim() && !isLoading && !disabled
              ? 'bg-gradient-to-tr from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 shadow-md shadow-blue-500/30 active:scale-95 scale-100'
              : 'bg-slate-200 dark:bg-slate-800 text-slate-400 dark:text-slate-500 opacity-60 dark:opacity-40 cursor-not-allowed'
          }`}
        >
          {isLoading ? (
            <CdnIcon icon="solar:refresh-circle-linear" className="w-4 h-4 animate-spin" />
          ) : (
            <CdnIcon icon="solar:plain-bold" className="w-4 h-4" />
          )}
        </button>
      </form>
    </div>
  );
};

