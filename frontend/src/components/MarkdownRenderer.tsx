import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { CdnIcon } from './CdnIcon';

interface MarkdownRendererProps {
  content: string;
}

export const MarkdownRenderer: React.FC<MarkdownRendererProps> = ({ content }) => {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        code({ node, className, children, ...props }) {
          const match = /language-(\w+)/.exec(className || '');
          const isInline = !match && !String(children).includes('\n');
          const codeString = String(children).replace(/\n$/, '');

          if (isInline) {
            return (
              <code
                className="bg-slate-100 dark:bg-slate-800/90 text-blue-700 dark:text-blue-300 font-mono text-[12px] px-1.5 py-0.5 rounded border border-slate-200 dark:border-slate-700/60"
                {...props}
              >
                {children}
              </code>
            );
          }

          return <CodeBlock language={match ? match[1] : 'text'} code={codeString} />;
        },
        table({ children }) {
          return (
            <div className="overflow-x-auto my-3 border border-slate-200 dark:border-slate-800 rounded-xl bg-white dark:bg-slate-950/60 shadow-sm dark:shadow-md">
              <table className="w-full text-left text-xs text-slate-700 dark:text-slate-300 divide-y divide-slate-200 dark:divide-slate-800">
                {children}
              </table>
            </div>
          );
        },
        thead({ children }) {
          return <thead className="bg-slate-50 dark:bg-slate-900/90 text-slate-500 dark:text-slate-400 font-bold uppercase text-[10px] tracking-wider">{children}</thead>;
        },
        th({ children }) {
          return <th className="px-3.5 py-2.5 font-semibold text-slate-800 dark:text-slate-200 border-b border-slate-200 dark:border-slate-800">{children}</th>;
        },
        td({ children }) {
          return <td className="px-3.5 py-2 border-b border-slate-100 dark:border-slate-800/60 text-slate-700 dark:text-slate-300">{children}</td>;
        },
        h1({ children }) {
          return <h1 className="text-base font-bold text-slate-900 dark:text-slate-100 mt-4 mb-2">{children}</h1>;
        },
        h2({ children }) {
          return <h2 className="text-sm font-bold text-slate-900 dark:text-slate-100 mt-3 mb-1.5">{children}</h2>;
        },
        h3({ children }) {
          return <h3 className="text-xs font-bold text-slate-800 dark:text-slate-200 mt-2 mb-1">{children}</h3>;
        },
        ul({ children }) {
          return <ul className="list-disc list-inside space-y-1 my-2 text-slate-700 dark:text-slate-300">{children}</ul>;
        },
        ol({ children }) {
          return <ol className="list-decimal list-inside space-y-1 my-2 text-slate-700 dark:text-slate-300">{children}</ol>;
        },
        blockquote({ children }) {
          return (
            <blockquote className="border-l-4 border-blue-500 bg-blue-50 dark:bg-blue-500/10 px-4 py-2 rounded-r-xl my-3 text-slate-700 dark:text-slate-300 text-xs italic">
              {children}
            </blockquote>
          );
        },
        p({ children }) {
          return <p className="mb-2.5 last:mb-0 leading-relaxed text-slate-800 dark:text-slate-200">{children}</p>;
        },
        strong({ children }) {
          return <strong className="font-bold text-slate-950 dark:text-white">{children}</strong>;
        },
      }}
    >
      {content}
    </ReactMarkdown>
  );
};

interface CodeBlockProps {
  language: string;
  code: string;
}

const CodeBlock: React.FC<CodeBlockProps> = ({ language, code }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative my-3 rounded-xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/90 shadow-sm dark:shadow-xl">
      {/* Code Header Bar */}
      <div className="flex items-center justify-between px-4 py-1.5 bg-slate-100 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 text-[11px] text-slate-500 dark:text-slate-400">
        <span className="font-mono uppercase font-bold text-slate-500 dark:text-slate-400">{language}</span>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 bg-white dark:bg-slate-800/80 hover:bg-slate-200/70 dark:hover:bg-slate-800 px-2 py-0.5 rounded-md transition-colors cursor-pointer"
        >
          {copied ? <CdnIcon icon="solar:check-read-linear" className="w-3 h-3 text-emerald-500 dark:text-emerald-400" /> : <CdnIcon icon="solar:copy-linear" className="w-3 h-3" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>

      {/* Code Content */}
      <pre className="p-4 overflow-x-auto text-xs font-mono text-slate-800 dark:text-slate-200 leading-relaxed">
        <code>{code}</code>
      </pre>
    </div>
  );
};
