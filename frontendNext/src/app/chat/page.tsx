"use client";

import { useEffect, useMemo, useState } from "react";
import useSWR from "swr";
import TemplateShell from "@/components/eduquill/TemplateShell";
import {
  chatQuery,
  clearChatHistory,
  healthCheck,
} from "@/lib/apiClient";
import { getModelOptions, scopedSessionId } from "@/lib/utils";
import { useSettings } from "@/lib/settings";

type ChatSource = {
  doc_id: string;
  title?: string;
  chunk_index?: number;
  text?: string;
  score: number;
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
};

export default function ChatPage() {
  const { settings, updateSettings } = useSettings();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [showSettings, setShowSettings] = useState(false);

  const { data: backendHealthy } = useSWR("health-check", healthCheck, {
    refreshInterval: 10000,
  });

  const isBackendHealthy = backendHealthy === true;

  const modelOptions = useMemo(
    () => getModelOptions(settings.chatProvider),
    [settings.chatProvider]
  );

  useEffect(() => {
    if (!modelOptions.some(model => model.value === settings.chatModel)) {
      updateSettings({ chatModel: modelOptions[0]?.value });
    }
  }, [modelOptions, settings.chatModel, updateSettings]);

  const handleSend = async () => {
    const trimmed = input.trim();
    if (!trimmed || isSending) return;
    setError(null);

    const userMessage: ChatMessage = { role: "user", content: trimmed };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsSending(true);

    try {
      const response = await chatQuery({
        query: trimmed,
        session_id: scopedSessionId(settings.sessionId, "chat"),
        k: settings.retrieveK,
        model: settings.chatModel,
        provider_type: settings.chatProvider,
        api_key: settings.chatProvider === "groq" ? apiKey : null,
        include_sources: true,
      });

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: response.answer,
          sources: response.sources || [],
        },
      ]);
    } catch (err) {
      const message =
        typeof err === "object" && err && "details" in err
          ? (err as { details?: string }).details
          : "Unable to reach the backend.";
      setError(message || "Unable to reach the backend.");
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Sorry, I could not generate a response.",
        },
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const handleClear = async () => {
    setMessages([]);
    try {
      await clearChatHistory(scopedSessionId(settings.sessionId, "chat"));
    } catch (_) {
      // ignore clearing errors
    }
  };

  return (
    <TemplateShell title="AI Tutor">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">💬 AI Tutor</h1>
          <p className="eduquill-muted">
            Ask questions about your uploaded course materials. Get context-aware
            explanations powered by RAG.
          </p>
        </div>
        <div className="eduquill-action-row">
          <button
            className="btn btn-outline-secondary"
            onClick={() => setShowSettings(!showSettings)}
          >
            ⚙️ {showSettings ? "Hide" : "Show"} Settings
          </button>
          <button className="btn btn-outline-secondary" onClick={handleClear}>
            🗑️ Clear Chat
          </button>
          <div
            className={`eduquill-pill ${
              isBackendHealthy ? "success" : isBackendHealthy === false ? "error" : ""
            }`}
          >
            {isBackendHealthy ? "● Connected" : isBackendHealthy === false ? "● Offline" : "Checking..."}
          </div>
        </div>
      </div>

      {/* Settings Panel */}
      {showSettings && (
        <div className="eduquill-card eduquill-settings-panel">
          <div className="eduquill-grid three">
            <div>
              <label className="eduquill-form-label" htmlFor="provider-select">
                LLM Provider
              </label>
              <select
                id="provider-select"
                className="eduquill-form-control"
                value={settings.chatProvider}
                onChange={(event) =>
                  updateSettings({
                    chatProvider: event.target.value as "ollama" | "groq",
                  })
                }
              >
                <option value="ollama">Ollama (Local)</option>
                <option value="groq">Groq (Cloud)</option>
              </select>
            </div>
            <div>
              <label className="eduquill-form-label" htmlFor="model-select">
                Model
              </label>
              <select
                id="model-select"
                className="eduquill-form-control"
                value={settings.chatModel}
                onChange={(event) => updateSettings({ chatModel: event.target.value })}
              >
                {modelOptions.map((model) => (
                  <option key={model.value} value={model.value}>
                    {model.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="eduquill-form-label" htmlFor="retrieve-k">
                Documents to retrieve: {settings.retrieveK}
              </label>
              <input
                id="retrieve-k"
                type="range"
                className="form-range"
                min={1}
                max={10}
                value={settings.retrieveK}
                onChange={(event) =>
                  updateSettings({ retrieveK: Number(event.target.value) })
                }
              />
            </div>
          </div>
          {settings.chatProvider === "groq" && (
            <div style={{ marginTop: "12px", maxWidth: "400px" }}>
              <label className="eduquill-form-label" htmlFor="groq-key">
                Groq API Key
              </label>
              <input
                id="groq-key"
                className="eduquill-form-control"
                type="password"
                value={apiKey}
                onChange={(event) => setApiKey(event.target.value)}
                placeholder="Enter your Groq API key"
              />
            </div>
          )}
        </div>
      )}

      {/* Chat Area */}
      <div className="eduquill-card eduquill-chat-main">
        {messages.length === 0 ? (
          <div className="eduquill-chat-empty">
            <div className="eduquill-chat-empty-icon">💬</div>
            <h3>Start a Conversation</h3>
            <p className="eduquill-muted">
              Ask questions about your uploaded documents. EduQuill uses RAG to
              provide accurate, context-aware answers from your course materials.
            </p>
            <div className="eduquill-chat-suggestions">
              <button
                className="eduquill-suggestion-chip"
                onClick={() => setInput("Summarize the key concepts from my documents")}
              >
                📋 Summarize key concepts
              </button>
              <button
                className="eduquill-suggestion-chip"
                onClick={() => setInput("Explain the main topics covered in the materials")}
              >
                📖 Explain main topics
              </button>
              <button
                className="eduquill-suggestion-chip"
                onClick={() => setInput("What are the most important takeaways?")}
              >
                🎯 Key takeaways
              </button>
            </div>
          </div>
        ) : (
          <div className="eduquill-chat-window">
            {messages.map((message, index) => (
              <div
                key={`${message.role}-${index}`}
                className={`eduquill-chat-bubble ${message.role}`}
              >
                <div className="eduquill-chat-bubble-header">
                  <span className="eduquill-chat-role-icon">
                    {message.role === "user" ? "👤" : "🤖"}
                  </span>
                  <strong>
                    {message.role === "user" ? "You" : "EduQuill AI"}
                  </strong>
                </div>
                <div className="eduquill-chat-bubble-content">
                  {message.content}
                </div>

                {message.role === "assistant" && message.sources?.length ? (
                  <details className="eduquill-sources">
                    <summary>
                      📚 {message.sources.length} Source{message.sources.length > 1 ? "s" : ""} Referenced
                    </summary>
                    <div className="eduquill-sources-list">
                      {message.sources.map((source, idx) => (
                        <div
                          key={`${source.doc_id}-${idx}`}
                          className="eduquill-source-item"
                        >
                          <div className="eduquill-source-title">
                            📄 {source.title || "Unknown Document"}
                          </div>
                          <div className="eduquill-muted">
                            {source.text?.slice(0, 200) || ""}...
                          </div>
                          <div className="eduquill-pill" style={{ marginTop: "6px" }}>
                            Relevance: {(source.score * 100).toFixed(1)}%
                          </div>
                        </div>
                      ))}
                    </div>
                  </details>
                ) : null}
              </div>
            ))}
            {isSending && (
              <div className="eduquill-chat-bubble assistant">
                <div className="eduquill-chat-bubble-header">
                  <span className="eduquill-chat-role-icon">🤖</span>
                  <strong>EduQuill AI</strong>
                </div>
                <div className="eduquill-typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Input Area */}
        <div className="eduquill-chat-input-area">
          <textarea
            className="eduquill-chat-input"
            rows={2}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                handleSend();
              }
            }}
            placeholder="Ask a question about your course materials..."
          />
          <button
            className="btn btn-primary eduquill-send-btn"
            onClick={handleSend}
            disabled={isSending || input.trim().length === 0}
          >
            {isSending ? "⏳" : "➤"} Send
          </button>
          {error && <span className="text-danger" style={{ fontSize: "0.85rem" }}>{error}</span>}
        </div>
      </div>
    </TemplateShell>
  );
}
