import { useState, useEffect, useCallback } from 'react';
import { chatService } from '../services/chatService';
import { conversationService } from '../services/conversationService';
import type { ChatMessage, ChatSource, ConversationThread } from '../types';

export function useChat() {
  const [conversations, setConversations] = useState<ConversationThread[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastQuestion, setLastQuestion] = useState<string | null>(null);

  // Fetch threads from PostgreSQL on initial mount
  const fetchConversations = useCallback(async () => {
    try {
      const list = await conversationService.listConversations();
      setConversations(list);
    } catch (err) {
      console.error('Failed to fetch conversation history from backend:', err);
    }
  }, []);

  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  // Load message history from PostgreSQL whenever currentConversationId changes
  const loadConversationMessages = useCallback(async (conversationId: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const detail = await conversationService.getConversation(conversationId);
      const formattedMessages: ChatMessage[] = detail.messages.map((m) => {
        const timeStr = new Intl.DateTimeFormat('en-US', {
          hour: 'numeric',
          minute: 'numeric',
          hour12: true,
        }).format(new Date(m.created_at));

        const sources: ChatSource[] = (m.sources || []).map((s) => ({
          document_id: s.document_id || '',
          filename: s.filename || 'document',
          page: s.page,
          sheet: s.sheet,
          row: s.row,
          slide: s.slide,
          score: s.similarity_score,
          cited_text_snippet: s.cited_text_snippet,
        }));

        return {
          id: m.id,
          role: m.role,
          content: m.content,
          sources: sources.length > 0 ? sources : undefined,
          timestamp: timeStr,
        };
      });

      setMessages(formattedMessages);
    } catch (err: any) {
      console.error('Failed to load messages for conversation:', err);
      setError(err.response?.data?.message || err.message || 'Failed to load message history.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const selectConversation = (id: string) => {
    setCurrentConversationId(id);
    loadConversationMessages(id);
  };

  const startNewConversation = () => {
    setCurrentConversationId(null);
    setMessages([]);
    setError(null);
  };

  const renameConversation = async (id: string, newTitle: string) => {
    try {
      const updated = await conversationService.renameConversation(id, newTitle);
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? { ...c, title: updated.title } : c))
      );
    } catch (err: any) {
      alert(`Failed to rename conversation: ${err.response?.data?.message || err.message}`);
    }
  };

  const deleteConversation = async (id: string) => {
    if (!window.confirm('Are you sure you want to delete this conversation thread?')) {
      return;
    }

    try {
      await conversationService.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (currentConversationId === id) {
        startNewConversation();
      }
    } catch (err: any) {
      alert(`Failed to delete conversation: ${err.response?.data?.message || err.message}`);
    }
  };

  const sendMessage = async (question: string, documentIds?: string[], hasDocuments: boolean = true) => {
    if (!question.trim() || isLoading) return;

    setError(null);
    setLastQuestion(question);

    const now = Date.now();
    const nowStr = new Intl.DateTimeFormat('en-US', {
      hour: 'numeric',
      minute: 'numeric',
      hour12: true,
    }).format(new Date());

    const userMessage: ChatMessage = {
      id: `user-${now}`,
      role: 'user',
      content: question.trim(),
      timestamp: nowStr,
    };

    if (!hasDocuments) {
      const uploadFileMessage: ChatMessage = {
        id: `assistant-${now + 1}`,
        role: 'assistant',
        content: 'Please upload your file.',
        timestamp: nowStr,
      };
      setMessages((prev) => [...prev, userMessage, uploadFileMessage]);
      return;
    }

    if (!documentIds || documentIds.length === 0) {
      const selectFileMessage: ChatMessage = {
        id: `assistant-${now + 1}`,
        role: 'assistant',
        content: 'Please select your file.',
        timestamp: nowStr,
      };
      setMessages((prev) => [...prev, userMessage, selectFileMessage]);
      return;
    }

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const response = await chatService.sendMessage({
        question: question.trim(),
        conversation_id: currentConversationId || undefined,
        document_ids: documentIds && documentIds.length > 0 ? documentIds : undefined,
      });

      const convId = response.conversation_id;

      if (!currentConversationId && convId) {
        setCurrentConversationId(convId);
        // Refresh conversations list to show new thread
        fetchConversations();
      }

      const assistantMessage: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        timestamp: nowStr,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err: any) {
      const errorMessageText =
        err.response?.data?.error?.message ||
        err.response?.data?.message ||
        err.response?.data?.detail ||
        err.message ||
        'Server connection failed while retrieving answer.';
      setError(errorMessageText);

      const errorMsg: ChatMessage = {
        id: `error-${Date.now()}`,
        role: 'system',
        content: `⚠️ Failed to get answer: ${errorMessageText}`,
        timestamp: nowStr,
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const retryLastQuestion = (documentIds?: string[], hasDocuments: boolean = true) => {
    if (lastQuestion) {
      sendMessage(lastQuestion, documentIds, hasDocuments);
    }
  };

  return {
    conversations,
    currentConversationId,
    messages,
    isLoading,
    error,
    sendMessage,
    startNewConversation,
    selectConversation,
    renameConversation,
    deleteConversation,
    retryLastQuestion,
    loadConversations: fetchConversations,
  };
}
