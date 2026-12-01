import React from 'react';
import { CdnIcon } from '../components/CdnIcon';

const FILE_ICON_MAP: Record<string, string> = {
  pdf: 'vscode-icons:file-type-pdf2',
  docx: 'vscode-icons:file-type-word',
  doc: 'vscode-icons:file-type-word',
  xlsx: 'vscode-icons:file-type-excel',
  xls: 'vscode-icons:file-type-excel',
  csv: 'vscode-icons:file-type-excel',
  pptx: 'vscode-icons:file-type-powerpoint',
  ppt: 'vscode-icons:file-type-powerpoint',
  json: 'vscode-icons:file-type-json',
};

/**
 * Returns a real file-type icon fetched from Iconify CDN based on file extension.
 */
export function renderFileIcon(filename: string, className = 'w-4 h-4'): React.ReactNode {
  const cleanName = filename.replace(/^[a-f0-9-]{36}_/, '');
  const ext = cleanName.split('.').pop()?.toLowerCase() || '';
  const iconName = FILE_ICON_MAP[ext] ?? 'vscode-icons:file-type-text';
  return <CdnIcon icon={iconName} className={className} />;
}
