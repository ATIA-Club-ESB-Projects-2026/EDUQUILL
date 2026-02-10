"use client";

import TemplateShell from "@/components/eduquill/TemplateShell";
import { getModelOptions } from "@/lib/utils";
import { useSettings } from "@/lib/settings";

export default function SettingsPage() {
  const { settings, updateSettings } = useSettings();
  const modelOptions = getModelOptions(settings.chatProvider);

  return (
    <TemplateShell title="Settings">
      <div className="eduquill-card" style={{ marginBottom: "18px" }}>
        <div className="eduquill-section-title">Settings</div>
        <div className="eduquill-muted">
          Customize your EduQuill experience.
        </div>
      </div>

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
          <div className="eduquill-muted" style={{ marginTop: "8px" }}>
            Hands-free mode records once and stops after the reply plays.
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
    </TemplateShell>
  );
}
