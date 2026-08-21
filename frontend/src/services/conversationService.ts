import { apiClient } from './api';
import type { ConversationThread } from '../types';

export interface BackendCitation {
  id: string;
  document_id?: string | null;
  chunk_id?: string | null;
  filename?: string | null;
  page?: number | null;
  sheet?: string | null;
  row?: number | null;
  slide?: number | null;
  similarity_score: number;
  cited_text_snippet: string;
}

export interface BackendMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  token_count?: number | null;
  created_at: string;
  sources: BackendCitation[];
}

export interface ConversationDetailResponse {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: BackendMessage[];
}

export const conversationService = {
  async listConversations(): Promise<ConversationThread[]> {
    const response = await apiClient.get<ConversationThread[]>('/conversations');
    return response.data;
  },

  async createConversation(title?: string): Promise<ConversationThread> {
    const response = await apiClient.post<ConversationThread>('/conversations', {
      title: title || 'New Conversation',
    });
    return response.data;
  },

  async getConversation(id: string): Promise<ConversationDetailResponse> {
    const response = await apiClient.get<ConversationDetailResponse>(`/conversations/${id}`);
    return response.data;
  },

  async renameConversation(id: string, title: string): Promise<ConversationThread> {
    const response = await apiClient.patch<ConversationThread>(`/conversations/${id}`, {
      title,
    });
    return response.data;
  },

  async deleteConversation(id: string): Promise<void> {
    await apiClient.delete(`/conversations/${id}`);
  },
};
