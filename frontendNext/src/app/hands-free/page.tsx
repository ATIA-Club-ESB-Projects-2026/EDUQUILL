"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { chatQuery, type ChatSource } from "@/lib/apiClient";
import { useSettings } from "@/lib/settings";
import { generateSessionId, formatDuration } from "@/lib/utils";
import {
  loadVoiceHistory,
  requestHandsFreeStart,
  type VoiceHistoryItem,
} from "@/lib/voiceHistory";

type ThreadMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  origin: "text" | "voice";
  metrics?: Record<string, number>;
  sources?: ChatSource[];
};

type ConversationThread = {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  sessionId: string;
  messages: ThreadMessage[];
};

const THREADS_STORAGE_KEY = "eduquill_hands_free_threads_v1";

function newId(prefix: string) {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `${prefix}-${crypto.randomUUID()}`;
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function preview(text: string, max = 160) {
  if (!text) return "";
  return text.length <= max ? text : `${text.slice(0, max)}...`;
}

function buildTitle(text: string) {
  const cleaned = (text || "").trim().replace(/\s+/g, " ");
  if (!cleaned) return "New conversation";
  const words = cleaned.split(" ").slice(0, 7).join(" ");
  return words.length < cleaned.length ? `${words}...` : words;
}

function createEmptyThread(): ConversationThread {
  const now = new Date().toISOString();
  return {
    id: newId("thread"),
    title: "New conversation",
    createdAt: now,
    updatedAt: now,
    sessionId: generateSessionId(),
    messages: [],
  };
}

function loadThreadsFromStorage(): ConversationThread[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(THREADS_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as ConversationThread[];
    return Array.isArray(parsed) ? parsed : [];
  } catch (_) {
    return [];
  }
}

function saveThreadsToStorage(threads: ConversationThread[]) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(THREADS_STORAGE_KEY, JSON.stringify(threads));
  } catch (_) {
    // ignore storage errors
  }
}

function voiceHistoryToThreads(voiceHistory: VoiceHistoryItem[]): ConversationThread[] {
  return voiceHistory.map((item, index) => {
    const createdAt = item.createdAt || new Date().toISOString();
    const title = (item.title || "").trim() || buildTitle(item.userText || "");
    const threadId = item.id || `voice-${createdAt}-${index}`;

    const userMsg: ThreadMessage = {
      id: `${threadId}-u`,
      role: "user",
      content: item.userText || "",
      createdAt,
      origin: "voice",
      metrics: item.metrics || {},
    };

    const assistantMsg: ThreadMessage = {
      id: `${threadId}-a`,
      role: "assistant",
      content: item.assistantText || "",
      createdAt,
      origin: "voice",
      metrics: item.metrics || {},
    };

    return {
      id: threadId,
      title,
      createdAt,
      updatedAt: createdAt,
      sessionId: generateSessionId(),
      messages: [userMsg, assistantMsg],
    };
  });
}

export default function HandsFreeUsagePage() {
  const router = useRouter();
  const { settings, updateSettings } = useSettings();

  const [threads, setThreads] = useState<ConversationThread[]>([]);
  const [selectedThreadId, setSelectedThreadId] = useState<string>("");
  const [loaded, setLoaded] = useState(false);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [apiKey, setApiKey] = useState("");

  useEffect(() => {
    const storedThreads = loadThreadsFromStorage();
    if (storedThreads.length > 0) {
      storedThreads.sort((a, b) => {
        const ta = new Date(a.updatedAt || 0).getTime();
        const tb = new Date(b.updatedAt || 0).getTime();
        return tb - ta;
      });
      setThreads(storedThreads);
      setSelectedThreadId(storedThreads[0].id);
      setLoaded(true);
      return;
    }

    const voiceHistory = loadVoiceHistory();
    if (voiceHistory.length > 0) {
      const migrated = voiceHistoryToThreads(voiceHistory).sort((a, b) => {
        const ta = new Date(a.updatedAt || 0).getTime();
        const tb = new Date(b.updatedAt || 0).getTime();
        return tb - ta;
      });
      setThreads(migrated);
      setSelectedThreadId(migrated[0]?.id || "");
    }
    setLoaded(true);
  }, []);

  useEffect(() => {
    if (!loaded) return;
    saveThreadsToStorage(threads.slice(0, 50));
  }, [threads, loaded]);

  const selectedThread = useMemo(
    () => threads.find((thread) => thread.id === selectedThreadId) || threads[0],
    [threads, selectedThreadId]
  );

  const createConversation = () => {
    const thread = createEmptyThread();
    setThreads((prev) => [thread, ...prev]);
    setSelectedThreadId(thread.id);
    setInput("");
    setError(null);
  };

  const moveThreadToTop = (
    prev: ConversationThread[],
    threadId: string,
    updater: (thread: ConversationThread) => ConversationThread
  ) => {
    const index = prev.findIndex((thread) => thread.id === threadId);
    if (index < 0) return prev;
    const current = prev[index];
    const updated = updater(current);
    const rest = prev.filter((thread) => thread.id !== threadId);
    return [updated, ...rest];
  };

  const appendMessage = (threadId: string, message: ThreadMessage) => {
    setThreads((prev) =>
      moveThreadToTop(prev, threadId, (thread) => ({
        ...thread,
        title:
          thread.title === "New conversation" && message.role === "user"
            ? buildTitle(message.content)
            : thread.title,
        updatedAt: message.createdAt,
        messages: [...thread.messages, message],
      }))
    );
  };

  const sendMessage = async () => {
    const trimmed = input.trim();
    if (!trimmed || isSending) return;
    setError(null);
    setInput("");
    setIsSending(true);

    let activeThread = selectedThread;
    if (!activeThread) {
      activeThread = createEmptyThread();
      setThreads((prev) => [activeThread as ConversationThread, ...prev]);
      setSelectedThreadId(activeThread.id);
    }

    const userMsg: ThreadMessage = {
      id: newId("msg"),
      role: "user",
      content: trimmed,
      createdAt: new Date().toISOString(),
      origin: "text",
    };
    appendMessage(activeThread.id, userMsg);

    try {
      const response = await chatQuery({
        query: trimmed,
        session_id: activeThread.sessionId,
        k: settings.retrieveK,
        model: settings.chatModel,
        provider_type: settings.chatProvider,
        api_key: settings.chatProvider === "groq" ? apiKey : null,
        include_sources: true,
      });

      const assistantMsg: ThreadMessage = {
        id: newId("msg"),
        role: "assistant",
        content: response.answer || "",
        createdAt: new Date().toISOString(),
        origin: "text",
        sources: response.sources || [],
      };
      appendMessage(activeThread.id, assistantMsg);
    } catch (err) {
      const details =
        typeof err === "object" && err && "details" in err
          ? (err as { details?: string }).details
          : "Unable to reach the backend.";
      setError(details || "Unable to reach the backend.");
      const assistantMsg: ThreadMessage = {
        id: newId("msg"),
        role: "assistant",
        content: "Sorry, I could not generate a response.",
        createdAt: new Date().toISOString(),
        origin: "text",
      };
      appendMessage(activeThread.id, assistantMsg);
    } finally {
      setIsSending(false);
    }
  };

  const activateAssistant = () => {
    const thread = selectedThread || createEmptyThread();
    if (!selectedThread) {
      setThreads((prev) => [thread, ...prev]);
      setSelectedThreadId(thread.id);
    }
    updateSettings({
      voiceMode: "Local (Hands-Free)",
      sessionId: thread.sessionId,
    });
    requestHandsFreeStart();
    router.push("/voice");
  };

  const latestMetrics = selectedThread?.messages
    .slice()
    .reverse()
    .find((message) => message.metrics)?.metrics;

  return (
    <TemplateShell title="Hands-Free Usage">
      <div className="hf-layout">
        <aside className="hf-sidebar eduquill-card">
          <div className="eduquill-section-title">Conversations</div>
          <div className="eduquill-action-row" style={{ marginBottom: "12px" }}>
            <button className="btn btn-primary" onClick={createConversation}>
              New Chat
            </button>
            <button className="btn btn-outline-secondary" onClick={activateAssistant}>
              Activate Assistant
            </button>
          </div>
          <div className="eduquill-muted" style={{ marginBottom: "10px" }}>
            Mode: {settings.voiceMode}
          </div>

          <div className="hf-list">
            {threads.length === 0 ? (
              <div className="eduquill-empty">No conversations yet.</div>
            ) : (
              threads.map((thread) => {
                const lastMessage = thread.messages[thread.messages.length - 1];
                return (
                  <button
                    key={thread.id}
                    type="button"
                    className={`hf-item ${selectedThread?.id === thread.id ? "active" : ""}`}
                    onClick={() => setSelectedThreadId(thread.id)}
                  >
                    <div className="hf-item-title">{thread.title}</div>
                    <div className="hf-item-time">
                      {new Date(thread.updatedAt).toLocaleString()}
                    </div>
                    <div className="hf-item-preview">
                      {preview(lastMessage?.content || "", 90)}
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </aside>

        <section className="hf-main eduquill-card">
          {!selectedThread ? (
            <div className="eduquill-empty">
              Create a chat from the sidebar to start messaging.
            </div>
          ) : (
            <>
              <div className="hf-main-header">
                <div>
                  <div className="eduquill-section-title">{selectedThread.title}</div>
                  <div className="eduquill-muted">
                    Session: {selectedThread.sessionId}
                  </div>
                </div>
              </div>

              <div className="hf-message-list">
                {selectedThread.messages.length === 0 ? (
                  <div className="eduquill-empty">
                    Send a message to start this conversation.
                  </div>
                ) : (
                  selectedThread.messages.map((message) => (
                    <div key={message.id} className={`hf-message ${message.role}`}>
                      <div className="hf-role">
                        {message.role === "user" ? "You" : "EduQuill"}
                      </div>
                      <div>{message.content}</div>
                      {message.role === "assistant" && message.sources?.length ? (
                        <details style={{ marginTop: "8px" }}>
                          <summary>Sources</summary>
                          <div style={{ marginTop: "6px" }}>
                            {message.sources.map((source, index) => (
                              <div key={`${source.doc_id}-${index}`} className="eduquill-muted">
                                {index + 1}. {source.title || "Unknown"} ({source.score.toFixed(3)})
                              </div>
                            ))}
                          </div>
                        </details>
                      ) : null}
                    </div>
                  ))
                )}
              </div>

              {latestMetrics ? (
                <div className="eduquill-grid three" style={{ marginBottom: "12px" }}>
                  <div className="eduquill-pill">ASR: {formatDuration(latestMetrics.asr)}</div>
                  <div className="eduquill-pill">RAG: {formatDuration(latestMetrics.rag)}</div>
                  <div className="eduquill-pill">TTS: {formatDuration(latestMetrics.tts)}</div>
                  <div className="eduquill-pill">
                    Total: {formatDuration(latestMetrics.total_conversation)}
                  </div>
                </div>
              ) : null}

              <div className="hf-input-wrap">
                {settings.chatProvider === "groq" ? (
                  <input
                    className="eduquill-form-control"
                    type="password"
                    value={apiKey}
                    onChange={(event) => setApiKey(event.target.value)}
                    placeholder="Groq API key (for this page)"
                    style={{ marginBottom: "8px" }}
                  />
                ) : null}
                <textarea
                  className="eduquill-form-control"
                  rows={3}
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      void sendMessage();
                    }
                  }}
                  placeholder="Type your message..."
                />
                <div className="eduquill-action-row" style={{ marginTop: "10px" }}>
                  <button
                    className="btn btn-primary"
                    onClick={() => void sendMessage()}
                    disabled={isSending || input.trim().length === 0}
                  >
                    {isSending ? "Sending..." : "Send"}
                  </button>
                  <button className="btn btn-outline-secondary" onClick={activateAssistant}>
                    Start Voice on This Chat
                  </button>
                  {error ? <span className="text-danger">{error}</span> : null}
                </div>
              </div>
            </>
          )}
        </section>
      </div>

      <style jsx>{`
        .hf-layout {
          display: grid;
          grid-template-columns: 320px 1fr;
          gap: 16px;
          min-height: 74vh;
        }

        .hf-sidebar {
          display: flex;
          flex-direction: column;
          min-height: 74vh;
        }

        .hf-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
          overflow: auto;
          padding-right: 4px;
        }

        .hf-item {
          text-align: left;
          border: 1px solid #dadde5;
          border-radius: 10px;
          padding: 10px;
          background: #ffffff;
          color: #21243a;
          transition: all 0.15s ease;
        }

        .hf-item:hover {
          border-color: #b7c1ff;
          background: #f7f9ff;
        }

        .hf-item.active {
          border-color: #4a62ff;
          background: #eef1ff;
        }

        .hf-item-title {
          font-weight: 600;
          margin-bottom: 4px;
        }

        .hf-item-time {
          color: #647087;
          font-size: 12px;
          margin-bottom: 4px;
        }

        .hf-item-preview {
          color: #4b5670;
          font-size: 13px;
          line-height: 1.3;
        }

        .hf-main {
          min-height: 74vh;
          display: flex;
          flex-direction: column;
        }

        .hf-main-header {
          margin-bottom: 10px;
        }

        .hf-message-list {
          flex: 1;
          overflow: auto;
          margin-bottom: 12px;
          padding-right: 2px;
        }

        .hf-message {
          border: 1px solid #dfe3ec;
          border-radius: 12px;
          padding: 12px;
          margin-bottom: 10px;
          line-height: 1.45;
        }

        .hf-message.user {
          background: #f6f8fc;
        }

        .hf-message.assistant {
          background: #ffffff;
        }

        .hf-role {
          font-weight: 700;
          margin-bottom: 6px;
        }

        .hf-input-wrap {
          border-top: 1px solid #e6e9f0;
          padding-top: 10px;
        }

        @media (max-width: 992px) {
          .hf-layout {
            grid-template-columns: 1fr;
          }

          .hf-sidebar,
          .hf-main {
            min-height: unset;
          }
        }
      `}</style>
    </TemplateShell>
  );
}
