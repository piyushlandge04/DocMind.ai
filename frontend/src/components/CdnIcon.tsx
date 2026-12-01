import React from 'react';

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'iconify-icon': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          icon: string;
          width?: string | number;
          height?: string | number;
        },
        HTMLElement
      >;
    }
  }
}

interface CdnIconProps {
  icon: string;
  className?: string;
}

/**
 * Renders vector icons dynamically fetched from the Iconify internet CDN
 * without bundling local generated icon sets.
 */
export const CdnIcon: React.FC<CdnIconProps> = ({ icon, className = 'w-4 h-4' }) => {
  return (
    <span
      className={`inline-flex items-center justify-center shrink-0 ${className}`}
      aria-hidden="true"
    >
      <iconify-icon icon={icon} width="100%" height="100%" />
    </span>
  );
};
