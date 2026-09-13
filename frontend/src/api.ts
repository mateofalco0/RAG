// All communication with the FastAPI backend goes through this file.
// Every other component calls these functions instead of using fetch()
// directly, so the request/response shape only needs to be defined once.

const API_URL = import.meta.env.VITE_API_URL as string;

export interface Source {
  source: string;
  chunk_index: number;
  page: number | null;
  similarity: number;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
}

export interface DocumentInfo {
  source: string;
  chunk_count: number;
  ingested_at: string;
}

export interface UploadResult {
  status: "inserted" | "updated" | "skipped" | "empty";
  source: string;
  chunk_count: number;
}

async function parseJsonOrThrow(response: Response) {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed with status ${response.status}`);
  }
  return response.json();
}

export async function sendChatMessage(question: string): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  return parseJsonOrThrow(response);
}

export async function listDocuments(): Promise<DocumentInfo[]> {
  const response = await fetch(`${API_URL}/api/documents`);
  return parseJsonOrThrow(response);
}

export async function uploadDocument(file: File): Promise<UploadResult> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_URL}/api/documents`, {
    method: "POST",
    body: formData,
  });
  return parseJsonOrThrow(response);
}

export async function deleteDocument(source: string): Promise<void> {
  const response = await fetch(`${API_URL}/api/documents/${encodeURIComponent(source)}`, {
    method: "DELETE",
  });
  await parseJsonOrThrow(response);
}
