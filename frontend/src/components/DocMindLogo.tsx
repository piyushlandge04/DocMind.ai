import React, { useId } from 'react';

interface DocMindLogoProps {
  className?: string;
}

/**
 * Minimal geometric SVG monogram for DocMind.AI:
 * a clean document frame paired with a neural AI spark node.
 */
export const DocMindLogo: React.FC<DocMindLogoProps> = ({ className = 'w-5 h-5' }) => {
  const gradId = useId();

  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="DocMind.AI Logo"
      className={className}
    >
      <defs>
        <linearGradient id={gradId} x1="4" y1="3" x2="21" y2="21" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#60A5FA" />
          <stop offset="55%" stopColor="#818CF8" />
          <stop offset="100%" stopColor="#22D3EE" />
        </linearGradient>
      </defs>

      {/* Minimal open document frame */}
      <path
        d="M13.25 3.75H7.5C6.11929 3.75 5 4.86929 5 6.25V17.75C5 19.1307 6.11929 20.25 7.5 20.25H16.5C17.8807 20.25 19 19.1307 19 17.75V11.75"
        stroke={`url(#${gradId})`}
        strokeWidth="1.85"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Document content lines */}
      <path
        d="M8.75 11.75H12.25M8.75 15.25H14.25"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
        className="text-slate-700 dark:text-slate-200"
      />

      {/* AI neural spark */}
      <path
        d="M18.25 2.75L19.05 5.15L21.45 5.95L19.05 6.75L18.25 9.15L17.45 6.75L15.05 5.95L17.45 5.15L18.25 2.75Z"
        fill={`url(#${gradId})`}
      />
    </svg>
  );
};
