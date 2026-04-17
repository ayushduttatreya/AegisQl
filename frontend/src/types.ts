// types.ts: Shared TypeScript types between frontend and backend

export interface QueryRequest {
  query: string;
  session_id?: string | null;
}

export interface ResultData {
  columns: string[];
  rows: any[][];
  row_count: number;
}

export interface LogEntry {
  state: string;
  message: string;
  timestamp: string;
}

export interface SessionHistoryEntry {
  user_query: string;
  validated_sql: string;
  tables_used: string[];
  timestamp: string;
}

export interface QueryResponse {
  query: string;
  generated_sql: string;
  validated_sql: string;
  result: ResultData;
  insight: string;
  analysis?: Record<string, any>;
  confidence_score: number;
  confidence_reason: string;
  warnings: string[];
  logs: LogEntry[];
  is_error: boolean;
  error_message: string;
  session_id: string;
  session_history: SessionHistoryEntry[];
}

export interface RoutedQueryResponse {
  type: "casual" | "meta" | "data";
  message: string;
  data?: any; // QueryResponse if type==="data", { tables: string[] } if type==="meta", empty if "casual"
  trace?: { step: string; status: string; message?: string }[];
  warnings?: string[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "ai";
  text: string;
  status: "loading" | "done" | "error";
  responsePayload?: RoutedQueryResponse;
}

export interface SchemaColumn {
  name: string;
  dtype: string;
  notnull: boolean;
  primary_key: boolean;
}

export interface SchemaForeignKey {
  from_column: string;
  to_table: string;
  to_column: string;
}

export interface SchemaTable {
  name: string;
  columns: SchemaColumn[];
  foreign_keys: SchemaForeignKey[];
}

export interface SchemaResponse {
  tables: SchemaTable[];
  prompt_text: string;
}

export interface HealthResponse {
  status: string;
  database: string;
  tables: number;
  redis_connected: boolean;
}
