export interface ChatMessage {
  role: 'user' | 'bot';
  text: string;
  timestamp: Date;
  error?: boolean;
}

export interface ChatSession {
  session_id: string;
  name: string;
  created: string;
  updated: string;
  message_count: number;
}

export interface QueryResponse {
  result: { type: string; content: string };
}

export interface UploadResponse {
  status: boolean;
}