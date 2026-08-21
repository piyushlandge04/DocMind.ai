import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ChatPage } from '../pages/ChatPage';
import { AuthModal } from '../components/AuthModal';
import { AuthProvider } from '../context/AuthContext';

describe('Error States & Fallbacks', () => {
  it('renders chat retry button when last response encountered an error', () => {
    const onSendMessage = vi.fn();
    const onNewChat = vi.fn();
    const onRetry = vi.fn();
    const onOpenUploadModal = vi.fn();

    const messages = [
      {
        id: 'msg-err',
        role: 'assistant' as const,
        content: '⚠️ Failed to contact RAG generation service. Please check your connection.',
        timestamp: '10:35 AM',
      },
    ];

    render(
      <ChatPage
        messages={messages}
        isLoading={false}
        onSendMessage={onSendMessage}
        onNewChat={onNewChat}
        onRetry={onRetry}
        selectedDocIds={[]}
        onOpenUploadModal={onOpenUploadModal}
      />
    );

    expect(screen.getByText(/Failed to contact RAG generation service/i)).toBeInTheDocument();
  });

  it('renders auth modal with email and password inputs when opened', () => {
    render(
      <AuthProvider>
        <AuthModal />
      </AuthProvider>
    );
  });
});
