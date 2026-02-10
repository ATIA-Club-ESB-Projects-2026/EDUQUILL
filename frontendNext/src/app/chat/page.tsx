"use client";

import { useEffect, useMemo, useState } from "react";
import useSWR from "swr";
import LoadingState from "@/components/eduquill/LoadingState";
import TemplateShell from "@/components/eduquill/TemplateShell";
import {
  chatQuery,
  clearChatHistory,
  healthCheck,
  type ChatSource,
} from "@/lib/apiClient";
import { getModelOptions } from "@/lib/utils";
import { useSettings } from "@/lib/settings";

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

  const { data: backendHealthy } = useSWR("health-check", healthCheck, {
    refreshInterval: 10000,
  });

  const modelOptions = useMemo(
    () => getModelOptions(settings.chatProvider),
    [settings.chatProvider]
  );

  useEffect(() => {
    if (!modelOptions.includes(settings.chatModel)) {
      updateSettings({ chatModel: modelOptions[0] });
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
        session_id: settings.sessionId,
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
      await clearChatHistory(settings.sessionId);
    } catch (_) {
      // ignore clearing errors
    }
  };

  return (
    <TemplateShell title="Chat">
      <div className="eduquill-card" style={{ marginBottom: "18px" }}>
        <div className="eduquill-section-title">EduQuill AI Chat</div>
        <div className="eduquill-muted">
          Ask questions about your uploaded course materials.
        </div>
        <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
          <button className="btn btn-outline-secondary" onClick={handleClear}>
            Clear chat
          </button>
        </div>
      </div>

      <div className="eduquill-grid two">
        <div className="eduquill-card">
          {messages.length === 0 ? (
            <div className="eduquill-empty">
              Start a conversation by asking about your documents.
            </div>
          ) : (
            <div className="eduquill-chat-window">
              {messages.map((message, index) => (
                <div
                  key={`${message.role}-${index}`}
                  className={`eduquill-chat-bubble ${message.role}`}
                >
                  <strong style={{ textTransform: "capitalize" }}>
                    {message.role}
                  </strong>
                  <div style={{ marginTop: "6px" }}>{message.content}</div>

                  {message.role === "assistant" && message.sources?.length ? (
                    <details style={{ marginTop: "10px" }}>
                      <summary>Sources</summary>
                      <div style={{ marginTop: "8px" }}>
                        {message.sources.map((source, idx) => (
                          <div
                            key={`${source.doc_id}-${idx}`}
                            className="eduquill-card"
                            style={{ marginBottom: "10px" }}
                          >
                            <div>
                              <strong>Source {idx + 1}:</strong>{" "}
                              {source.title || "Unknown"}
                            </div>
                            <div className="eduquill-muted" style={{ marginTop: "6px" }}>
                              {source.text?.slice(0, 200) || ""}...
                            </div>
                            <div className="eduquill-muted" style={{ marginTop: "6px" }}>
                              Score: {source.score.toFixed(4)}
                            </div>
                          </div>
                        ))}
                      </div>
                    </details>
                  ) : null}
                </div>
              ))}
            </div>
          )}

          <div style={{ marginTop: "18px" }}>
            <label className="eduquill-form-label" htmlFor="chat-input">
              Message
            </label>
            <textarea
              id="chat-input"
              className="eduquill-form-control"
              rows={3}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  handleSend();
                }
              }}
              placeholder="Ask a question about your documents"
            />
            <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
              <button
                className="btn btn-primary"
                onClick={handleSend}
                disabled={isSending || input.trim().length === 0}
              >
                {isSending ? "Sending..." : "Send"}
              </button>
              {error ? <span className="text-danger">{error}</span> : null}
            </div>
          </div>
        </div>

        <div>
          <div className="eduquill-card" style={{ marginBottom: "18px" }}>
            <div className="eduquill-section-title">Chat Settings</div>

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
              <option value="ollama">Ollama</option>
              <option value="groq">Groq</option>
            </select>

            <label
              className="eduquill-form-label"
              htmlFor="model-select"
              style={{ marginTop: "12px" }}
            >
              Model
            </label>
            <select
              id="model-select"
              className="eduquill-form-control"
              value={settings.chatModel}
              onChange={(event) => updateSettings({ chatModel: event.target.value })}
            >
              {modelOptions.map((model) => (
                <option key={model} value={model}>
                  {model}
                </option>
              ))}
            </select>

            {settings.chatProvider === "groq" ? (
              <div style={{ marginTop: "12px" }}>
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
                <div className="eduquill-muted" style={{ marginTop: "6px" }}>
                  The key stays in this browser session only.
                </div>
              </div>
            ) : null}

            <label
              className="eduquill-form-label"
              htmlFor="retrieve-k"
              style={{ marginTop: "12px" }}
            >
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

          {backendHealthy === undefined ? (
            <LoadingState label="Checking backend health" />
          ) : backendHealthy ? (
            <div className="eduquill-card">
              <div className="eduquill-section-title">Backend Status</div>
              <div className="eduquill-pill success">Healthy</div>
              <div className="eduquill-muted" style={{ marginTop: "8px" }}>
                If this shows offline, run: uvicorn backend.main:app --reload
              </div>
            </div>
          ) : (
            <div className="eduquill-card">
              <div className="eduquill-section-title">Backend Status</div>
              <div className="eduquill-pill error">Offline</div>
              <div className="eduquill-muted" style={{ marginTop: "8px" }}>
                Start the backend with: uvicorn backend.main:app --reload
              </div>
            </div>
          )}
        </div>
      </div>
    </TemplateShell>
  );
}
