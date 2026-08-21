export function formatBytes(bytes: number, decimals: number = 1): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
}

export function formatDate(dateString: string): string {
  try {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(date);
  } catch {
    return dateString;
  }
}

export function getFileTypeBadge(fileType: string): { bg: string; text: string; label: string } {
  switch (fileType.toLowerCase()) {
    case 'pdf':
      return { bg: 'bg-rose-500/10 border-rose-500/30 text-rose-400', text: 'text-rose-400', label: 'PDF' };
    case 'docx':
      return { bg: 'bg-blue-500/10 border-blue-500/30 text-blue-400', text: 'text-blue-400', label: 'DOCX' };
    case 'xlsx':
    case 'xls':
      return { bg: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400', text: 'text-emerald-400', label: 'EXCEL' };
    case 'csv':
      return { bg: 'bg-teal-500/10 border-teal-500/30 text-teal-400', text: 'text-teal-400', label: 'CSV' };
    case 'json':
      return { bg: 'bg-amber-500/10 border-amber-500/30 text-amber-400', text: 'text-amber-400', label: 'JSON' };
    case 'pptx':
      return { bg: 'bg-orange-500/10 border-orange-500/30 text-orange-400', text: 'text-orange-400', label: 'PPTX' };
    case 'md':
      return { bg: 'bg-purple-500/10 border-purple-500/30 text-purple-400', text: 'text-purple-400', label: 'MD' };
    default:
      return { bg: 'bg-slate-500/10 border-slate-500/30 text-slate-400', text: 'text-slate-400', label: fileType.toUpperCase() };
  }
}
