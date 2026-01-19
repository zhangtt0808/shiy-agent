import axios, { AxiosInstance } from 'axios';
import type {
  User,
  MemoryListResponse,
  Conversation,
  ConversationListResponse,
  ChatRequest,
} from '../types';

// In production/Docker, use relative path (nginx will proxy to backend)
// In development, use explicit URL or environment variable
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 
  (import.meta.env.MODE === 'production' ? '' : 'http://localhost:8000');

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  // Chat API
  async streamChat(
    request: ChatRequest,
    onChunk: (chunk: string) => void,
    onError?: (error: Error) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('Response body is not readable');
      }

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        onChunk(chunk);
      }
    } catch (error) {
      if (onError) {
        onError(error instanceof Error ? error : new Error(String(error)));
      } else {
        throw error;
      }
    }
  }

  // User API
  async createUser(userId: string | null, username: string): Promise<User> {
    const payload: { username: string; user_id?: string } = { username };
    // Only include user_id if provided (not null)
    if (userId) {
      payload.user_id = userId;
    }
    const response = await this.client.post<User>('/api/users', payload);
    return response.data;
  }

  async getUser(userId: string): Promise<User> {
    const response = await this.client.get<User>(`/api/users/${userId}`);
    return response.data;
  }

  // Memory API
  async getMemories(
    userId: string,
    options?: {
      limit?: number;
      offset?: number;
      memory_type?: string;
      min_importance?: number;
    }
  ): Promise<MemoryListResponse> {
    const params = new URLSearchParams();
    if (options?.limit) params.append('limit', String(options.limit));
    if (options?.offset) params.append('offset', String(options.offset));
    if (options?.memory_type) params.append('memory_type', options.memory_type);
    if (options?.min_importance) params.append('min_importance', String(options.min_importance));

    const queryString = params.toString();
    const url = `/api/memories/${userId}${queryString ? `?${queryString}` : ''}`;
    const response = await this.client.get<MemoryListResponse>(url);
    return response.data;
  }

  async deleteMemory(memoryId: number, userId: string): Promise<void> {
    await this.client.delete(`/api/memories/${memoryId}?user_id=${userId}`);
  }

  // Conversation API
  async getConversations(
    userId: string,
    options?: {
      limit?: number;
      offset?: number;
      before?: string;
    }
  ): Promise<ConversationListResponse> {
    const params = new URLSearchParams();
    if (options?.limit) params.append('limit', String(options.limit));
    if (options?.offset) params.append('offset', String(options.offset));
    if (options?.before) params.append('before', options.before);

    const queryString = params.toString();
    const url = `/api/conversations/${userId}${queryString ? `?${queryString}` : ''}`;
    const response = await this.client.get<ConversationListResponse>(url);
    return response.data;
  }

  async getConversationDetail(userId: string, conversationId: number): Promise<Conversation> {
    const response = await this.client.get<Conversation>(`/api/conversations/${userId}/${conversationId}`);
    return response.data;
  }

  // SSE for memory updates
  createMemoryEventSource(userId: string): EventSource {
    const url = API_BASE_URL 
      ? `${API_BASE_URL}/api/memories/${userId}/events`
      : `/api/memories/${userId}/events`;
    return new EventSource(url);
  }
}

export const apiClient = new ApiClient();


