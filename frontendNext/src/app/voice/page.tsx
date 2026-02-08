"use client";

import { useMemo, useState } from "react";
import AppShell from "@/components/eduquill/AppShell";
import PageHeader from "@/components/eduquill/PageHeader";
import Notice from "@/components/eduquill/Notice";
import { voiceConverse } from "@/lib/apiClient";
import { base64ToBlob, formatDuration } from "@/lib/utils";
import { useAudioRecorder } from "@/lib/useAudioRecorder";
import { useSettings } from "@/lib/settings";

type VoiceEntry = {
  userText: string;
  assistantText: string;
  metrics: Record<string, number>;
  paralinguistics: Record<string, any>;
  audioUrl?: string;
};

const VOICE_OPTIONS = [
  "Elli",
  "Rachel",
  "Adam",
  "Antoni",
  "Bella",
  "Josh",
  "Arnold",
  "Sam",
];

export default function VoicePage() {
  const { settings, updateSettings } = useSettings();
  const recorder = useAudioRecorder();
  const [history, setHistory] = useState<VoiceEntry[]>([]);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  const ttsProvider = useMemo(
    () => (settings.ttsProvider === "ElevenLabs (Premium)" ? "elevenlabs" : "gtts"),
    [settings.ttsProvider]
  );

  const handleConverse = async (file: File) => {
    setProcessing(true);
    setError(null);
    try {
      const response = await voiceConverse({
        file,
        session_id: settings.sessionId,
        enable_emotion: settings.enableEmotion,
        tts_provider: ttsProvider,
        voice_id: settings.ttsVoice,
      });

      if (response.error) {
        setError(response.error);
        return;
      }

      const audioUrl = response.audio_base64
        ? URL.createObjectURL(base64ToBlob(response.audio_base64, "audio/mpeg"))
        : undefined;

      const entry: VoiceEntry = {
        userText: response.user_text || "",
        assistantText: response.assistant_text || "",
        metrics: response.metrics || {},
        paralinguistics: response.paralinguistics || {},
        audioUrl,
      };

      setHistory((prev) => [entry, ...prev]);
    } catch (err) {
      const message =
        typeof err === "object" && err && "details" in err
          ? (err as { details?: string }).details
          : "Voice request failed.";
      setError(message || "Voice request failed.");
    } finally {
      setProcessing(false);
    }
  };

  const handleProcessRecording = async () => {
    if (!recorder.audioBlob) return;
    const mimeType = recorder.audioBlob.type || "audio/webm";
    const extension = mimeType.includes("wav")
      ? "wav"
      : mimeType.includes("webm")
      ? "webm"
      : "audio";
    const file = new File([recorder.audioBlob], `recording.${extension}`, {
      type: mimeType,
    });
    await handleConverse(file);
    recorder.reset();
  };

  const latest = history[0];
  const metrics = latest?.metrics || {};
  const emotion = latest?.paralinguistics?.emotion || {};

  return (
    <AppShell>
      <PageHeader
        title="Voice Assistant"
        subtitle="Speak or upload audio to converse with EduQuill."
      />

      <div className="eduquill-grid two">
        <div>
          <div className="eduquill-card">
            <div className="eduquill-section-title">Mode</div>
            <select
              className="eduquill-form-control"
              value={settings.voiceMode}
              onChange={(event) =>
                updateSettings({
                  voiceMode: event.target.value as
                    | "Browser (Standard)"
                    | "Local (Hands-Free)",
                })
              }
            >
              <option value="Browser (Standard)">Browser (Standard)</option>
              <option value="Local (Hands-Free)">Local (Hands-Free)</option>
            </select>
            {settings.voiceMode === "Local (Hands-Free)" ? (
              <div style={{ marginTop: "10px" }}>
                <Notice
                  title="Local mode note"
                  body="Local hands-free mode is not available in the browser. Use Browser mode or upload audio files."
                  variant="warning"
                />
              </div>
            ) : null}
          </div>

          <div className="eduquill-card" style={{ marginTop: "18px" }}>
            <div className="eduquill-section-title">Text-to-Speech</div>
            <label className="eduquill-form-label" htmlFor="tts-provider">
              TTS Provider
            </label>
            <select
              id="tts-provider"
              className="eduquill-form-control"
              value={settings.ttsProvider}
              onChange={(event) =>
                updateSettings({
                  ttsProvider: event.target.value as
                    | "ElevenLabs (Premium)"
                    | "gTTS (Basic)",
                })
              }
            >
              <option value="ElevenLabs (Premium)">ElevenLabs (Premium)</option>
              <option value="gTTS (Basic)">gTTS (Basic)</option>
            </select>

            {settings.ttsProvider === "ElevenLabs (Premium)" ? (
              <div style={{ marginTop: "12px" }}>
                <label className="eduquill-form-label" htmlFor="tts-voice">
                  Voice
                </label>
                <select
                  id="tts-voice"
                  className="eduquill-form-control"
                  value={settings.ttsVoice}
                  onChange={(event) => updateSettings({ ttsVoice: event.target.value })}
                >
                  {VOICE_OPTIONS.map((voice) => (
                    <option key={voice} value={voice}>
                      {voice}
                    </option>
                  ))}
                </select>
              </div>
            ) : null}
          </div>

          <div className="eduquill-card" style={{ marginTop: "18px" }}>
            <div className="eduquill-section-title">Record (Browser Mode)</div>
            {recorder.error ? (
              <div className="text-danger" style={{ marginBottom: "8px" }}>
                {recorder.error}
              </div>
            ) : null}
            <div className="eduquill-action-row">
              <button
                className="btn btn-primary"
                onClick={recorder.recording ? recorder.stop : recorder.start}
                disabled={processing}
              >
                {recorder.recording ? "Stop recording" : "Start recording"}
              </button>
              <button
                className="btn btn-outline-secondary"
                onClick={handleProcessRecording}
                disabled={!recorder.audioBlob || processing}
              >
                {processing ? "Processing..." : "Process recording"}
              </button>
            </div>
            {recorder.audioBlob ? (
              <div className="eduquill-muted" style={{ marginTop: "8px" }}>
                Recording ready. Click "Process recording" to send it.
              </div>
            ) : null}
          </div>

          <div className="eduquill-card" style={{ marginTop: "18px" }}>
            <div className="eduquill-section-title">Upload Audio</div>
            <input
              className="eduquill-form-control"
              type="file"
              accept="audio/*"
              onChange={(event) => setUploadFile(event.target.files?.[0] || null)}
            />
            <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
              <button
                className="btn btn-outline-primary"
                onClick={() => uploadFile && handleConverse(uploadFile)}
                disabled={!uploadFile || processing}
              >
                {processing ? "Processing..." : "Process upload"}
              </button>
            </div>
            {error ? (
              <div className="text-danger" style={{ marginTop: "8px" }}>
                {error}
              </div>
            ) : null}
          </div>
        </div>

        <div className="eduquill-card">
          <div className="eduquill-section-title">Conversation</div>
          {!latest ? (
            <div className="eduquill-empty">Start speaking to begin.</div>
          ) : (
            <div>
              <div>
                <strong>You:</strong> {latest.userText}
              </div>
              <div style={{ marginTop: "8px" }}>
                <strong>EduQuill:</strong> {latest.assistantText}
              </div>
              {latest.audioUrl ? (
                <audio
                  style={{ marginTop: "10px", width: "100%" }}
                  controls
                  src={latest.audioUrl}
                />
              ) : null}

              <div className="eduquill-card" style={{ marginTop: "14px" }}>
                <div className="eduquill-section-title">Performance Metrics</div>
                <div className="eduquill-grid three">
                  <div className="eduquill-pill">
                    ASR: {formatDuration(metrics.asr)}
                  </div>
                  <div className="eduquill-pill">
                    Emotion: {formatDuration(metrics.emotion)}
                  </div>
                  <div className="eduquill-pill">
                    TTS: {formatDuration(metrics.tts)}
                  </div>
                  <div className="eduquill-pill">
                    RAG: {formatDuration(metrics.rag)}
                  </div>
                  <div className="eduquill-pill">
                    Total: {formatDuration(metrics.total_conversation)}
                  </div>
                </div>
              </div>

              <div className="eduquill-card" style={{ marginTop: "14px" }}>
                <div className="eduquill-section-title">Emotion Analysis</div>
                {emotion?.label && emotion.label !== "None" ? (
                  <div className="eduquill-pill">
                    {String(emotion.label).toUpperCase()} ({
                      Math.round((emotion.confidence || 0) * 100)
                    }%)
                  </div>
                ) : (
                  <div className="eduquill-muted">No emotion detected.</div>
                )}
              </div>

              {history.length > 1 ? (
                <div className="eduquill-card" style={{ marginTop: "14px" }}>
                  <div className="eduquill-section-title">History</div>
                  {history.slice(1).map((item, index) => (
                    <div key={`history-${index}`} style={{ marginBottom: "10px" }}>
                      <div className="eduquill-muted">
                        You: {item.userText.slice(0, 50)}
                      </div>
                      <div className="eduquill-muted">
                        AI: {item.assistantText.slice(0, 50)}
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
