"use client";

import AppShell from "@/components/eduquill/AppShell";
import PageHeader from "@/components/eduquill/PageHeader";
import { getModelOptions } from "@/lib/utils";
import { useSettings } from "@/lib/settings";

export default function SettingsPage() {
  const { settings, updateSettings } = useSettings();
  const modelOptions = getModelOptions(settings.chatProvider);

  return (
    <AppShell>
      <PageHeader
        title="Settings"
        subtitle="Customize your EduQuill experience."
      />

      <div className="eduquill-grid two">
        <div className="eduquill-card">
          <div className="eduquill-section-title">Chat Settings</div>

          <label className="eduquill-form-label" htmlFor="chat-provider">
            LLM Provider
          </label>
          <select
            id="chat-provider"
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
            htmlFor="chat-model"
            style={{ marginTop: "12px" }}
          >
            Model
          </label>
          <select
            id="chat-model"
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

          <label
            className="eduquill-form-label"
            htmlFor="chat-k"
            style={{ marginTop: "12px" }}
          >
            Documents to retrieve: {settings.retrieveK}
          </label>
          <input
            id="chat-k"
            type="range"
            className="form-range"
            min={1}
            max={10}
            value={settings.retrieveK}
            onChange={(event) =>
              updateSettings({ retrieveK: Number(event.target.value) })
            }
          />
          <div className="eduquill-muted" style={{ marginTop: "8px" }}>
            Session ID: {settings.sessionId}
          </div>
        </div>

        <div className="eduquill-card">
          <div className="eduquill-section-title">Voice Assistant</div>
          <div className="form-check form-switch" style={{ marginTop: "12px" }}>
            <input
              className="form-check-input"
              type="checkbox"
              id="emotion-toggle"
              checked={settings.enableEmotion}
              onChange={(event) =>
                updateSettings({ enableEmotion: event.target.checked })
              }
            />
            <label className="form-check-label" htmlFor="emotion-toggle">
              Enable emotion detection
            </label>
          </div>
          <div className="eduquill-muted" style={{ marginTop: "8px" }}>
            When enabled, the voice pipeline analyzes tone and emotion.
          </div>
        </div>
      </div>

      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">Coming Soon</div>
        <div className="eduquill-muted">
          User profiles, notifications, themes, and usage analytics will be
          added in a future release.
        </div>
      </div>
    </AppShell>
  );
}
