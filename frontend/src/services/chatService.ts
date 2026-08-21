import type { ChatSource } from '../types';
import { apiClient } from './api';

export interface SendMessagePayload {
  question: string;
  conversation_id?: string;
  document_ids?: string[];
  top_k?: number;
}

export interface ChatResponsePayload {
  conversation_id: string;
  answer: string;
  sources: ChatSource[];
}

export const chatService = {
  async sendMessage(payload: SendMessagePayload): Promise<ChatResponsePayload> {
    const response = await apiClient.post<ChatResponsePayload>('/chat', payload);
    return response.data;
  },
};
