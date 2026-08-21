import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SourceCitations } from '../components/SourceCitations';
import type { ChatSource } from '../types';

describe('SourceCitations Component', () => {
  it('renders authentic source references for PDF and Excel', () => {
    const onSelectSource = vi.fn();
    const sources: ChatSource[] = [
      {
        document_id: 'doc-1',
        filename: 'quarterly_report.pdf',
        page: 12,
        score: 0.88,
      },
      {
        document_id: 'doc-2',
        filename: 'sales_data.xlsx',
        sheet: 'Q3_Sales',
        row: 45,
        score: 0.92,
      },
    ];

    render(<SourceCitations sources={sources} onSelectSource={onSelectSource} />);

    expect(screen.getByText('quarterly_report.pdf')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('88%')).toBeInTheDocument();

    expect(screen.getByText('sales_data.xlsx')).toBeInTheDocument();
    expect(screen.getByText('Q3_Sales')).toBeInTheDocument();
    expect(screen.getByText('45')).toBeInTheDocument();
    expect(screen.getByText('92%')).toBeInTheDocument();
  });

  it('triggers onSelectSource callback when a citation card is clicked', () => {
    const onSelectSource = vi.fn();
    const sources: ChatSource[] = [
      {
        document_id: 'doc-1',
        filename: 'handbook.pdf',
        page: 5,
        score: 0.85,
        cited_text_snippet: 'Standard operational protocol requires encryption.',
      },
    ];

    render(<SourceCitations sources={sources} onSelectSource={onSelectSource} />);

    const card = screen.getByText('handbook.pdf').closest('button');
    expect(card).toBeInTheDocument();
    if (card) {
      fireEvent.click(card);
      expect(onSelectSource).toHaveBeenCalledWith(sources[0]);
    }
  });

  it('returns null when sources list is empty', () => {
    const onSelectSource = vi.fn();
    const { container } = render(<SourceCitations sources={[]} onSelectSource={onSelectSource} />);
    expect(container.firstChild).toBeNull();
  });
});
