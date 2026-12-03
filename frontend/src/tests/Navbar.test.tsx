import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { Navbar } from '../components/Navbar';
import { ThemeProvider } from '../context/ThemeContext';

describe('Navbar Component', () => {
  it('renders brand title, file context counter, and triggers upload callback', () => {
    const onOpenUpload = vi.fn();

    render(
      <ThemeProvider>
        <Navbar
          documentCount={3}
          selectedCount={1}
          onOpenUpload={onOpenUpload}
        />
      </ThemeProvider>
    );

    expect(screen.getByRole('img', { name: 'DocMind.AI Logo' })).toBeInTheDocument();
    expect(screen.getByText(/DocMind/i)).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText(/· 1 selected/)).toBeInTheDocument();

    const uploadBtn = screen.getByRole('button', { name: /Upload File/i });
    fireEvent.click(uploadBtn);
    expect(onOpenUpload).toHaveBeenCalledTimes(1);
  });

  it('toggles between dark and light mode', () => {
    localStorage.removeItem('docmind-theme');
    render(
      <ThemeProvider>
        <Navbar documentCount={0} />
      </ThemeProvider>
    );

    expect(document.documentElement.classList.contains('dark')).toBe(true);

    const toggleToLight = screen.getByRole('button', { name: /Switch to light mode/i });
    fireEvent.click(toggleToLight);

    expect(document.documentElement.classList.contains('light')).toBe(true);
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');
    expect(localStorage.getItem('docmind-theme')).toBe('light');

    const toggleToDark = screen.getByRole('button', { name: /Switch to dark mode/i });
    fireEvent.click(toggleToDark);

    expect(document.documentElement.classList.contains('dark')).toBe(true);
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('switches cleanly between the 2 pages: Home and Workspace', () => {
    const onNavigate = vi.fn();
    render(
      <ThemeProvider>
        <Navbar activePage="home" onNavigate={onNavigate} documentCount={2} />
      </ThemeProvider>
    );

    const homeBtn = screen.getByRole('button', { name: /^Home$/i });
    const workspaceTab = screen.getByRole('button', { name: /^Workspace$/i });
    expect(homeBtn).toHaveAttribute('aria-current', 'page');
    expect(workspaceTab).not.toHaveAttribute('aria-current');

    fireEvent.click(workspaceTab);
    expect(onNavigate).toHaveBeenCalledWith('workspace');
  });
});
