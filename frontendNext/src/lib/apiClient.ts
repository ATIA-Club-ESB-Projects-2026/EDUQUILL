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
    const err = new Error(details);
    (err as any).details = details;
    throw err;
  }
  return res.json();
}

/** Read the auth token from localStorage (if present). */
function authToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    const saved = localStorage.getItem("eduquill_auth");
    if (saved) {
      const parsed = JSON.parse(saved);
      return parsed.token || null;
    }
  } catch { /* noop */ }
  return null;
}

/** Build headers with optional Authorization bearer. */
function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const headers: Record<string, string> = { ...extra };
  const tk = authToken();
  if (tk) headers["Authorization"] = `Bearer ${tk}`;
  return headers;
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
    headers: authHeaders({ "Content-Type": "application/json" }),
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
      headers: authHeaders(),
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
  blocked_slots?: any[];
  available_times?: string[];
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
    headers: authHeaders({ "Content-Type": "application/json" }),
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
    headers: authHeaders({ "Content-Type": "application/json" }),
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

/* ------------------------------------------------------------------ */
/*  Study Plan – list plans                                            */
/* ------------------------------------------------------------------ */

/** List all active study plans. */
export async function studyPlanList(): Promise<{
  plans: Record<string, unknown>[];
  total: number;
}> {
  const res = await fetch(`${API_BASE}/study-plan/plans`);
  return jsonOrThrow(res);
}

/* ------------------------------------------------------------------ */
/*  Teacher Dashboard                                                   */
/* ------------------------------------------------------------------ */

export interface TeacherStudentCard {
  id: string;
  name: string;
  username: string;
  email: string;
  total_interactions: number;
  features_used: Record<string, number>;
  top_topics: { topic: string; count: number }[];
  recent_queries: { query: string; topic: string | null; date: string }[];
  study_plan_adherence: number | null;
  study_plan_completed: number;
  study_plan_missed: number;
  study_plans_generated: number;
  languages_used: string[];
  days_active: number;
  doc_uploads: number;
  translations: number;
  engagement_score: number;
  risk_level: "high" | "medium" | "low";
  study_subjects: string[];
  exams: string[];
  last_active: string;
  last_active_date: string | null;
}

export interface TeacherDashboardData {
  period_days: number;
  generated_at: string;
  total_students: number;
  active_students: number;
  inactive_students_count: number;
  total_interactions: number;
  engagement: {
    avg_interactions_per_student: number;
    avg_engagement_score: number;
    avg_days_active: number;
    engagement_rate: number;
    risk_breakdown: { high: number; medium: number; low: number };
  };
  feature_breakdown: Record<string, number>;
  top_topics: { topic: string; count: number }[];
  difficulty_insights: {
    topic: string;
    question_count: number;
    student_count: number;
    sample_questions: string[];
  }[];
  study_plan_stats: {
    total_plans_generated: number;
    students_with_plans: number;
    avg_adherence: number | null;
    class_subjects: { subject: string; student_count: number }[];
    upcoming_exams: string[];
  };
  daily_trend: { date: string; count: number }[];
  weekly_trend: { week: string; label: string; count: number }[];
  peak_hours: { hour: number; count: number }[];
  class_languages: { language: string; count: number }[];
  recent_activity: {
    student_name: string;
    feature: string;
    action: string;
    description: string;
    topic: string | null;
    time_ago: string;
    created_at: string;
  }[];
  inactive_students: {
    id: string;
    name: string;
    email: string;
    joined: string | null;
  }[];
  students: TeacherStudentCard[];
}

export interface TeacherInsight {
  title: string;
  description: string;
  category: string;
  priority: "high" | "medium" | "low";
  emoji: string;
}

export interface TeacherRecommendationsData {
  insights: TeacherInsight[];
  generated_at: string;
  based_on: {
    period_days: number;
    total_students: number;
    active_students: number;
    total_interactions: number;
  };
}

export async function fetchTeacherDashboard(
  token: string,
  days = 30
): Promise<TeacherDashboardData> {
  const res = await fetch(`${API_BASE}/teacher/dashboard?days=${days}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return jsonOrThrow(res);
}

export async function fetchTeacherRecommendations(
  token: string,
  days = 30
): Promise<TeacherRecommendationsData> {
  const res = await fetch(`${API_BASE}/teacher/recommendations?days=${days}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return jsonOrThrow(res);
}

/* ------------------------------------------------------------------ */
/*  Recommendations                                                     */
/* ------------------------------------------------------------------ */

export interface RecommendationItem {
  title: string;
  description: string;
  source: string;
  url?: string | null;
  type: string;
  relevance: number;
  reason: string;
  difficulty: string;
  estimated_time?: string | null;
}

export interface RecommendationCategory {
  category: string;
  emoji: string;
  items: RecommendationItem[];
}

export interface LearningProfile {
  top_topics: string[];
  total_interactions: number;
  features_used: string[];
  weak_areas: string[];
  strong_areas: string[];
  study_plan_subjects: string[];
  languages_used: string[];
  documents_uploaded: string[];
  activity_days: number;
  recent_queries: string[];
  upcoming_exams: string[];
  document_subjects: string[];
}

export interface RecommendationResponse {
  categories: RecommendationCategory[];
  learning_profile: LearningProfile;
  generated_at: string;
}

export async function fetchRecommendations(
  days = 90
): Promise<RecommendationResponse> {
  const res = await fetch(`${API_BASE}/recommendations/?days=${days}`, {
    headers: authHeaders(),
  });
  return jsonOrThrow(res);
}

/* ------------------------------------------------------------------ */
/*  Student Dashboard Analytics                                        */
/* ------------------------------------------------------------------ */

export interface StudentDashboardMetrics {
  documents_indexed: number;
  chat_sessions: number;
  voice_sessions: number;
  total_questions: number;
  translations: number;
  study_plans_generated: number;
  study_sessions_completed: number;
  study_sessions_missed: number;
  plan_adherence: number | null;
  days_active: number;
  streak: number;
}

export interface FeatureBreakdownItem {
  count: number;
  label: string;
  emoji: string;
}

export interface ActivityFeedItem {
  id: string;
  feature: string;
  action: string;
  emoji: string;
  description: string;
  topic: string | null;
  time_ago: string;
  created_at: string;
}

export interface WeeklyTrendItem {
  week: string;
  label: string;
  count: number;
}

export interface DailyTrendItem {
  date: string;
  count: number;
}

export interface StudentDashboardData {
  period_days: number;
  total_interactions: number;
  metrics: StudentDashboardMetrics;
  feature_breakdown: Record<string, FeatureBreakdownItem>;
  top_topics: { topic: string; count: number }[];
  weak_areas: string[];
  study_subjects: string[];
  upcoming_exams: string[];
  document_topics: string[];
  languages_used: string[];
  weekly_trend: WeeklyTrendItem[];
  daily_trend: DailyTrendItem[];
  recent_activity: ActivityFeedItem[];
}

export async function fetchStudentDashboard(
  days = 90
): Promise<StudentDashboardData> {
  const res = await fetch(`${API_BASE}/student/dashboard?days=${days}`, {
    headers: authHeaders(),
  });
  return jsonOrThrow(res);
}


// ── Quiz Generation ────────────────────────────────────────────────

export interface QuizQuestion {
  id: number;
  type: "mcq" | "true_false" | "short_answer";
  question: string;
  options: string[] | null;
  correct_answer: string;
  explanation: string;
  difficulty: string;
}

export interface QuizGenerateParams {
  topic: string;
  num_questions?: number;
  question_type?: "mcq" | "true_false" | "short_answer" | "mixed";
  difficulty?: "easy" | "medium" | "hard";
  use_documents?: boolean;
  doc_type?: string | null;
  model?: string | null;
  provider_type?: string | null;
  api_key?: string | null;
}

export interface QuizGenerateResponse {
  questions: QuizQuestion[];
  topic: string;
  difficulty: string;
  question_type: string;
  context_used: boolean;
  source_count: number;
}

export async function generateQuiz(
  params: QuizGenerateParams
): Promise<QuizGenerateResponse> {
  const res = await fetch(`${API_BASE}/quiz/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}


// ── Quiz Grading (full quiz) ───────────────────────────────────────

export interface QuizGradeAnswer {
  question_id: number;
  answer: string;
}

export interface QuizGradeQuestion {
  id: number;
  type: string;
  question: string;
  options?: string[] | null;
  correct_answer: string;
}

export interface QuizGradeResultItem {
  question_id: number;
  score: number;
  max_score: number;
  feedback: string;
  grade_letter: string;
  strengths?: string[];
  improvements?: string[];
  is_correct?: boolean | null;
}

export interface QuizGradeResponse {
  results: QuizGradeResultItem[];
  total_score: number;
  total_possible: number;
  percentage: number;
  grade_letter: string;
  questions_graded: number;
}

export async function gradeQuiz(
  questions: QuizGradeQuestion[],
  answers: QuizGradeAnswer[],
  rubric: string = "comprehensive"
): Promise<QuizGradeResponse> {
  const res = await fetch(`${API_BASE}/quiz/grade`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ questions, answers, rubric }),
  });
  return jsonOrThrow(res);
}


// ── Assessment / Single Answer Grading ─────────────────────────────

export interface GradeAnswerParams {
  question: string;
  student_answer: string;
  correct_answer?: string | null;
  question_type?: "mcq" | "true_false" | "short_answer";
  rubric?: "accuracy" | "critical_thinking" | "technical" | "conciseness" | "comprehensive";
  model?: string | null;
  provider_type?: string | null;
  api_key?: string | null;
}

export interface GradeResult {
  score: number;
  max_score: number;
  percentage: number;
  grade_letter: string;
  feedback: string;
  strengths: string[];
  improvements: string[];
  key_concepts_covered: string[];
  key_concepts_missing: string[];
  is_correct?: boolean | null;
}

export async function gradeAnswer(
  params: GradeAnswerParams
): Promise<GradeResult> {
  const res = await fetch(`${API_BASE}/assessment/grade`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(params),
  });
  return jsonOrThrow(res);
}
