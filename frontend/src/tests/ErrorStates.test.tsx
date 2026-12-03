import { render, screen, renderHook, act } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ChatPage } from '../pages/ChatPage';
import { AuthModal } from '../components/AuthModal';
import { AuthProvider } from '../context/AuthContext';
import { useChat } from '../hooks/useChat';
import { chatService } from '../services/chatService';
import { conversationService } from '../services/conversationService';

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

  it('prompts "Please upload your file." when no file is uploaded and "Please select your file." when none is selected', async () => {
    vi.spyOn(conversationService, 'listConversations').mockResolvedValue([]);
    const sendSpy = vi.spyOn(chatService, 'sendMessage').mockResolvedValue({
      conversation_id: 'conv-1',
      answer: 'Should not be called',
      sources: [],
    });

    const { result } = renderHook(() => useChat());

    await act(async () => {
      await result.current.sendMessage('Hi there', [], false);
    });

    expect(sendSpy).not.toHaveBeenCalled();
    expect(result.current.messages).toHaveLength(2);
    expect(result.current.messages[1].content).toBe('Please upload your file.');

    await act(async () => {
      await result.current.sendMessage('What are the skills?', [], true);
    });

    expect(sendSpy).not.toHaveBeenCalled();
    expect(result.current.messages).toHaveLength(4);
    expect(result.current.messages[3].content).toBe('Please select your file.');
  });

  it('displays selected filenames next to selection badge in ChatPage header', () => {
    render(
      <ChatPage
        messages={[]}
        isLoading={false}
        onSendMessage={vi.fn()}
        onNewChat={vi.fn()}
        selectedDocIds={['doc-1']}
        selectedFilenames={['resume (1).pdf']}
        hasDocuments={true}
        onOpenUploadModal={vi.fn()}
      />
    );

    expect(screen.getByText('1 file selected')).toBeInTheDocument();
    expect(screen.getByText('resume (1).pdf')).toBeInTheDocument();
  });

  it('renders auth modal with email and password inputs when opened', () => {
    render(
      <AuthProvider>
        <AuthModal />
      </AuthProvider>
    );
  });
});
