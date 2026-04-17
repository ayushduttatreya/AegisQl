import type { RoutedQueryResponse, SchemaResponse, HealthResponse } from "./types";

const API_BASE = "http://localhost:8000/api";

export async function submitQuery(query: string, sessionId?: string | null): Promise<RoutedQueryResponse> {
  const body: { query: string; session_id?: string | null } = { query };
  if (sessionId) {
    body.session_id = sessionId;
  }

  const res = await fetch(`${API_BASE}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    let errMessage = "Server error";
    try {
      const errBody = await res.json();
      errMessage = errBody.detail || errBody.message || "Unknown error";
    } catch (e) {
      // Ignored
    }
    throw new Error(errMessage);
  }

  return res.json();
}

export async function createSession(): Promise<string> {
  const res = await fetch(`${API_BASE}/session/new`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to create session");
  const data = await res.json();
  return data.session_id || "";
}

export async function fetchSchema(): Promise<SchemaResponse> {
  const res = await fetch(`${API_BASE}/schema`);
  if (!res.ok) throw new Error("Failed to fetch schema");
  return res.json();
}

export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error("Health check failed");
  return res.json();
}
