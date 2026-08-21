import type { DocumentItem } from '../types';
import { apiClient } from './api';

export interface ProcessDocumentResponse {
  document_id: string;
  filename: string;
  file_type: string;
  status: string;
  total_chunks: number;
  page_count?: number | null;
  error?: string | null;
}

export interface ListDocumentsParams {
  status?: string;
  file_type?: string;
  skip?: number;
  limit?: number;
}

export const documentService = {
  async listDocuments(params?: ListDocumentsParams): Promise<DocumentItem[]> {
    const response = await apiClient.get<DocumentItem[]>('/documents', {
      params: params || {},
    });
    return response.data;
  },

  async uploadFiles(files: File[]): Promise<any> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });

    const response = await apiClient.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  async processDocument(documentId: string): Promise<ProcessDocumentResponse> {
    const response = await apiClient.post<ProcessDocumentResponse>(`/documents/${documentId}/process`);
    return response.data;
  },

  async deleteDocument(documentId: string): Promise<void> {
    await apiClient.delete(`/documents/${documentId}`);
  },
};
