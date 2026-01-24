/**
 * API client for Journalizer backend
 */

// Default to localhost, can be overridden for production
const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface JournalEntry {
  text: string;
  date: string | null;
  date_detected: boolean;
  tags: string[];
}

export interface TranscriptionResult {
  entries: JournalEntry[];
  // Backwards compat - first entry's fields
  text: string;
  date: string | null;
  date_detected: boolean;
  tags: string[];
}

export interface TranscribeResponse {
  success: boolean;
  transcription: TranscriptionResult;
  file_path: string;
  needs_date: boolean;
}

export interface SaveResponse {
  success: boolean;
  file_path: string;
  message: string;
}

export interface HealthResponse {
  status: string;
  vault_path: string;
  vault_exists: boolean;
  ocr_provider: string;
}

/**
 * Check if the server is healthy
 */
export async function checkHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/health`, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    throw new Error(`Server error: ${response.status}`);
  }

  return response.json();
}

/**
 * Send images for transcription
 */
export async function transcribeImages(
  images: string[],
  date?: string
): Promise<TranscribeResponse> {
  const response = await fetch(`${API_BASE}/api/transcribe`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ images, date }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }

  return response.json();
}

/**
 * Save a transcribed entry to Obsidian
 */
export async function saveEntry(
  images: string[],
  transcription: TranscriptionResult,
  date: string
): Promise<SaveResponse> {
  const response = await fetch(`${API_BASE}/api/save`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ images, transcription, date }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }

  return response.json();
}

export interface QuickSaveResponse {
  success: boolean;
  message: string;
}

/**
 * One-shot: capture, transcribe, and save to Obsidian
 */
export async function quickSave(images: string[]): Promise<QuickSaveResponse> {
  const response = await fetch(`${API_BASE}/api/quick-save`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ images }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }

  return response.json();
}
