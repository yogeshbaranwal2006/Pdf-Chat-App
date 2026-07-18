export type UserRole = "admin" | "user";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export type PDFStatus = "processing" | "ready" | "failed";

export interface PDFDocument {
  id: string;
  display_name: string;
  page_count: number;
  status: PDFStatus;
  created_at: string;
}

export interface SourceCitation {
  pdf_id: string;
  pdf_name: string;
  page: number;
  snippet: string;
}

export type MessageRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  sources?: SourceCitation[] | null;
  created_at: string;
}

export interface Chat {
  id: string;
  title: string;
  pdf_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface ChatDetail extends Chat {
  messages: ChatMessage[];
}
