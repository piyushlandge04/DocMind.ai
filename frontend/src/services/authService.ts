import { apiClient } from './api';
import type { AuthTokenResponse, AuthUser, LoginPayload, RegisterPayload } from '../types';

export const authService = {
  async register(payload: RegisterPayload): Promise<AuthTokenResponse> {
    const res = await apiClient.post<AuthTokenResponse>('/auth/register', payload);
    if (res.data.access_token) {
      localStorage.setItem('auth_token', res.data.access_token);
      localStorage.setItem('auth_user', JSON.stringify(res.data.user));
    }
    return res.data;
  },

  async login(payload: LoginPayload): Promise<AuthTokenResponse> {
    const res = await apiClient.post<AuthTokenResponse>('/auth/login', payload);
    if (res.data.access_token) {
      localStorage.setItem('auth_token', res.data.access_token);
      localStorage.setItem('auth_user', JSON.stringify(res.data.user));
    }
    return res.data;
  },

  async getMe(): Promise<AuthUser> {
    const res = await apiClient.get<AuthUser>('/auth/me');
    localStorage.setItem('auth_user', JSON.stringify(res.data));
    return res.data;
  },

  logout(): void {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('auth_user');
  },

  getStoredToken(): string | null {
    return localStorage.getItem('auth_token');
  },

  getStoredUser(): AuthUser | null {
    const data = localStorage.getItem('auth_user');
    if (!data) return null;
    try {
      return JSON.parse(data);
    } catch {
      return null;
    }
  },
};
