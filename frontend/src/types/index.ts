export type FileType =
  | 'pdf'
  | 'docx'
  | 'xlsx'
  | 'xls'
  | 'csv'
  | 'txt'
  | 'json'
  | 'md'
  | 'pptx';

export type DocumentStatus = 'uploaded' | 'processing' | 'completed' | 'failed';

export interface DocumentItem {
  id: string;
  filename: string;
  original_filename: string;
  file_type: FileType;
  file_size: number;
  status: DocumentStatus;
  page_count?: number | null;
  file_metadata?: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface ChatSource {
  document_id: string;
  filename: string;
  page?: number | null;
  sheet?: string | null;
  row?: number | null;
  slide?: number | null;
  score: number;
  cited_text_snippet?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: ChatSource[];
  timestamp: string;
}

export interface ConversationThread {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name?: string;
}
