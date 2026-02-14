/**
 * API client for the FastAPI backend.
 *
 * All functions throw an object with `{ details: string }` on failure so
 * callers can show user-friendly error messages.
 */

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";
const API_ROOT =
  process.env.NEXT_PUBLIC_API_ROOT || "http://localhost:8000";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function jsonOrThrow(res: Response) {
  if (!res.ok) {
    let details = res.statusText;
    try {
      const body = await res.json();
      details = body.detail || body.message || JSON.stringify(body);
    } catch {
      // ignore parse errors
    }
    throw { details };
  }
  return res.json();
}

// ---------------------------------------------------------------------------
// Health
// ---------------------------------------------------------------------------

export async function healthCheck(): Promise<boolean> {
  try {
    const res = await fetch(`${API_ROOT}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

// ---------------------------------------------------------------------------
// Chat
// ---------------------------------------------------------------------------

export interface ChatSource {
  doc_id: string;
  title?: string;
  text?: string;
  score: number;
}

export interface ChatQueryParams {
  query: string;
  session_id?: string;
  k?: number;
  model?: string;
  provider_type?: string;
  api_key?: string | null;
  include_sources?: boolean;
}

export interface ChatResponse {
  answer: string;
  sources: ChatSource[];
  session_id: string;
}

export async function chatQuery(params: ChatQueryParams): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}

export async function clearChatHistory(sessionId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/chat/history/${sessionId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw { details: "Failed to clear chat history" };
}

// ---------------------------------------------------------------------------
// Documents
// ---------------------------------------------------------------------------

export interface DocumentInfo {
  doc_id: string;
  filename: string;
}

export interface DocumentListResponse {
  documents: DocumentInfo[];
  total: number;
}

export async function listDocuments(): Promise<DocumentListResponse> {
  const res = await fetch(`${API_BASE}/documents/`);
  return jsonOrThrow(res);
}

export async function uploadDocument(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/documents/upload`, {
    method: "POST",
    body: formData,
  });
  return jsonOrThrow(res);
}

export async function deleteDocument(docId: string) {
  const res = await fetch(`${API_BASE}/documents/${docId}`, {
    method: "DELETE",
  });
  return jsonOrThrow(res);
}

// ---------------------------------------------------------------------------
// Voice
// ---------------------------------------------------------------------------

export interface VoiceConverseParams {
  file: File;
  session_id: string;
  tts_provider?: string;
  voice_id?: string;
}

export interface VoiceConverseResponse {
  user_text?: string;
  assistant_text?: string;
  audio_base64?: string;
  metrics?: Record<string, number>;
  paralinguistics?: Record<string, any>;
  error?: string;
}

export async function voiceConverse(
  params: VoiceConverseParams
): Promise<VoiceConverseResponse> {
  const formData = new FormData();
  formData.append("file", params.file);
  formData.append("session_id", params.session_id);
  formData.append("tts_provider", params.tts_provider || "elevenlabs");
  formData.append("voice_id", params.voice_id || "Elli");

  try {
    const res = await fetch(`${API_BASE}/voice/converse`, {
      method: "POST",
      body: formData,
    });
    return jsonOrThrow(res);
  } catch (err: any) {
    return { error: err?.details || "Voice request failed." };
  }
}

/* ------------------------------------------------------------------ */
/*  Study Plan types                                                    */
/* ------------------------------------------------------------------ */

export type StudyPlanSession = {
  id: string;
  date: string;
  start_time: string;
  end_time: string;
  subject: string;
  topic: string;
  type: string;
  color: string;
  chapter_content?: string;
  objectives: string[];
  is_makeup_session?: boolean;
  status?: string;
  notes?: string;
};

export type DisciplineMetrics = {
  total_sessions: number;
  completed_sessions: number;
  missed_sessions: number;
  completion_rate: number;
  current_streak: number;
  longest_streak: number;
  discipline_score: number;
};

export type StudyPlanChatResponse = {
  response: string;
  session_id: string;
  info_complete: boolean;
  collected_info: Record<string, any>;
};

export type ExtractedChapter = {
  name: string;
  parent_chapter: string;
  subject: string;
  estimated_minutes: number;
  hours: number;
  difficulty: number;
  key_concepts: string[];
  summary: string;
};

export type ExtractedSchedule = {
  school_hours?: Record<string, string[]>;
  available_hours?: Record<string, string[]>;
  blocked_slots?: Record<string, string[]>;
  [key: string]: any;
};

/* ------------------------------------------------------------------ */
/*  Study Plan endpoints                                                */
/* ------------------------------------------------------------------ */

/** Chat with the study plan agent to gather preferences. */
export async function studyPlanChat(params: {
  message: string;
  session_id?: string;
  user_id?: string;
  model?: string;
  provider_type?: string;
  api_key?: string | null;
  uploaded_resources?: Record<string, any> | null;
}): Promise<StudyPlanChatResponse> {
  const res = await fetch(`${API_BASE}/study-plan/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: params.message,
      session_id: params.session_id || undefined,
      user_id: params.user_id || "default",
      model: params.model || "llama-3.1-8b-instant",
      provider_type: params.provider_type || "groq",
      api_key: params.api_key || undefined,
      uploaded_resources: params.uploaded_resources || undefined,
    }),
  });
  return jsonOrThrow(res);
}

/** Generate an optimized study plan via OR-Tools. */
export async function studyPlanGenerate(params: {
  user_id?: string;
  session_id?: string;
  topics: any[];
  availability: Record<string, string[]>;
  target_date?: string | null;
  session_duration?: number;
  include_breaks?: boolean;
  include_review_sessions?: boolean;
  exams?: any[];
  school_schedule?: Record<string, any> | null;
  doc_ids?: string[];
  model?: string;
  provider_type?: string;
  api_key?: string | null;
}): Promise<any> {
  const res = await fetch(`${API_BASE}/study-plan/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}

/** Extract chapters/topics from an uploaded document. */
export async function studyPlanExtractChapters(params: {
  doc_id?: string;
  text_content?: string;
  model?: string;
  provider_type?: string;
  api_key?: string | null;
}): Promise<{ success: boolean; chapters?: ExtractedChapter[]; message?: string }> {
  const res = await fetch(`${API_BASE}/study-plan/extract-chapters`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}

/** Extract school schedule from an uploaded document. */
export async function studyPlanExtractSchedule(params: {
  doc_id?: string;
  text_content?: string;
  model?: string;
  provider_type?: string;
  api_key?: string | null;
}): Promise<{
  success: boolean;
  schedule?: ExtractedSchedule;
  message?: string;
  is_default_fallback?: boolean;
}> {
  const res = await fetch(`${API_BASE}/study-plan/extract-schedule`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}

/** Mark a study session as completed or missed. */
export async function studyPlanMarkSession(params: {
  plan_id: string;
  session_id: string;
  status: "completed" | "missed";
}): Promise<any> {
  const res = await fetch(`${API_BASE}/study-plan/mark-session`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}

/** Get a specific study plan. */
export async function studyPlanGet(
  planId: string
): Promise<{ success: boolean; plan: any }> {
  const res = await fetch(`${API_BASE}/study-plan/plan/${planId}`);
  return jsonOrThrow(res);
}

/* ───────── Translation / Multilingual Chat ───────── */

/** Send a multilingual chat query (auto-detects language, translates, RAG, translates back). */
export async function multilingualChat(params: {
  query: string;
  session_id?: string;
  user_lang?: string;
  k?: number;
  model?: string;
  provider_type?: string;
  api_key?: string;
}): Promise<{
  response: string;
  sources?: any[];
  needs_translation?: boolean;
  original_query?: string;
  translated_query?: string;
  user_lang?: string;
}> {
  const res = await fetch(`${API_BASE}/translation/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}

/** Get the map of supported languages { code: name }. */
export async function getSupportedLanguages(): Promise<{
  languages: Record<string, string>;
}> {
  const res = await fetch(`${API_BASE}/translation/languages`);
  return jsonOrThrow(res);
}
