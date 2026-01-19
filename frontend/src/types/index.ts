export interface User {
  id: string;
  username: string;
  created_at: string;
}

export interface Memory {
  id: number;
  user_id: string;
  content: string;
  importance: number;
  memory_type: string;
  meta_data: Record<string, any>;
  created_at: string;
}

export interface MemoryListResponse {
  items: Memory[];
  total: number;
  limit: number;
  offset: number;
}

export interface Conversation {
  id: number;
  user_id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
}

export interface ConversationListResponse {
  items: Conversation[];
  total: number;
  limit: number;
  offset: number;
}

export interface ChatRequest {
  user_id: string;
  message: string;
  context_memories?: Array<Record<string, any>>;
}

export interface MemoryUpdateEvent {
  user_id: string;
  count: number;
}


