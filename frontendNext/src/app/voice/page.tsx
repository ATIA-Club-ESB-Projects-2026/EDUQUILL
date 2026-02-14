"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import TemplateShell from "@/components/eduquill/TemplateShell";
import { voiceConverse } from "@/lib/apiClient";
import { base64ToBlob, formatDuration, scopedSessionId } from "@/lib/utils";
import { useAudioRecorder } from "@/lib/useAudioRecorder";
import { useSettings } from "@/lib/settings";
import {
  consumeHandsFreeStartRequest,
  loadVoiceHistory,
  saveVoiceHistory,
  type VoiceHistoryItem,
} from "@/lib/voiceHistory";

type VoiceEntry = {
  id: string;
  title: string;
  userText: string;
  assistantText: string;
  metrics: Record<string, number>;
  paralinguistics: Record<string, any>;
  createdAt: string;
  audioUrl?: string;
};

type HandsFreeStatus = "idle" | "listening" | "processing";

type ConverseOptions = {
  autoPlay?: boolean;
  onPlaybackEnd?: () => void;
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

function buildConversationTitle(text: string) {
  const cleaned = (text || "").trim().replace(/\s+/g, " ");
  if (!cleaned) return "Untitled conversation";
  const words = cleaned.split(" ").slice(0, 7).join(" ");
  return words.length < cleaned.length ? `${words}...` : words;
}

export default function VoicePage() {
  const { settings, updateSettings } = useSettings();
  const recorder = useAudioRecorder();
  const [history, setHistory] = useState<VoiceEntry[]>([]);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  const [handsFreeActive, setHandsFreeActive] = useState(false);
  const [handsFreeStatus, setHandsFreeStatus] = useState<HandsFreeStatus>("idle");
  const handsFreeActiveRef = useRef(false);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const rafRef = useRef<number | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const lastSoundTimeRef = useRef<number>(0);
  const startTimeRef = useRef<number>(0);
  const abortRef = useRef(false);

  useEffect(() => {
    handsFreeActiveRef.current = handsFreeActive;
  }, [handsFreeActive]);

  useEffect(() => {
    const persisted = loadVoiceHistory();
    if (!persisted.length) return;
    setHistory(
      persisted.map((item, index) => ({
        id: item.id || `history-${index}-${item.createdAt || "unknown"}`,
        title: item.title || buildConversationTitle(item.userText || ""),
        ...item,
        audioUrl: undefined,
      }))
    );
  }, []);

  const ttsProvider = useMemo(
    () => (settings.ttsProvider === "ElevenLabs (Premium)" ? "elevenlabs" : "gtts"),
    [settings.ttsProvider]
  );

  const cleanupHandsFreeMedia = () => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }

    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }

    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => null);
      audioContextRef.current = null;
    }

    analyserRef.current = null;
    mediaRecorderRef.current = null;
    chunksRef.current = [];
  };

  const handleConverse = async (file: File, options: ConverseOptions = {}) => {
    setProcessing(true);
    setError(null);
    try {
      const response = await voiceConverse({
        file,
        session_id: scopedSessionId(settings.sessionId, "voice"),
        tts_provider: ttsProvider,
        voice_id: settings.ttsVoice,
      });

      if (response.error) {
        setError(response.error);
        return undefined;
      }

      const audioUrl = response.audio_base64
        ? URL.createObjectURL(base64ToBlob(response.audio_base64, "audio/mpeg"))
        : undefined;

      const entry: VoiceEntry = {
        id:
          typeof crypto !== "undefined" && "randomUUID" in crypto
            ? crypto.randomUUID()
            : `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        title: buildConversationTitle(response.user_text || ""),
        userText: response.user_text || "",
        assistantText: response.assistant_text || "",
        metrics: response.metrics || {},
        paralinguistics: response.paralinguistics || {},
        createdAt: new Date().toISOString(),
        audioUrl,
      };

      setHistory((prev) => {
        const next = [entry, ...prev];
        const persisted: VoiceHistoryItem[] = next.slice(0, 30).map((item) => ({
          id: item.id,
          title: item.title,
          userText: item.userText,
          assistantText: item.assistantText,
          metrics: item.metrics,
          paralinguistics: item.paralinguistics,
          createdAt: item.createdAt,
        }));
        saveVoiceHistory(persisted);
        return next;
      });

      if (audioUrl && options.autoPlay) {
        try {
          const audio = new Audio(audioUrl);
          if (options.onPlaybackEnd) {
            audio.addEventListener("ended", options.onPlaybackEnd, { once: true });
          }
          await audio.play();
        } catch (playError) {
          if (options.onPlaybackEnd) {
            options.onPlaybackEnd();
          }
        }
      }

      return audioUrl;
    } catch (err) {
      const message =
        typeof err === "object" && err && "details" in err
          ? (err as { details?: string }).details
          : "Voice request failed.";
      setError(message || "Voice request failed.");
      return undefined;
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

  const stopHandsFree = () => {
    if (!handsFreeActiveRef.current) return;
    abortRef.current = true;
    setHandsFreeActive(false);
    setHandsFreeStatus("idle");

    if (mediaRecorderRef.current?.state === "recording") {
      mediaRecorderRef.current.stop();
      return;
    }

    cleanupHandsFreeMedia();
  };

  const startHandsFree = async () => {
    if (handsFreeActiveRef.current || processing) return;
    setError(null);
    abortRef.current = false;
    setHandsFreeActive(true);
    setHandsFreeStatus("listening");

    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Browser microphone access is not available.");
      setHandsFreeActive(false);
      setHandsFreeStatus("idle");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;

      const preferredMime =
        MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
          ? "audio/webm;codecs=opus"
          : "audio/webm";
      const recorderInstance = new MediaRecorder(stream, {
        mimeType: preferredMime,
      });
      mediaRecorderRef.current = recorderInstance;
      chunksRef.current = [];

      recorderInstance.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorderInstance.onstop = async () => {
        const chunks = [...chunksRef.current];
        chunksRef.current = [];
        cleanupHandsFreeMedia();

        if (abortRef.current) {
          return;
        }

        const blob = new Blob(chunks, { type: preferredMime });
        if (blob.size < 1000) {
          setHandsFreeActive(false);
          setHandsFreeStatus("idle");
          return;
        }

        const extension = preferredMime.includes("webm") ? "webm" : "audio";
        setHandsFreeStatus("processing");

        const file = new File([blob], `handsfree.${extension}`, {
          type: preferredMime,
        });

        const audioUrl = await handleConverse(file, {
          autoPlay: true,
          onPlaybackEnd: () => {
            setHandsFreeActive(false);
            setHandsFreeStatus("idle");
          },
        });

        if (!audioUrl) {
          setHandsFreeActive(false);
          setHandsFreeStatus("idle");
        }
      };

      const AudioContextConstructor =
        (window as any).AudioContext || (window as any).webkitAudioContext;
      if (!AudioContextConstructor) {
        setError("Audio analysis is not supported in this browser.");
        setHandsFreeActive(false);
        setHandsFreeStatus("idle");
        cleanupHandsFreeMedia();
        return;
      }
      const audioContext = new AudioContextConstructor();
      audioContextRef.current = audioContext;
      const source = audioContext.createMediaStreamSource(stream);
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 2048;
      source.connect(analyser);
      analyserRef.current = analyser;

      const dataArray = new Uint8Array(analyser.fftSize);

      recorderInstance.start();
      startTimeRef.current = Date.now();
      lastSoundTimeRef.current = Date.now();

      const monitorSilence = () => {
        if (!analyserRef.current || !mediaRecorderRef.current) return;
        analyserRef.current.getByteTimeDomainData(dataArray);

        let sum = 0;
        for (let i = 0; i < dataArray.length; i += 1) {
          const value = (dataArray[i] - 128) / 128;
          sum += value * value;
        }

        const rms = Math.sqrt(sum / dataArray.length);
        const now = Date.now();

        if (rms > 0.03) {
          lastSoundTimeRef.current = now;
        }

        const hasMinDuration = now - startTimeRef.current > 1000;
        const silenceDuration = now - lastSoundTimeRef.current;

        if (
          hasMinDuration &&
          silenceDuration > 1500 &&
          mediaRecorderRef.current?.state === "recording"
        ) {
          mediaRecorderRef.current.stop();
          return;
        }

        rafRef.current = requestAnimationFrame(monitorSilence);
      };

      rafRef.current = requestAnimationFrame(monitorSilence);
    } catch (err) {
      setError("Microphone permission denied or unavailable.");
      setHandsFreeActive(false);
      setHandsFreeStatus("idle");
      cleanupHandsFreeMedia();
    }
  };

  useEffect(() => {
    if (settings.voiceMode !== "Local (Hands-Free)" && handsFreeActiveRef.current) {
      stopHandsFree();
    }
  }, [settings.voiceMode]);

  useEffect(() => {
    if (settings.voiceMode !== "Local (Hands-Free)") return;
    if (handsFreeActiveRef.current || processing) return;
    if (!consumeHandsFreeStartRequest()) return;
    void startHandsFree();
  }, [settings.voiceMode, processing]);

  const latest = history[0];
  const metrics = latest?.metrics || {};

  return (
    <TemplateShell title="Voice Assistant">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">🎤 Voice Assistant</h1>
          <p className="eduquill-muted">
            Speak or upload audio to converse with EduQuill. Supports hands-free
            mode with automatic silence detection.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div className="eduquill-pill">
            Mode: {settings.voiceMode}
          </div>
        </div>
      </div>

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
              <div className="eduquill-muted" style={{ marginTop: "8px" }}>
                Click "Start Hands-Free" once, speak, and pause. Recording stops
                after silence and the AI response plays, then the session ends.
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

          {settings.voiceMode === "Local (Hands-Free)" ? (
            <div className="eduquill-card" style={{ marginTop: "18px" }}>
              <div className="eduquill-section-title">Hands-Free</div>
              <div className="eduquill-action-row" style={{ marginBottom: "10px" }}>
                <button
                  className="btn btn-primary"
                  onClick={startHandsFree}
                  disabled={handsFreeActive || processing}
                >
                  {handsFreeActive ? "Listening..." : "Start Hands-Free"}
                </button>
                <button
                  className="btn btn-outline-secondary"
                  onClick={stopHandsFree}
                  disabled={!handsFreeActive}
                >
                  Stop
                </button>
              </div>
              <div className="eduquill-muted">
                Status: {handsFreeStatus}
              </div>
              {error ? (
                <div className="text-danger" style={{ marginTop: "8px" }}>
                  {error}
                </div>
              ) : null}
            </div>
          ) : (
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
          )}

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

              {history.length > 1 ? (
                <div className="eduquill-card" style={{ marginTop: "14px" }}>
                  <div className="eduquill-section-title">History</div>
                  {history.slice(1).map((item, index) => (
                    <div key={`history-${index}`} style={{ marginBottom: "10px" }}>
                      <div className="eduquill-muted">
                        {new Date(item.createdAt).toLocaleString()}
                      </div>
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
    </TemplateShell>
  );
}
