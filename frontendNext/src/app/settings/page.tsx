"use client";

import TemplateShell from "@/components/eduquill/TemplateShell";
import { getModelOptions } from "@/lib/utils";
import { useSettings } from "@/lib/settings";

export default function SettingsPage() {
  const { settings, updateSettings } = useSettings();
  const modelOptions = getModelOptions(settings.chatProvider);

  return (
    <TemplateShell title="Settings">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">⚙️ Settings</h1>
          <p className="eduquill-muted">
            Customize your EduQuill Lite experience. Configure AI models, voice
            preferences, and accessibility options.
          </p>
        </div>
      </div>

      <div className="eduquill-grid two">
        {/* Chat Settings */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">💬 Chat / AI Tutor</div>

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
            <option value="ollama">Ollama (Local)</option>
            <option value="groq">Groq (Cloud)</option>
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
              <option key={model.value} value={model.value}>
                {model.label}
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
            Session ID: <code>{settings.sessionId || "…"}</code>
          </div>
        </div>

        {/* Voice Settings */}
        <div className="eduquill-card">
          <div className="eduquill-section-title">🎤 Voice Assistant</div>

          <label className="eduquill-form-label" htmlFor="voice-mode">
            Voice Mode
          </label>
          <select
            id="voice-mode"
            className="eduquill-form-control"
            value={settings.voiceMode}
            onChange={(event) =>
              updateSettings({
                voiceMode: event.target.value as "Browser (Standard)" | "Local (Hands-Free)",
              })
            }
          >
            <option value="Browser (Standard)">Browser (Standard)</option>
            <option value="Local (Hands-Free)">Local (Hands-Free)</option>
          </select>

          <label
            className="eduquill-form-label"
            htmlFor="tts-provider-settings"
            style={{ marginTop: "12px" }}
          >
            TTS Provider
          </label>
          <select
            id="tts-provider-settings"
            className="eduquill-form-control"
            value={settings.ttsProvider}
            onChange={(event) =>
              updateSettings({
                ttsProvider: event.target.value as "ElevenLabs (Premium)" | "gTTS (Basic)",
              })
            }
          >
            <option value="ElevenLabs (Premium)">ElevenLabs (Premium)</option>
            <option value="gTTS (Basic)">gTTS (Basic)</option>
          </select>

          <div className="eduquill-muted" style={{ marginTop: "12px" }}>
            Hands-free mode records your voice and automatically stops after
            detecting silence. The AI response plays back, then the session ends.
          </div>
        </div>
      </div>

      {/* Accessibility */}
      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">♿ Accessibility</div>
        <div className="eduquill-grid three">
          <div>
            <strong>Text-to-Speech</strong>
            <p className="eduquill-muted">
              AI responses can be read aloud via ElevenLabs or gTTS. Configure
              in Voice settings above.
            </p>
          </div>
          <div>
            <strong>Speech-to-Text</strong>
            <p className="eduquill-muted">
              Use the Voice Assistant for spoken questions. Whisper ASR transcribes
              your speech automatically.
            </p>
          </div>
          <div>
            <strong>Keyboard Navigation</strong>
            <p className="eduquill-muted">
              All interactive elements are accessible via keyboard. Use Tab to
              navigate and Enter to activate.
            </p>
          </div>
        </div>
      </div>

      {/* About */}
      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">ℹ️ About EduQuill Lite</div>
        <div className="eduquill-muted">
          EduQuill Lite is an agentic AI-powered web platform for tutoring, quiz
          generation, and grading. It leverages LLMs, RAG, NLP-based grading,
          and multimodal accessibility to empower students and lighten teachers&apos;
          workloads.
        </div>
        <div className="eduquill-grid three" style={{ marginTop: "16px" }}>
          <div className="eduquill-pill">Version: 1.0.0-beta</div>
          <div className="eduquill-pill">Backend: FastAPI</div>
          <div className="eduquill-pill">Frontend: Next.js</div>
        </div>
      </div>
    </TemplateShell>
  );
}
