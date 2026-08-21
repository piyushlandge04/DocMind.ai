import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { DocumentUploader } from '../components/DocumentUploader';

describe('DocumentUploader Component', () => {
  it('renders upload dropzone with supported format indicators', () => {
    const onAllCompleted = vi.fn();
    render(<DocumentUploader onAllCompleted={onAllCompleted} />);

    expect(screen.getByText(/Drag & drop files here/i)).toBeInTheDocument();
    expect(screen.getByText(/browse your computer/i)).toBeInTheDocument();
    expect(screen.getByText('PDF')).toBeInTheDocument();
    expect(screen.getByText('DOCX')).toBeInTheDocument();
    expect(screen.getByText('CSV')).toBeInTheDocument();
    expect(screen.getByText('PPTX')).toBeInTheDocument();
  });

  it('handles file selection via input change', async () => {
    const onAllCompleted = vi.fn();
    const { container } = render(<DocumentUploader onAllCompleted={onAllCompleted} />);

    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    expect(fileInput).toBeInTheDocument();

    const file = new File(['sample content'], 'revenue.xlsx', {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    });

    fireEvent.change(fileInput, { target: { files: [file] } });

    // File card should appear in the queue
    expect(await screen.findByText('revenue.xlsx')).toBeInTheDocument();
    expect(screen.getAllByText('EXCEL').length).toBeGreaterThan(0);
    expect(screen.getByText('Ready to Upload')).toBeInTheDocument();
  });
});
