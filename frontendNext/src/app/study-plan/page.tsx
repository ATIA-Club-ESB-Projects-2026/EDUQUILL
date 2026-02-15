"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { useSettings } from "@/lib/settings";
import { getModelOptions } from "@/lib/utils";
import {
  studyPlanChat,
  studyPlanGenerate,
  studyPlanExtractChapters,
  studyPlanExtractSchedule,
  studyPlanMarkSession,
  studyPlanGet,
  uploadDocument,
  type StudyPlanSession,
  type StudyPlanChatResponse,
  type ExtractedChapter,
  type ExtractedSchedule,
} from "@/lib/apiClient";

/* ──────────────────────────────────────────────
   Types
   ────────────────────────────────────────────── */

type ChatMsg = { role: "user" | "assistant"; content: string };

type Exam = {
  subject: string;
  date: string;
  chapters: string[];
};

type ChapterItem = ExtractedChapter & {
  doc_id?: string;
  doc_name?: string;
};

type ExtractionSummary = {
  docName: string;
  parentChapter: string;
  count: number;
  totalMin: number;
  chapters: { name: string; minutes: number; difficulty: number; summary?: string }[];
  ocrUsed?: boolean;
  extractedText?: string;
};

/* ──────────────────────────────────────────────
   Helpers
   ────────────────────────────────────────────── */

/** Map a raw backend session object to the frontend StudyPlanSession shape */
function mapRawSession(s: Record<string, unknown>): StudyPlanSession & { is_makeup_session?: boolean; status?: string; notes?: string } {
  return {
    id: (s.session_id ?? s.id ?? "") as string,
    date: (s.scheduled_date ?? s.date ?? "") as string,
    start_time: (s.start_time ?? "") as string,
    end_time: (s.end_time ?? "") as string,
    subject: (s.title ?? s.subject ?? "") as string,
    topic: (s.topic_name ?? s.topic ?? "") as string,
    type: (s.session_type ?? s.type ?? "study") as string,
    color: (s.color ?? "#667eea") as string,
    chapter_content: (s.chapter_content ?? undefined) as string | undefined,
    objectives: (s.objectives ?? []) as string[],
    is_makeup_session: (s.is_makeup_session ?? false) as boolean,
    status: (s.status ?? "scheduled") as string,
    notes: (s.notes ?? undefined) as string | undefined,
  };
}

function groupSessionsByDate(sessions: StudyPlanSession[]) {
  const map = new Map<string, StudyPlanSession[]>();
  for (const s of sessions) {
    const key = s.date;
    if (!map.has(key)) map.set(key, []);
    map.get(key)!.push(s);
  }
  return [...map.entries()].sort(([a], [b]) => a.localeCompare(b));
}

function formatDateLabel(iso: string) {
  try {
    const d = new Date(iso + "T00:00:00");
    return d.toLocaleDateString("en-US", {
      weekday: "long",
      day: "numeric",
      month: "long",
    });
  } catch {
    return iso;
  }
}

function formatDateShort(iso: string) {
  try {
    const d = new Date(iso + "T00:00:00");
    return {
      day: d.toLocaleDateString("en-US", { weekday: "short" }),
      num: d.toLocaleDateString("en-US", { day: "numeric" }),
    };
  } catch {
    return { day: "?", num: iso };
  }
}

function timeDisplay(mins: number) {
  return mins < 60
    ? `${mins} min`
    : `${Math.floor(mins / 60)}h${String(mins % 60).padStart(2, "0")}`;
}

function computeSessionHours(sessions: StudyPlanSession[]): number {
  let total = 0;
  for (const s of sessions) {
    try {
      const sp = (s.start_time || "0:0").split(":");
      const ep = (s.end_time || "0:0").split(":");
      const mins =
        parseInt(ep[0]) * 60 +
        parseInt(ep[1]) -
        (parseInt(sp[0]) * 60 + parseInt(sp[1]));
      total += mins / 60;
    } catch {
      /* skip */
    }
  }
  return total;
}

/* ──────────────────────────────────────────────
   Component
   ────────────────────────────────────────────── */

export default function StudyPlanPage() {
  const { settings } = useSettings();

  // ── AI config ──
  const [provider, setProvider] = useState<"ollama" | "groq">(settings.chatProvider);
  const [model, setModel] = useState(settings.chatModel);
  const [apiKey, setApiKey] = useState("");
  const modelOptions = useMemo(() => getModelOptions(provider), [provider]);
  useEffect(() => {
    if (!modelOptions.some((m) => m.value === model)) setModel(modelOptions[0]?.value);
  }, [modelOptions, model]);

  // ── Chat state ──
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [infoComplete, setInfoComplete] = useState(false);
  const [collectedInfo, setCollectedInfo] = useState<Record<string, unknown>>({});
  const chatEndRef = useRef<HTMLDivElement>(null);

  // ── Resources ──
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [exams, setExams] = useState<Exam[]>([]);
  const [docIds, setDocIds] = useState<string[]>([]);
  const [schoolSchedule, setSchoolSchedule] = useState<Record<string, unknown> | null>(null);

  // ── Extraction summaries ──
  const [extractionSummaries, setExtractionSummaries] = useState<ExtractionSummary[]>([]);

  // ── Exam form ──
  const [examSubject, setExamSubject] = useState("");
  const [examDate, setExamDate] = useState("");
  const [examChapters, setExamChapters] = useState<string[]>([]);
  const [examSelectMode, setExamSelectMode] = useState<"chapters" | "sections">("chapters");
  const [examManualChapters, setExamManualChapters] = useState("");

  // ── Schedule form ──
  const [schoolStart, setSchoolStart] = useState("08:00");
  const [schoolEnd, setSchoolEnd] = useState("16:00");
  const [availMorning, setAvailMorning] = useState(true);
  const [availEvening, setAvailEvening] = useState(true);
  const [availWeekend, setAvailWeekend] = useState(true);

  // ── Upload ──
  const [uploading, setUploading] = useState(false);
  const [extracting, setExtracting] = useState(false);

  // ── Schedule upload (OCR) ──
  const [scheduleMode, setScheduleMode] = useState<"manual" | "upload">("manual");
  const [scheduleUploading, setScheduleUploading] = useState(false);
  const [extractedScheduleText, setExtractedScheduleText] = useState<string | null>(null);
  const [extractedScheduleDetails, setExtractedScheduleDetails] = useState<ExtractedSchedule | null>(null);
  const [scheduleUsedFallback, setScheduleUsedFallback] = useState(false);
  const [scheduleExtractionMessage, setScheduleExtractionMessage] = useState<string | null>(null);

  // ── Plan ──
  const [generating, setGenerating] = useState(false);
  const [planSessions, setPlanSessions] = useState<StudyPlanSession[]>([]);
  const [planId, setPlanId] = useState<string | null>(null);
  const [planTitle, setPlanTitle] = useState("");
  const [sessionStatuses, setSessionStatuses] = useState<Record<string, string>>({});

  // ── View mode ──
  const [activeTab, setActiveTab] = useState<"chat" | "plan">("chat");

  // ── Day selector for plan view ──
  const [selectedDate, setSelectedDate] = useState<string | null>(null);

  /* ─── Persistence: save plan state to localStorage ── */
  const STORAGE_KEY = "eduquill_plan";

  // Save whenever plan state changes
  useEffect(() => {
    if (planId && planSessions.length > 0) {
      try {
        localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({ planId, planTitle, planSessions, sessionStatuses })
        );
      } catch { /* quota exceeded — ignore */ }
    }
  }, [planId, planTitle, planSessions, sessionStatuses]);

  // Restore plan only after action utilisateur : suppression de la restauration automatique
  // Le plan sera chargé et affiché uniquement après extraction/génération explicite

  // Auto-scroll chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  /* ─── Chat handler ──────────────────────────── */
  const handleChat = useCallback(async () => {
    const trimmed = chatInput.trim();
    if (!trimmed || chatLoading) return;

    setMessages((p) => [...p, { role: "user", content: trimmed }]);
    setChatInput("");
    setChatLoading(true);

    try {
      const uploadedResources: Record<string, unknown> = {
        chapters: chapters.map((c) => ({
          name: c.name,
          parent_chapter: c.parent_chapter,
          subject: c.subject,
          estimated_minutes: c.estimated_minutes,
          hours: c.hours,
          difficulty: c.difficulty,
        })),
        exams,
        doc_ids: docIds,
        school_schedule: schoolSchedule,
      };

      const resp: StudyPlanChatResponse = await studyPlanChat({
        message: trimmed,
        session_id: sessionId,
        user_id: "default",
        model,
        provider_type: provider,
        api_key: apiKey || null,
        uploaded_resources: uploadedResources,
      });

      setMessages((p) => [...p, { role: "assistant", content: resp.response }]);
      setSessionId(resp.session_id);
      setInfoComplete(resp.info_complete);
      setCollectedInfo(resp.collected_info ?? {});
    } catch {
      setMessages((p) => [
        ...p,
        { role: "assistant", content: "\u274c Backend communication error." },
      ]);
    } finally {
      setChatLoading(false);
    }
  }, [chatInput, chatLoading, sessionId, model, provider, apiKey, chapters, exams, docIds, schoolSchedule]);

  /* ─── Upload & extract chapters ────────────── */
  const handleUploadAndExtract = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      setUploading(true);
      setExtracting(true);

      try {
        for (const file of Array.from(files)) {
          /* Step 1: Upload document */
          let uploadResult: Record<string, unknown>;
          try {
            uploadResult = (await uploadDocument(file)) as Record<string, unknown>;
          } catch (uploadErr) {
            console.error("Upload failed:", uploadErr);
            setMessages((p) => [
              ...p,
              {
                role: "assistant",
                content: `\u274c Upload failed for "${file.name}": ${uploadErr instanceof Error ? uploadErr.message : "unknown error"}. Check that the backend is running on port 8010.`,
              },
            ]);
            continue;
          }

          const docId = uploadResult.doc_id as string | undefined;
          const extractedText = (uploadResult.extracted_text as string) ?? "";
          const ocrUsed = (uploadResult.ocr_used as boolean) ?? false;
          const uploadTopics = uploadResult.topics as
            | { name: string; subject?: string; hours?: number; difficulty?: number }[]
            | undefined;

          if (!docId) {
            console.error("Upload returned no doc_id for", file.name);
            continue;
          }

          setDocIds((prev) => (prev.includes(docId) ? prev : [...prev, docId]));

          /* Step 2: Extract chapters via AI */
          let extractedChapters: ExtractedChapter[] | null = null;
          try {
            const extractResult = await studyPlanExtractChapters({
              doc_id: docId,
              model,
              provider_type: provider,
              api_key: apiKey || null,
            });
            if (extractResult.success && extractResult.chapters) {
              extractedChapters = extractResult.chapters;
            }
          } catch (extractErr) {
            console.warn("AI extraction failed, using upload topics as fallback:", extractErr);
          }

          /* Fallback: use topics returned by upload endpoint */
          if (!extractedChapters && uploadTopics && uploadTopics.length > 0) {
            extractedChapters = uploadTopics.map((t) => ({
              name: t.name,
              parent_chapter: t.name,
              subject: t.subject ?? "General",
              estimated_minutes: (t.hours ?? 1) * 60,
              hours: t.hours ?? 1,
              difficulty: t.difficulty ?? 3,
              key_concepts: [],
              summary: "",
            }));
          }

          if (extractedChapters && extractedChapters.length > 0) {
            const newChapters: ChapterItem[] = extractedChapters.map((ch) => ({
              ...ch,
              doc_id: docId,
              doc_name: file.name,
            }));
            setChapters((prev) => [...prev, ...newChapters]);

            const parentChapter = extractedChapters[0]?.parent_chapter || file.name;
            const totalMin = extractedChapters.reduce(
              (s, c) => s + (c.estimated_minutes ?? 30),
              0
            );
            const summary: ExtractionSummary = {
              docName: file.name,
              parentChapter,
              count: extractedChapters.length,
              totalMin,
              chapters: extractedChapters.map((c) => ({
                name: c.name,
                minutes: c.estimated_minutes ?? 30,
                difficulty: c.difficulty ?? 3,
                summary: c.summary,
              })),
              ocrUsed,
              extractedText: extractedText.slice(0, 2000),
            };
            setExtractionSummaries((prev) => [...prev, summary]);
          } else {
            setMessages((p) => [
              ...p,
              {
                role: "assistant",
                content: `\u26a0\ufe0f Document "${file.name}" was uploaded but no chapters could be extracted. Try a document with clearer chapter headings.`,
              },
            ]);
          }
        }
      } catch (err) {
        console.error("Upload/extract error:", err);
        setMessages((p) => [
          ...p,
          {
            role: "assistant",
            content: `\u274c Unexpected error during upload: ${err instanceof Error ? err.message : "unknown error"}`,
          },
        ]);
      } finally {
        setUploading(false);
        setExtracting(false);
      }
    },
    [model, provider, apiKey]
  );

  /* ─── Generate plan ────────────────────────── */
  const handleGenerate = useCallback(async () => {
    setGenerating(true);
    try {
      const availTimes: string[] = [];
      if (availMorning) availTimes.push("morning");
      if (availEvening) availTimes.push("evening");
      if (availWeekend) availTimes.push("weekend");

      const schedule = schoolSchedule ?? {
        school_start: schoolStart,
        school_end: schoolEnd,
        available_times: availTimes,
        method: "manual",
      };

      const topicsPayload = chapters.map((c) => ({
        name: c.name,
        parent_chapter: c.parent_chapter ?? "",
        subject: c.subject ?? "General",
        hours: c.hours ?? (c.estimated_minutes ? c.estimated_minutes / 60 : 0.5),
        estimated_minutes: c.estimated_minutes ?? 30,
        difficulty: c.difficulty ?? 3,
        key_concepts: c.key_concepts ?? [],
        summary: c.summary ?? "",
      }));

      const availability = (collectedInfo.availability as Record<string, string[]>) ?? {};
      const targetDate = (collectedInfo.target_date as string) ?? null;

      const resp = await studyPlanGenerate({
        user_id: "default",
        session_id: sessionId,
        topics: topicsPayload,
        availability,
        target_date: targetDate,
        session_duration: 60,
        include_breaks: true,
        include_review_sessions: true,
        exams,
        school_schedule: schedule,
        doc_ids: docIds,
        model,
        provider_type: provider,
        api_key: apiKey || null,
      });

      if (resp.success && resp.sessions) {
        const rawSessions = Array.isArray(resp.sessions) ? resp.sessions : [];
        setPlanSessions(rawSessions.map(mapRawSession));
        setPlanId(resp.plan_id ?? null);
        setPlanTitle(resp.title ?? "Study Plan");
        setSessionStatuses({});
        setActiveTab("plan");
        setSelectedDate(null);
      } else {
        setMessages((p) => [
          ...p,
          {
            role: "assistant",
            content: `\u26a0\ufe0f ${resp.message || "Could not generate the plan. Make sure all information is filled in."}`,
          },
        ]);
      }
    } catch (err) {
      console.error("Generate error:", err);
      setMessages((p) => [
        ...p,
        { role: "assistant", content: "\u274c Error generating the plan." },
      ]);
    } finally {
      setGenerating(false);
    }
  }, [
    chapters, exams, docIds, schoolSchedule, schoolStart, schoolEnd,
    availMorning, availEvening, availWeekend, collectedInfo, sessionId,
    model, provider, apiKey,
  ]);

  /* ─── Mark session (with auto-reschedule) ──── */
  const handleMarkSession = useCallback(
    async (sid: string, status: "completed" | "missed") => {
      if (!planId) return;
      try {
        const result = (await studyPlanMarkSession({
          plan_id: planId,
          session_id: sid,
          status,
        })) as Record<string, unknown>;

        // Backend says "Plan not found" → plan was lost after backend restart
        if (result.success === false) {
          setMessages((p) => [
            ...p,
            {
              role: "assistant",
              content: `⚠️ ${(result.message as string) || "Plan not found on the server."} Please regenerate the plan to enable tracking and rescheduling.`,
            },
          ]);
          return;
        }

        setSessionStatuses((prev) => ({ ...prev, [sid]: status }));

        if (status === "missed" && result.rescheduled) {
          const plan = result.plan as Record<string, unknown> | undefined;
          if (plan?.sessions && Array.isArray(plan.sessions)) {
            // Map ALL sessions (original + makeup) from backend format
            const mapped = (plan.sessions as Record<string, unknown>[]).map(mapRawSession);
            setPlanSessions(mapped);
            const newStatuses: Record<string, string> = {};
            for (const s of mapped) {
              const st = (s as Record<string, unknown>).status as string | undefined;
              if (st === "completed" || st === "missed") {
                newStatuses[s.id] = st;
              }
            }
            setSessionStatuses(newStatuses);
          } else if (result.new_sessions && Array.isArray(result.new_sessions)) {
            const mappedNew = (result.new_sessions as Record<string, unknown>[]).map(mapRawSession);
            setPlanSessions((prev) => [...prev, ...mappedNew]);
          }
          // Show reschedule message
          const msg = result.message as string | undefined;
          if (msg) {
            setMessages((p) => [
              ...p,
              { role: "assistant", content: `\ud83d\udd04 ${msg}` },
            ]);
          }
        }
      } catch (err) {
        const msg =
          err instanceof Error
            ? err.message
            : typeof err === "object" && err !== null && "details" in err
            ? String((err as Record<string, unknown>).details)
            : String(err);
        console.error("Mark session error:", msg);
        setMessages((p) => [
          ...p,
          { role: "assistant", content: `\u274c Error marking session: ${msg}` },
        ]);
      }
    },
    [planId]
  );

  /* ─── Add exam ─────────────────────────────── */
  const handleAddExam = () => {
    if (!examSubject || !examDate) return;
    let linkedChapters: string[] = [];
    if (chapters.length > 0) {
      linkedChapters = examChapters;
    } else if (examManualChapters.trim()) {
      linkedChapters = examManualChapters
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean);
    }
    setExams((prev) => [
      ...prev,
      { subject: examSubject, date: examDate, chapters: linkedChapters },
    ]);
    setExamSubject("");
    setExamDate("");
    setExamChapters([]);
    setExamManualChapters("");
  };

  /* ─── Save school schedule ─────────────────── */
  const handleSaveSchedule = () => {
    const availTimes: string[] = [];
    if (availMorning) availTimes.push("morning");
    if (availEvening) availTimes.push("evening");
    if (availWeekend) availTimes.push("weekend");
    setSchoolSchedule({
      school_start: schoolStart,
      school_end: schoolEnd,
      available_times: availTimes,
      method: "manual",
    });
  };

  /* ─── Upload schedule file (OCR) ───────────── */
  const handleScheduleUpload = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      const file = files[0];
      setScheduleUploading(true);
      setExtractedScheduleText(null);
      setExtractedScheduleDetails(null);
      setScheduleUsedFallback(false);
      setScheduleExtractionMessage(null);

      try {
        const uploadResult = (await uploadDocument(file)) as {
          doc_id?: string;
          extracted_text?: string;
          ocr_used?: boolean;
        };
        const docId = uploadResult.doc_id;
        const extractedText = uploadResult.extracted_text ?? null;
        const ocrUsed = uploadResult.ocr_used ?? false;

        if (extractedText) {
          const ocrLabel = ocrUsed ? " (OCR used)" : "";
          setExtractedScheduleText(
            `\ud83d\udcdd Extracted schedule text${ocrLabel}:\n\n${extractedText.slice(0, 2000)}`
          );
        }

        if (!docId) {
          console.error("Schedule upload: no doc_id returned");
          setExtractedScheduleText(
            (prev) => (prev ?? "") + "\n\n\u274c No doc_id returned from backend."
          );
          return;
        }

        const extractResult = await studyPlanExtractSchedule({
          doc_id: docId,
          text_content: extractedText,
          model,
          provider_type: provider,
          api_key: apiKey || null,
        });

        if (extractResult.success && extractResult.schedule) {
          const sched = extractResult.schedule;
          const fallbackUsed = extractResult.is_default_fallback === true;
          setExtractedScheduleDetails(sched);
          setScheduleUsedFallback(fallbackUsed);
          setScheduleExtractionMessage(extractResult.message ?? null);
          setSchoolSchedule({
            ...sched,
            method: fallbackUsed ? "default_fallback" : "ai_extracted",
            doc_id: docId,
          });
          if (fallbackUsed) {
            setExtractedScheduleText((prev) =>
              (prev ?? "") +
              "\n\n⚠️ OCR/AI could not reliably parse your timetable. Default hours were applied. Please verify manually."
            );
          }
        } else {
          setExtractedScheduleText(
            (prev) =>
              (prev ?? "") +
              "\n\n\u26a0\ufe0f AI could not extract the schedule. Try manual input."
          );
        }
      } catch (err) {
        console.error("Schedule upload/extract error:", err);
        setExtractedScheduleText(
          `\u274c Error uploading or extracting: ${err instanceof Error ? err.message : "unknown error"}. Check that the backend is running on port 8010.`
        );
      } finally {
        setScheduleUploading(false);
      }
    },
    [model, provider, apiKey]
  );

  /* ─── Quick Start: apply resources ─────────── */
  const handleApplyResources = () => {
    const newInfo = { ...collectedInfo };
    if (chapters.length > 0) {
      newInfo.curriculum_topics = chapters.map((c) => c.name);
    }
    if (exams.length > 0) {
      newInfo.exams = exams;
      if (!newInfo.target_date && exams[0]?.date) {
        newInfo.target_date = exams[0].date;
      }
    }
    setCollectedInfo(newInfo);

    const topicsStr = chapters.map((c) => c.name).join(", ");
    setMessages((p) => [
      ...p,
      {
        role: "assistant",
        content: `\ud83d\udcda Resources loaded!\n\n**Topics:** ${topicsStr || "(none)"}\n\nTell me:\n- \u23f0 When can you study?\n- \ud83d\udcc5 When is your exam?`,
      },
    ]);
  };

  /* ─── Clear all resources ──────────────────── */
  const handleClearAll = () => {
    setChapters([]);
    setExams([]);
    setDocIds([]);
    setSchoolSchedule(null);
    setExtractionSummaries([]);
    setExtractedScheduleText(null);
    setExtractedScheduleDetails(null);
    setScheduleUsedFallback(false);
    setScheduleExtractionMessage(null);
  };

  /* ─── Clear plan ───────────────────────────── */
  const handleClearPlan = () => {
    setPlanSessions([]);
    setPlanId(null);
    setPlanTitle("");
    setSessionStatuses({});
    setMessages([]);
    setCollectedInfo({});
    setInfoComplete(false);
    setActiveTab("chat");
  };

  // ── Computed ──
  const grouped = useMemo(() => groupSessionsByDate(planSessions), [planSessions]);
  const studySessions = planSessions.filter((s) => s.type === "study");
  const breakSessions = planSessions.filter(
    (s) => s.type === "break" || s.type === "long_break"
  );
  const completedCount = studySessions.filter(
    (s) => sessionStatuses[s.id] === "completed"
  ).length;
  const missedCount = studySessions.filter(
    (s) => sessionStatuses[s.id] === "missed"
  ).length;
  const makeupCount = studySessions.filter(
    (s) => (s as Record<string, unknown>).is_makeup_session
  ).length;
  const progress =
    studySessions.length > 0
      ? Math.round((completedCount / studySessions.length) * 100)
      : 0;
  const totalHours = useMemo(() => computeSessionHours(studySessions), [studySessions]);
  const uniqueDays = useMemo(
    () => new Set(planSessions.map((s) => s.date)).size,
    [planSessions]
  );

  const chapterGroups = useMemo(() => {
    const map = new Map<string, ChapterItem[]>();
    for (const ch of chapters) {
      const parent = ch.parent_chapter || ch.doc_name || "Other";
      if (!map.has(parent)) map.set(parent, []);
      map.get(parent)!.push(ch);
    }
    return [...map.entries()];
  }, [chapters]);

  const subjectHours = useMemo(() => {
    const map = new Map<string, number>();
    for (const s of studySessions) {
      const subj = s.subject || "Other";
      try {
        const sp = (s.start_time || "0:0").split(":");
        const ep = (s.end_time || "0:0").split(":");
        const hrs =
          (parseInt(ep[0]) * 60 +
            parseInt(ep[1]) -
            (parseInt(sp[0]) * 60 + parseInt(sp[1]))) /
          60;
        map.set(subj, (map.get(subj) || 0) + hrs);
      } catch {
        /* skip */
      }
    }
    return [...map.entries()].sort(([, a], [, b]) => b - a);
  }, [studySessions]);

  const dayList = useMemo(() => grouped.map(([d]) => d), [grouped]);
  const effectiveDate =
    selectedDate && dayList.includes(selectedDate) ? selectedDate : dayList[0] ?? null;
  const hasResources = chapters.length > 0 || exams.length > 0;

  // Get sessions for the selected day
  const daySessions = useMemo(() => {
    if (!effectiveDate) return [];
    return (grouped.find(([d]) => d === effectiveDate)?.[1] ?? []).sort((a, b) =>
      (a.start_time || "").localeCompare(b.start_time || "")
    );
  }, [grouped, effectiveDate]);

  const dayStudyCount = daySessions.filter((s) => s.type === "study").length;

  /* ──────────────────────────────────────────────
     Render
     ────────────────────────────────────────────── */

  return (
    <TemplateShell title="Study Plan">
      {/* Page Header */}
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">{"\ud83d\udcc5"} Smart Study Planner</h1>
          <p className="eduquill-muted">
            Create a personalized study schedule with AI and OR-Tools optimization.
            Upload your courses, chat with the assistant, then generate your plan.
          </p>
        </div>
        <div className="eduquill-action-row" style={{ gap: 8 }}>
          <button
            className={`btn ${activeTab === "chat" ? "btn-primary" : "btn-outline-primary"}`}
            onClick={() => setActiveTab("chat")}
          >
            {"\ud83d\udcac"} Chat &amp; Config
          </button>
          <button
            className={`btn ${activeTab === "plan" ? "btn-primary" : "btn-outline-primary"}`}
            onClick={() => setActiveTab("plan")}
            disabled={planSessions.length === 0}
          >
            {"\ud83d\udccb"} Plan ({planSessions.length} sessions)
          </button>
        </div>
      </div>

      {/* ════════ TAB: CHAT & CONFIG ════════ */}
      {activeTab === "chat" && (
        <div className="eduquill-grid two" style={{ marginTop: 18, alignItems: "start" }}>
          {/* LEFT: Chat + Generate */}
          <div>
            {/* AI Settings */}
            <div className="eduquill-card" style={{ marginBottom: 14 }}>
              <div className="eduquill-section-title">{"\u2699\ufe0f"} AI Configuration</div>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <div style={{ flex: 1, minWidth: 140 }}>
                  <label className="eduquill-form-label" htmlFor="sp-provider">
                    Provider
                  </label>
                  <select
                    id="sp-provider"
                    className="eduquill-form-control"
                    value={provider}
                    onChange={(e) => setProvider(e.target.value as "ollama" | "groq")}
                  >
                    <option value="ollama">Ollama (Local)</option>
                    <option value="groq">Groq (Cloud)</option>
                  </select>
                </div>
                <div style={{ flex: 1, minWidth: 140 }}>
                  <label className="eduquill-form-label" htmlFor="sp-model">
                    Model
                  </label>
                  <select
                    id="sp-model"
                    className="eduquill-form-control"
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                  >
                    {modelOptions.map((m) => (
                      <option key={m.value} value={m.value}>
                        {m.label}
                      </option>
                    ))}
                  </select>
                </div>
                {provider === "groq" && (
                  <div style={{ flex: 1, minWidth: 140 }}>
                    <label className="eduquill-form-label" htmlFor="sp-apikey">
                      API Key
                    </label>
                    <input
                      id="sp-apikey"
                      className="eduquill-form-control"
                      type="password"
                      value={apiKey}
                      onChange={(e) => setApiKey(e.target.value)}
                      placeholder="Optional if .env configured"
                    />
                  </div>
                )}
              </div>
            </div>

            {/* Quick Start */}
            {hasResources && !collectedInfo.curriculum_topics && (
              <div
                className="eduquill-card"
                style={{
                  marginBottom: 14,
                  background: "linear-gradient(135deg, #e8f5e9 0%, #f1f8e9 100%)",
                  border: "1px solid #c8e6c9",
                }}
              >
                <div className="eduquill-section-title">
                  {"\ud83d\ude80"} Quick Start — Use Your Resources
                </div>
                <p className="eduquill-muted" style={{ marginBottom: 10 }}>
                  You have uploaded resources! Click below to apply them automatically.
                </p>
                <button
                  className="btn btn-primary"
                  onClick={handleApplyResources}
                  style={{ width: "100%" }}
                >
                  {"\ud83d\udcda"} Apply Resources to Plan
                </button>
              </div>
            )}

            {/* Chat */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udcac"} Study Plan Assistant
              </div>
              <p className="eduquill-muted" style={{ marginBottom: 12 }}>
                The assistant will collect your subjects, deadline, and availability to
                create your schedule.
              </p>

              {/* Messages */}
              <div
                style={{
                  maxHeight: 400,
                  overflowY: "auto",
                  marginBottom: 14,
                  padding: "8px 4px",
                  border: "1px solid var(--eduquill-border-light, #e2e8f0)",
                  borderRadius: 8,
                  background: "var(--eduquill-surface-alt, #f8fafc)",
                }}
              >
                {messages.length === 0 && (
                  <div style={{ textAlign: "center", padding: 30 }}>
                    <div
                      style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: 8 }}
                    >
                      {"\ud83d\udc4b"} Welcome! I&apos;m your Study Plan Assistant.
                    </div>
                    <div className="eduquill-muted">
                      Tell me:
                      <ul
                        style={{
                          textAlign: "left",
                          display: "inline-block",
                          margin: "8px 0",
                        }}
                      >
                        <li>{"\ud83d\udcda"} What subjects/chapters you need to study</li>
                        <li>{"\ud83d\udcc5"} When your exams or deadlines are</li>
                        <li>{"\u23f0"} Your available study hours</li>
                      </ul>
                      <div style={{ fontStyle: "italic", fontSize: "0.9rem" }}>
                        Pro tip: Add your resources on the right for a quick setup!
                      </div>
                    </div>
                  </div>
                )}
                {messages.map((msg, i) => (
                  <div
                    key={i}
                    style={{
                      display: "flex",
                      justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
                      marginBottom: 8,
                      padding: "0 8px",
                    }}
                  >
                    <div
                      style={{
                        maxWidth: "80%",
                        padding: "10px 16px",
                        borderRadius:
                          msg.role === "user"
                            ? "16px 16px 4px 16px"
                            : "16px 16px 16px 4px",
                        background:
                          msg.role === "user"
                            ? "linear-gradient(135deg, #667eea 0%, #764ba2 100%)"
                            : "white",
                        color: msg.role === "user" ? "white" : "#2c3e50",
                        boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
                        border:
                          msg.role === "assistant" ? "1px solid #e9ecef" : "none",
                        whiteSpace: "pre-wrap",
                        fontSize: "0.95rem",
                        lineHeight: 1.5,
                      }}
                    >
                      {msg.content}
                    </div>
                  </div>
                ))}
                {chatLoading && (
                  <div style={{ padding: "0 8px" }}>
                    <div
                      style={{
                        display: "inline-block",
                        padding: "10px 16px",
                        borderRadius: "16px 16px 16px 4px",
                        background: "white",
                        border: "1px solid #e9ecef",
                        color: "#999",
                      }}
                    >
                      {"\u23f3"} Thinking...
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>

              {/* Input */}
              <div style={{ display: "flex", gap: 8 }}>
                <input
                  className="eduquill-form-control"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) =>
                    e.key === "Enter" && !e.shiftKey && handleChat()
                  }
                  placeholder="e.g. I need to study math and physics for Feb 20..."
                  disabled={chatLoading}
                  style={{ flex: 1 }}
                />
                <button
                  className="btn btn-primary"
                  onClick={handleChat}
                  disabled={chatLoading || !chatInput.trim()}
                >
                  {"\u27a4"}
                </button>
              </div>

              {/* Collected info pills */}
              {Object.keys(collectedInfo).length > 0 && (
                <div
                  style={{
                    marginTop: 12,
                    display: "flex",
                    gap: 6,
                    flexWrap: "wrap",
                  }}
                >
                  {collectedInfo.curriculum_topics && (
                    <div className="eduquill-pill success">
                      {"\u2705"} Topics{" "}
                      {Array.isArray(collectedInfo.curriculum_topics)
                        ? `(${(collectedInfo.curriculum_topics as string[]).length})`
                        : ""}
                    </div>
                  )}
                  {collectedInfo.target_date && (
                    <div className="eduquill-pill success">
                      {"\u2705"} Deadline: {String(collectedInfo.target_date)}
                    </div>
                  )}
                  {collectedInfo.availability && (
                    <div className="eduquill-pill success">
                      {"\u2705"} Availability
                    </div>
                  )}
                  {!infoComplete && (
                    <div className="eduquill-pill">{"\u23f3"} Info incomplete</div>
                  )}
                  {infoComplete && (
                    <div className="eduquill-pill success">
                      {"\ud83c\udf89"} Ready to generate!
                    </div>
                  )}
                </div>
              )}

              {/* Generate button */}
              <div style={{ marginTop: 16 }}>
                <button
                  className="btn btn-primary"
                  onClick={handleGenerate}
                  disabled={generating || chapters.length === 0}
                  style={{ width: "100%" }}
                >
                  {generating
                    ? "\u23f3 Generating..."
                    : "\ud83d\ude80 Generate Study Plan"}
                </button>
                {chapters.length === 0 && (
                  <div
                    className="eduquill-muted"
                    style={{ marginTop: 6, fontSize: "0.85rem" }}
                  >
                    {"\u26a0\ufe0f"} Upload at least one document to extract chapters
                    before generating.
                  </div>
                )}
              </div>
            </div>

            {/* Quick Add buttons */}
            {(chapters.length > 0 || exams.length > 0) && (
              <div className="eduquill-card" style={{ marginTop: 14 }}>
                <div className="eduquill-section-title">
                  {"\u26a1"} Quick Actions
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {chapters.length > 0 && (
                    <button
                      className="btn btn-outline-primary btn-sm"
                      onClick={() => {
                        setCollectedInfo((prev) => ({
                          ...prev,
                          curriculum_topics: chapters.map((c) => c.name),
                        }));
                      }}
                    >
                      {"\ud83d\udcda"} Use uploaded topics
                    </button>
                  )}
                  {exams.length > 0 && (
                    <button
                      className="btn btn-outline-primary btn-sm"
                      onClick={() => {
                        setCollectedInfo((prev) => ({
                          ...prev,
                          target_date: exams[0].date,
                          exams,
                        }));
                      }}
                    >
                      {"\ud83d\udcdd"} Use exam dates
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* RIGHT: Resources sidebar */}
          <div>
            {/* Upload Document */}
            <div className="eduquill-card" style={{ marginBottom: 14 }}>
              <div className="eduquill-section-title">
                {"\ud83d\udcd6"} Course Upload
              </div>
              <p className="eduquill-muted" style={{ marginBottom: 10 }}>
                Upload your documents (PDF, TXT, images) and AI will automatically
                extract chapters.
              </p>
              <input
                type="file"
                accept=".pdf,.txt,.png,.jpg,.jpeg"
                multiple
                onChange={(e) => handleUploadAndExtract(e.target.files)}
                disabled={uploading}
                style={{ marginBottom: 8 }}
              />
              {(uploading || extracting) && (
                <div className="eduquill-muted">
                  {uploading
                    ? "\ud83d\udce4 Uploading..."
                    : "\ud83e\udd16 Extracting chapters..."}
                </div>
              )}

              {/* Extraction summaries */}
              {extractionSummaries.map((es, idx) => (
                <div
                  key={idx}
                  style={{
                    marginTop: 10,
                    background: "#f0fdf4",
                    border: "1px solid #bbf7d0",
                    borderRadius: 8,
                    padding: "10px 14px",
                    fontSize: "0.88rem",
                  }}
                >
                  {es.extractedText && (
                    <details style={{ marginBottom: 8 }}>
                      <summary
                        style={{
                          cursor: "pointer",
                          fontWeight: 600,
                          marginBottom: 4,
                        }}
                      >
                        {"\ud83d\udcdd"} Extracted text from {es.docName}
                        {es.ocrUsed ? " (OCR used)" : ""}
                      </summary>
                      <textarea
                        readOnly
                        value={es.extractedText}
                        rows={5}
                        style={{
                          width: "100%",
                          fontSize: "0.82rem",
                          resize: "vertical",
                          background: "#f8f9fa",
                          border: "1px solid #dee2e6",
                          borderRadius: 6,
                          padding: 8,
                        }}
                      />
                    </details>
                  )}
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>
                    {"\u2705"} Chapter{" "}
                    <strong>{es.parentChapter}</strong> &mdash; {es.count} parts
                    extracted &mdash; Total: {timeDisplay(es.totalMin)}
                  </div>
                  {es.chapters.map((ch, j) => (
                    <div key={j} style={{ paddingLeft: 8, marginBottom: 2 }}>
                      <span>
                        {"\ud83d\udcc4"} <strong>{ch.name}</strong> &mdash;{" "}
                        {timeDisplay(ch.minutes)} &mdash;{" "}
                        {"\u2b50".repeat(ch.difficulty)}
                      </span>
                      {ch.summary && (
                        <div
                          className="eduquill-muted"
                          style={{
                            fontStyle: "italic",
                            paddingLeft: 16,
                            fontSize: "0.82rem",
                          }}
                        >
                          {ch.summary}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ))}
            </div>

            {/* Chapters */}
            {chapterGroups.length > 0 && (
              <div className="eduquill-card" style={{ marginBottom: 14 }}>
                <div className="eduquill-section-title">
                  {"\ud83d\udcda"} {chapterGroups.length} Chapter(s) &mdash;{" "}
                  {chapters.length} parts
                </div>
                {chapterGroups.map(([parent, sections]) => {
                  const totalMin = sections.reduce(
                    (s, c) => s + (c.estimated_minutes ?? 30),
                    0
                  );
                  return (
                    <details key={parent} style={{ marginBottom: 10 }}>
                      <summary
                        style={{
                          fontWeight: 600,
                          cursor: "pointer",
                          marginBottom: 4,
                        }}
                      >
                        {"\ud83d\udcd6"} {parent}{" "}
                        <span
                          className="eduquill-muted"
                          style={{ fontWeight: 400 }}
                        >
                          ({sections.length} parts &mdash; {timeDisplay(totalMin)})
                        </span>
                      </summary>
                      {sections.map((sec, j) => (
                        <div
                          key={j}
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            padding: "4px 8px",
                            fontSize: "0.88rem",
                          }}
                        >
                          <span>
                            {"\ud83d\udcc4"} {sec.name} &mdash;{" "}
                            {timeDisplay(sec.estimated_minutes ?? 30)} &mdash;{" "}
                            {"\u2b50".repeat(sec.difficulty ?? 3)}
                          </span>
                          <button
                            className="btn btn-outline-danger btn-sm"
                            style={{
                              padding: "2px 8px",
                              fontSize: "0.75rem",
                            }}
                            onClick={() => {
                              const flatIdx = chapters.indexOf(sec);
                              setChapters((prev) =>
                                prev.filter((_, idx) => idx !== flatIdx)
                              );
                            }}
                          >
                            {"\ud83d\uddd1\ufe0f"}
                          </button>
                        </div>
                      ))}
                    </details>
                  );
                })}
              </div>
            )}

            {/* Schedule Config */}
            <div className="eduquill-card" style={{ marginBottom: 14 }}>
              <div className="eduquill-section-title">
                {"\u23f0"} School Schedule
              </div>

              <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
                <button
                  className={`btn btn-sm ${scheduleMode === "manual" ? "btn-primary" : "btn-outline-primary"}`}
                  onClick={() => setScheduleMode("manual")}
                  style={{ flex: 1 }}
                >
                  {"\ud83d\udcdd"} Manual input
                </button>
                <button
                  className={`btn btn-sm ${scheduleMode === "upload" ? "btn-primary" : "btn-outline-primary"}`}
                  onClick={() => setScheduleMode("upload")}
                  style={{ flex: 1 }}
                >
                  {"\ud83d\udcc4"} Upload file (OCR)
                </button>
              </div>

              {scheduleMode === "manual" && (
                <>
                  <p
                    className="eduquill-muted"
                    style={{ marginBottom: 8, fontSize: "0.88rem" }}
                  >
                    When are you NOT available to study?
                  </p>
                  <div style={{ display: "flex", gap: 10, marginBottom: 8 }}>
                    <div style={{ flex: 1 }}>
                      <label className="eduquill-form-label">School start</label>
                      <input
                        className="eduquill-form-control"
                        type="time"
                        value={schoolStart}
                        onChange={(e) => setSchoolStart(e.target.value)}
                      />
                    </div>
                    <div style={{ flex: 1 }}>
                      <label className="eduquill-form-label">School end</label>
                      <input
                        className="eduquill-form-control"
                        type="time"
                        value={schoolEnd}
                        onChange={(e) => setSchoolEnd(e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="eduquill-form-label">Available slots:</div>
                  <div
                    style={{
                      display: "flex",
                      gap: 12,
                      flexWrap: "wrap",
                      marginBottom: 8,
                    }}
                  >
                    <label
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 4,
                        cursor: "pointer",
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={availMorning}
                        onChange={(e) => setAvailMorning(e.target.checked)}
                      />
                      {"\ud83c\udf05"} Morning (before school)
                    </label>
                    <label
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 4,
                        cursor: "pointer",
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={availEvening}
                        onChange={(e) => setAvailEvening(e.target.checked)}
                      />
                      {"\ud83c\udf19"} Evening (after school)
                    </label>
                    <label
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 4,
                        cursor: "pointer",
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={availWeekend}
                        onChange={(e) => setAvailWeekend(e.target.checked)}
                      />
                      {"\ud83c\udf89"} Weekend
                    </label>
                  </div>
                  <button
                    className="btn btn-outline-primary btn-sm"
                    onClick={handleSaveSchedule}
                    style={{ width: "100%" }}
                  >
                    {"\ud83d\udcbe"} Save Schedule
                  </button>
                </>
              )}

              {scheduleMode === "upload" && (
                <>
                  <p
                    className="eduquill-muted"
                    style={{ marginBottom: 8, fontSize: "0.88rem" }}
                  >
                    Upload your schedule (PDF, PNG/JPG, or text file) and AI will
                    automatically extract your availability.
                  </p>
                  <input
                    type="file"
                    accept=".pdf,.txt,.png,.jpg,.jpeg"
                    onChange={(e) => handleScheduleUpload(e.target.files)}
                    disabled={scheduleUploading}
                    style={{ marginBottom: 8 }}
                  />
                  {scheduleUploading && (
                    <div className="eduquill-muted" style={{ marginBottom: 8 }}>
                      {"\ud83e\udd16"} Upload &amp; OCR analysis in progress...
                    </div>
                  )}
                  {extractedScheduleText && (
                    <div style={{ marginBottom: 10 }}>
                      <label className="eduquill-form-label">
                        {"\ud83d\udcdd"} Extracted schedule content
                      </label>
                      <textarea
                        className="eduquill-form-control"
                        value={extractedScheduleText}
                        readOnly
                        rows={6}
                        style={{
                          fontSize: "0.82rem",
                          resize: "vertical",
                          background: "#f8f9fa",
                        }}
                      />
                    </div>
                  )}
                  {extractedScheduleDetails && (
                    <div
                      style={{
                        background: scheduleUsedFallback ? "#fff7ed" : "#f0fdf4",
                        border: scheduleUsedFallback ? "1px solid #fdba74" : "1px solid #bbf7d0",
                        borderRadius: 8,
                        padding: "10px 14px",
                        marginBottom: 8,
                        fontSize: "0.88rem",
                      }}
                    >
                      <div style={{ fontWeight: 600, marginBottom: 4 }}>
                        {scheduleUsedFallback
                          ? "⚠️ Default schedule applied (verify manually)"
                          : "\u2705 Schedule extracted by AI"}
                      </div>
                      {scheduleExtractionMessage && (
                        <div className="eduquill-muted" style={{ marginBottom: 4 }}>
                          {scheduleExtractionMessage}
                        </div>
                      )}
                      <div>
                        {"\ud83c\udfe2"} School:{" "}
                        {extractedScheduleDetails.school_start ?? "?"} {"\u2192"}{" "}
                        {extractedScheduleDetails.school_end ?? "?"}
                      </div>
                      {extractedScheduleDetails.available_times &&
                        extractedScheduleDetails.available_times.length > 0 && (
                          <div>
                            {"\u23f0"} Available:{" "}
                            {extractedScheduleDetails.available_times.join(", ")}
                          </div>
                        )}
                      {extractedScheduleDetails.blocked_slots &&
                        extractedScheduleDetails.blocked_slots.length > 0 && (
                          <div style={{ marginTop: 4 }}>
                            <div>
                              {"\ud83d\udeab"} Blocked slots (
                              {extractedScheduleDetails.blocked_slots.length}):
                            </div>
                            {extractedScheduleDetails.blocked_slots.map(
                              (slot, i) => (
                                <div
                                  key={i}
                                  className="eduquill-muted"
                                  style={{
                                    paddingLeft: 12,
                                    fontSize: "0.82rem",
                                  }}
                                >
                                  {slot.day?.charAt(0).toUpperCase()}
                                  {slot.day?.slice(1)}:{" "}
                                  {String(slot.start_hour).padStart(2, "0")}:
                                  {String(slot.start_minute).padStart(2, "0")}
                                  {" \u2192 "}
                                  {String(slot.end_hour).padStart(2, "0")}:
                                  {String(slot.end_minute).padStart(2, "0")}
                                  {slot.subject ? ` \u2014 ${slot.subject}` : ""}
                                </div>
                              )
                            )}
                          </div>
                        )}
                    </div>
                  )}
                </>
              )}

              {schoolSchedule && (
                <div
                  className="eduquill-muted"
                  style={{ marginTop: 6, fontSize: "0.85rem" }}
                >
                  {"\u2705"} Schedule saved
                  {(schoolSchedule as Record<string, unknown>).method ===
                    "ai_extracted" && " (AI/OCR extracted)"}
                  {(schoolSchedule as Record<string, unknown>).method ===
                    "default_fallback" && " (default values \u2014 verify manually)"}
                </div>
              )}
            </div>

            {/* Exams */}
            <div className="eduquill-card" style={{ marginBottom: 14 }}>
              <div className="eduquill-section-title">{"\ud83d\udcdd"} Exams</div>
              {exams.length > 0 && (
                <div style={{ marginBottom: 10 }}>
                  {exams.map((ex, i) => (
                    <div
                      key={i}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        padding: "6px 0",
                        borderBottom:
                          "1px solid var(--eduquill-border-light, #eee)",
                      }}
                    >
                      <div>
                        <strong>{ex.subject}</strong>{" "}
                        <span className="eduquill-muted">
                          &mdash; {ex.date}
                        </span>
                        {ex.chapters.length > 0 && (
                          <span
                            className="eduquill-muted"
                            style={{ fontSize: "0.82rem" }}
                          >
                            {" "}
                            ({ex.chapters.length} chapters)
                          </span>
                        )}
                      </div>
                      <button
                        className="btn btn-outline-danger btn-sm"
                        style={{
                          padding: "2px 8px",
                          fontSize: "0.75rem",
                        }}
                        onClick={() =>
                          setExams((prev) => prev.filter((_, j) => j !== i))
                        }
                      >
                        {"\ud83d\uddd1\ufe0f"}
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <label className="eduquill-form-label">Subject</label>
              <input
                className="eduquill-form-control"
                value={examSubject}
                onChange={(e) => setExamSubject(e.target.value)}
                placeholder="e.g. Mathematics"
              />
              <label className="eduquill-form-label" style={{ marginTop: 8 }}>
                Exam date
              </label>
              <input
                className="eduquill-form-control"
                type="date"
                value={examDate}
                onChange={(e) => setExamDate(e.target.value)}
              />

              {chapters.length > 0 ? (
                <>
                  <div
                    style={{
                      display: "flex",
                      gap: 8,
                      marginTop: 10,
                      marginBottom: 6,
                    }}
                  >
                    <button
                      className={`btn btn-sm ${examSelectMode === "chapters" ? "btn-primary" : "btn-outline-primary"}`}
                      onClick={() => {
                        setExamSelectMode("chapters");
                        setExamChapters([]);
                      }}
                      style={{ flex: 1, fontSize: "0.8rem" }}
                    >
                      {"\ud83d\udcd6"} Whole chapters
                    </button>
                    <button
                      className={`btn btn-sm ${examSelectMode === "sections" ? "btn-primary" : "btn-outline-primary"}`}
                      onClick={() => {
                        setExamSelectMode("sections");
                        setExamChapters([]);
                      }}
                      style={{ flex: 1, fontSize: "0.8rem" }}
                    >
                      {"\ud83d\udcc4"} Individual sections
                    </button>
                  </div>

                  {examSelectMode === "chapters" ? (
                    <>
                      <label className="eduquill-form-label">
                        Select whole chapters
                      </label>
                      <div
                        style={{
                          maxHeight: 140,
                          overflowY: "auto",
                          fontSize: "0.88rem",
                        }}
                      >
                        {chapterGroups.map(([parent, sections]) => {
                          const allNames = sections.map((s) => s.name);
                          const allSelected = allNames.every((n) =>
                            examChapters.includes(n)
                          );
                          return (
                            <label
                              key={parent}
                              style={{
                                display: "flex",
                                alignItems: "center",
                                gap: 4,
                                cursor: "pointer",
                                padding: "3px 0",
                              }}
                            >
                              <input
                                type="checkbox"
                                checked={allSelected}
                                onChange={(e) => {
                                  if (e.target.checked) {
                                    setExamChapters((prev) => [
                                      ...new Set([...prev, ...allNames]),
                                    ]);
                                  } else {
                                    setExamChapters((prev) =>
                                      prev.filter(
                                        (n) => !allNames.includes(n)
                                      )
                                    );
                                  }
                                }}
                              />
                              {"\ud83d\udcd6"} {parent} ({sections.length}{" "}
                              sections)
                            </label>
                          );
                        })}
                      </div>
                    </>
                  ) : (
                    <>
                      <label className="eduquill-form-label">
                        Select sections
                      </label>
                      <div
                        style={{
                          maxHeight: 140,
                          overflowY: "auto",
                          fontSize: "0.88rem",
                        }}
                      >
                        {chapters.map((ch, i) => (
                          <label
                            key={i}
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: 4,
                              cursor: "pointer",
                              padding: "2px 0",
                            }}
                          >
                            <input
                              type="checkbox"
                              checked={examChapters.includes(ch.name)}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  setExamChapters((prev) => [
                                    ...prev,
                                    ch.name,
                                  ]);
                                } else {
                                  setExamChapters((prev) =>
                                    prev.filter((n) => n !== ch.name)
                                  );
                                }
                              }}
                            />
                            {ch.parent_chapter
                              ? `${ch.parent_chapter} \u2192 `
                              : ""}
                            {ch.name}
                          </label>
                        ))}
                      </div>
                    </>
                  )}
                </>
              ) : (
                <div style={{ marginTop: 8 }}>
                  <div
                    className="eduquill-muted"
                    style={{ fontSize: "0.85rem", marginBottom: 4 }}
                  >
                    {"\u26a0\ufe0f"} Upload documents first, or enter chapters
                    manually:
                  </div>
                  <input
                    className="eduquill-form-control"
                    value={examManualChapters}
                    onChange={(e) => setExamManualChapters(e.target.value)}
                    placeholder="Chapters separated by commas"
                  />
                </div>
              )}

              <button
                className="btn btn-outline-primary btn-sm"
                style={{ marginTop: 8, width: "100%" }}
                onClick={handleAddExam}
                disabled={!examSubject || !examDate}
              >
                {"\u2795"} Add Exam
              </button>
            </div>

            {/* Clear All */}
            {(chapters.length > 0 || exams.length > 0 || schoolSchedule) && (
              <button
                className="btn btn-outline-danger btn-sm"
                style={{ width: "100%", marginBottom: 14 }}
                onClick={handleClearAll}
              >
                {"\ud83d\uddd1\ufe0f"} Clear All Resources
              </button>
            )}

            {/* Plan management sidebar */}
            {planSessions.length > 0 && (
              <div className="eduquill-card">
                <div className="eduquill-section-title">
                  {"\ud83d\udcca"} Current Plan
                </div>
                <div style={{ marginBottom: 8 }}>
                  <div
                    style={{
                      background: "#e9ecef",
                      borderRadius: 10,
                      height: 10,
                      overflow: "hidden",
                      marginBottom: 4,
                    }}
                  >
                    <div
                      style={{
                        background:
                          "linear-gradient(90deg, #667eea 0%, #764ba2 100%)",
                        height: "100%",
                        borderRadius: 10,
                        width: `${progress}%`,
                        transition: "width 0.5s ease",
                      }}
                    />
                  </div>
                  <div
                    className="eduquill-muted"
                    style={{ fontSize: "0.85rem" }}
                  >
                    {progress}% completed &mdash; {completedCount}/
                    {studySessions.length} sessions
                  </div>
                </div>
                <button
                  className="btn btn-outline-danger btn-sm"
                  style={{ width: "100%" }}
                  onClick={handleClearPlan}
                >
                  {"\ud83d\uddd1\ufe0f"} Delete Plan
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ════════ TAB: PLAN VIEW ════════ */}
      {activeTab === "plan" && planSessions.length > 0 && (
        <div style={{ marginTop: 18 }}>
          {/* Stats row */}
          <div className="eduquill-grid two" style={{ marginBottom: 18 }}>
            {/* Progress */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udcca"} Progress
              </div>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 24,
                  padding: "20px 0",
                }}
              >
                <div style={{ position: "relative", width: 120, height: 120 }}>
                  <svg viewBox="0 0 100 100" width="120" height="120">
                    <circle
                      cx="50"
                      cy="50"
                      r="40"
                      fill="none"
                      stroke="#e2e8f0"
                      strokeWidth="8"
                    />
                    <circle
                      cx="50"
                      cy="50"
                      r="40"
                      fill="none"
                      stroke="#667eea"
                      strokeWidth="8"
                      strokeDasharray={`${progress * 2.51} 251`}
                      strokeLinecap="round"
                      transform="rotate(-90 50 50)"
                    />
                  </svg>
                  <div
                    style={{
                      position: "absolute",
                      top: "50%",
                      left: "50%",
                      transform: "translate(-50%, -50%)",
                      fontSize: "1.4rem",
                      fontWeight: 800,
                      color: "#667eea",
                    }}
                  >
                    {progress}%
                  </div>
                </div>
                <div>
                  <div>
                    <strong>{completedCount}</strong> completed
                  </div>
                  <div>
                    <strong>{missedCount}</strong> missed
                  </div>
                  <div>
                    <strong>
                      {studySessions.length - completedCount - missedCount}
                    </strong>{" "}
                    remaining
                  </div>
                </div>
              </div>
            </div>

            {/* Plan Summary */}
            <div className="eduquill-card">
              <div className="eduquill-section-title">
                {"\ud83d\udccb"} {planTitle || "My Plan"}
              </div>
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 6,
                  marginBottom: 10,
                }}
              >
                <div className="eduquill-pill">
                  {planSessions.length} total sessions
                </div>
                <div className="eduquill-pill">
                  {studySessions.length} study sessions
                </div>
                <div className="eduquill-pill">
                  {breakSessions.length} breaks
                </div>
                {makeupCount > 0 && (
                  <div className="eduquill-pill">
                    {"\ud83d\udd04"} {makeupCount} makeup(s)
                  </div>
                )}
                <div className="eduquill-pill">
                  {totalHours.toFixed(1)}h total
                </div>
                <div className="eduquill-pill">{uniqueDays} days</div>
              </div>
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  className="btn btn-outline-primary btn-sm"
                  onClick={() => setActiveTab("chat")}
                >
                  {"\u2190"} Configuration
                </button>
                <button
                  className="btn btn-outline-danger btn-sm"
                  onClick={handleClearPlan}
                >
                  {"\ud83d\uddd1\ufe0f"} Delete
                </button>
              </div>
            </div>
          </div>

          {/* Day selector */}
          <div
            style={{
              display: "flex",
              gap: 6,
              overflowX: "auto",
              padding: "4px 0",
              marginBottom: 16,
            }}
          >
            {dayList.map((d) => {
              const { day, num } = formatDateShort(d);
              const isSelected = d === effectiveDate;
              return (
                <button
                  key={d}
                  className={`btn btn-sm ${isSelected ? "btn-primary" : "btn-outline-primary"}`}
                  onClick={() => setSelectedDate(d)}
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    minWidth: 54,
                    padding: "6px 10px",
                    lineHeight: 1.2,
                  }}
                >
                  <span
                    style={{ fontSize: "0.75rem", textTransform: "capitalize" }}
                  >
                    {day}
                  </span>
                  <span style={{ fontSize: "1rem", fontWeight: 700 }}>{num}</span>
                </button>
              );
            })}
          </div>

          {/* Sessions for selected day */}
          {effectiveDate && (
            <div style={{ marginBottom: 18 }}>
              <div
                style={{
                  background:
                    "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                  color: "white",
                  padding: "12px 20px",
                  borderRadius: 10,
                  fontWeight: 600,
                  fontSize: "1.05rem",
                  marginBottom: 8,
                  boxShadow: "0 4px 15px rgba(102, 126, 234, 0.4)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <span>
                  {"\ud83d\udcc5"} {formatDateLabel(effectiveDate)}
                </span>
                <span style={{ fontSize: "0.9rem", fontWeight: 400 }}>
                  {dayStudyCount} study session(s)
                </span>
              </div>

              {daySessions.map((session) => {
                const isBreak =
                  session.type === "break" || session.type === "long_break";
                const status = sessionStatuses[session.id];
                const isMakeup = (session as Record<string, unknown>)
                  .is_makeup_session;

                if (isBreak) {
                  return (
                    <div
                      key={session.id}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 14,
                        padding: "10px 16px",
                        borderRadius: 10,
                        marginBottom: 6,
                        borderLeft: "5px solid #95a5a6",
                        background: "#f1f3f4",
                        fontSize: "0.9rem",
                        color: "#666",
                      }}
                    >
                      <div
                        style={{
                          background: "#95a5a6",
                          color: "white",
                          padding: "4px 12px",
                          borderRadius: 20,
                          fontSize: "0.85rem",
                          fontWeight: 600,
                          whiteSpace: "nowrap",
                        }}
                      >
                        {session.start_time} &ndash; {session.end_time}
                      </div>
                      <span>
                        {session.type === "long_break"
                          ? "\ud83c\udf7d\ufe0f"
                          : "\u2615"}{" "}
                        <strong>{session.topic || "Break"}</strong>
                      </span>
                    </div>
                  );
                }

                return (
                  <div
                    key={session.id}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 14,
                      padding: "12px 16px",
                      borderRadius: 10,
                      marginBottom: 6,
                      borderLeft: `5px solid ${session.color || "#667eea"}`,
                      background:
                        status === "completed"
                          ? "#f0fff4"
                          : status === "missed"
                            ? "#fff5f5"
                            : "white",
                      boxShadow: "0 1px 4px rgba(0,0,0,0.06)",
                      opacity: status === "completed" ? 0.7 : 1,
                      transition: "all 0.2s",
                    }}
                  >
                    {/* Time */}
                    <div
                      style={{
                        background:
                          "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
                        color: "white",
                        padding: "4px 12px",
                        borderRadius: 20,
                        fontSize: "0.85rem",
                        fontWeight: 600,
                        whiteSpace: "nowrap",
                      }}
                    >
                      {session.start_time} &ndash; {session.end_time}
                    </div>

                    {/* Content */}
                    <div style={{ flex: 1 }}>
                      <div
                        style={{
                          fontWeight: 600,
                          textDecoration:
                            status === "completed" ? "line-through" : "none",
                        }}
                      >
                        {session.subject}
                        {isMakeup && (
                          <span
                            style={{
                              marginLeft: 8,
                              background: "#fff3cd",
                              color: "#856404",
                              padding: "2px 8px",
                              borderRadius: 10,
                              fontSize: "0.75rem",
                              fontWeight: 600,
                            }}
                          >
                            {"\ud83d\udd04"} MAKEUP
                          </span>
                        )}
                        {session.topic && session.topic !== session.subject && (
                          <span
                            style={{
                              fontWeight: 400,
                              color: "#666",
                              marginLeft: 8,
                            }}
                          >
                            &mdash; {session.topic}
                          </span>
                        )}
                      </div>
                      {/* Chapter content / notes */}
                      {(session.chapter_content || (session as Record<string, unknown>).notes) && (
                        <div
                          className="eduquill-muted"
                          style={{ fontSize: "0.82rem", marginTop: 2 }}
                        >
                          {"\ud83d\udcd6"} {session.chapter_content || String((session as Record<string, unknown>).notes)}
                        </div>
                      )}
                      {/* Objectives — always visible */}
                      {session.objectives && session.objectives.length > 0 && (
                        <div style={{ fontSize: "0.82rem", marginTop: 4 }}>
                          <div style={{ fontWeight: 600, marginBottom: 2, color: "#4a5568" }}>
                            {"\ud83c\udfaf"} What to study:
                          </div>
                          <ul style={{ margin: "2px 0", paddingLeft: 20, color: "#4a5568" }}>
                            {session.objectives.slice(0, 8).map((obj, oi) => (
                              <li key={oi} style={{ marginBottom: 1 }}>
                                {obj}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>

                    {/* Actions */}
                    <div style={{ display: "flex", gap: 4 }}>
                      {status === "completed" ? (
                        <span className="eduquill-pill success">
                          {"\u2705"} Done
                        </span>
                      ) : status === "missed" ? (
                        <span className="eduquill-pill error">
                          {"\u274c"} Missed
                        </span>
                      ) : (
                        <>
                          <button
                            className="btn btn-outline-success btn-sm"
                            style={{
                              padding: "4px 10px",
                              fontSize: "0.8rem",
                            }}
                            onClick={() =>
                              handleMarkSession(session.id, "completed")
                            }
                            title="Mark as completed"
                          >
                            {"\u2705"}
                          </button>
                          <button
                            className="btn btn-outline-danger btn-sm"
                            style={{
                              padding: "4px 10px",
                              fontSize: "0.8rem",
                            }}
                            onClick={() =>
                              handleMarkSession(session.id, "missed")
                            }
                            title="Mark as missed (auto-reschedule)"
                          >
                            {"\u274c"}
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                );
              })}

              {daySessions.length === 0 && (
                <div
                  className="eduquill-card"
                  style={{ textAlign: "center", padding: 30 }}
                >
                  <div className="eduquill-muted">
                    No sessions for this day.
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </TemplateShell>
  );
}
