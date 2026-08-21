import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ChatMessage } from '../components/ChatMessage';
import type { ChatMessage as ChatMessageType } from '../types';

describe('ChatMessage Component', () => {
  it('renders user message bubble with text and timestamp', () => {
    const onSelectSource = vi.fn();
    const userMsg: ChatMessageType = {
      id: 'msg-1',
      role: 'user',
      content: 'What was our total revenue in 2025?',
      timestamp: '10:30 AM',
    };

    render(<ChatMessage message={userMsg} onSelectSource={onSelectSource} />);

    expect(screen.getByText('What was our total revenue in 2025?')).toBeInTheDocument();
    expect(screen.getByText('10:30 AM')).toBeInTheDocument();
    expect(screen.getByText('You')).toBeInTheDocument();
  });

  it('renders assistant message with markdown and timestamps', () => {
    const assistantMsg: ChatMessageType = {
      id: 'msg-2',
      role: 'assistant',
      content: 'The total revenue in 2025 was $4,500,000 according to Q4 financials.',
      timestamp: '10:31 AM',
    };

    render(<ChatMessage message={assistantMsg} />);

    expect(screen.getByText(/The total revenue in 2025 was/i)).toBeInTheDocument();
    expect(screen.getByText('10:31 AM')).toBeInTheDocument();
    expect(screen.getByText('DocMind.AI')).toBeInTheDocument();
  });
});
