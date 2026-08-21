import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { Sidebar } from '../components/Sidebar';
import { AuthProvider } from '../context/AuthContext';
import type { ConversationThread, DocumentItem } from '../types';

describe('Sidebar Component', () => {
  const mockConversations: ConversationThread[] = [
    {
      id: 'conv-1',
      title: 'Financial Q3 Discussion',
      created_at: '2026-08-19T00:00:00Z',
      updated_at: '2026-08-19T01:00:00Z',
      message_count: 4,
    },
    {
      id: 'conv-2',
      title: 'Engineering Architecture',
      created_at: '2026-08-19T02:00:00Z',
      updated_at: '2026-08-19T02:30:00Z',
      message_count: 2,
    },
  ];

  const mockDocuments: DocumentItem[] = [
    {
      id: 'doc-1',
      filename: 'sales.xlsx',
      original_filename: 'sales.xlsx',
      file_type: 'xlsx',
      file_size: 10240,
      status: 'completed',
      created_at: '2026-08-19T00:00:00Z',
      updated_at: '2026-08-19T00:00:00Z',
    },
  ];

  it('renders conversations list and handles new chat trigger', () => {
    const onNewChat = vi.fn();
    const onSelectConversation = vi.fn();
    const onToggleDocFilter = vi.fn();

    render(
      <AuthProvider>
        <Sidebar
          conversations={mockConversations}
          currentConversationId="conv-1"
          onSelectConversation={onSelectConversation}
          onNewChat={onNewChat}
          documents={mockDocuments}
          selectedDocIds={[]}
          onToggleDocFilter={onToggleDocFilter}
        />
      </AuthProvider>
    );

    expect(screen.getByText('Financial Q3 Discussion')).toBeInTheDocument();
    expect(screen.getByText('Engineering Architecture')).toBeInTheDocument();

    const newChatBtn = screen.getByRole('button', { name: /New Chat/i });
    fireEvent.click(newChatBtn);
    expect(onNewChat).toHaveBeenCalled();
  });

  it('handles selecting an existing conversation thread', () => {
    const onSelectConversation = vi.fn();
    const onNewChat = vi.fn();
    const onToggleDocFilter = vi.fn();

    render(
      <AuthProvider>
        <Sidebar
          conversations={mockConversations}
          currentConversationId="conv-1"
          onSelectConversation={onSelectConversation}
          onNewChat={onNewChat}
          documents={mockDocuments}
          selectedDocIds={[]}
          onToggleDocFilter={onToggleDocFilter}
        />
      </AuthProvider>
    );

    const threadBtn = screen.getByText('Engineering Architecture');
    fireEvent.click(threadBtn);
    expect(onSelectConversation).toHaveBeenCalledWith('conv-2');
  });
});
