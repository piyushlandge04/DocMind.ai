import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { LandingPage } from '../pages/LandingPage';

describe('LandingPage Component', () => {
  it('renders flagship hero, interactive preview tabs, 9 formats, and triggers CTAs', () => {
    const onEnterWorkspace = vi.fn();
    const onOpenUpload = vi.fn();

    render(
      <LandingPage
        onEnterWorkspace={onEnterWorkspace}
        onOpenUpload={onOpenUpload}
        documentCount={4}
      />
    );

    expect(screen.getByText(/Turn every file into/i)).toBeInTheDocument();
    expect(screen.getByText(/9 Supported Document Formats/i)).toBeInTheDocument();
    expect(screen.getByText('.PDF')).toBeInTheDocument();
    expect(screen.getByText('.XLSX')).toBeInTheDocument();
    expect(screen.getByText('.PPTX')).toBeInTheDocument();
    expect(screen.getByText('Source - (enterprise_budgets.xlsx)')).toBeInTheDocument();

    // Switch interactive preview tabs
    fireEvent.click(screen.getByRole('button', { name: 'Document RAG' }));
    expect(screen.getByText('Source - (architecture_sla.pdf)')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Ingestion Engine' }));
    expect(screen.getByText('6-Stage Multi-Modal Ingestion Pipeline')).toBeInTheDocument();

    // Clicking a file in the preview sidebar switches mode cleanly
    fireEvent.click(screen.getByRole('button', { name: /architecture_sla\.pdf/i }));
    expect(screen.getByText('Source - (architecture_sla.pdf)')).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole('button', { name: /Open Workspace/i })[0]);
    expect(onEnterWorkspace).toHaveBeenCalledTimes(1);

    const uploadButtons = screen.getAllByRole('button', { name: /Upload/i });
    fireEvent.click(uploadButtons[0]);
    expect(onOpenUpload).toHaveBeenCalledTimes(1);

    expect(screen.getByText(/Built by Piyush Landge/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Portfolio/i })).toHaveAttribute('href', 'https://www.piyushlandge.site');
    expect(screen.getByRole('link', { name: /LinkedIn/i })).toHaveAttribute('href', 'https://www.linkedin.com/in/piyushlandge04');
    expect(screen.getByRole('link', { name: /GitHub/i })).toBeInTheDocument();
  });
});
