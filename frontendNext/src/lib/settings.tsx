"use client";

import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

/** Shape of the global settings object. */
export interface Settings {
  /** LLM provider – "ollama" (local) or "groq" (cloud). */
  chatProvider: "ollama" | "groq";
  /** Model name to use for chat queries. */
  chatModel: string;
  /** Number of documents to retrieve per query. */
  retrieveK: number;
  /** Unique session identifier (persists across page navigations). */
  sessionId: string;
  /** Voice interaction mode. */
  voiceMode: "Browser (Standard)" | "Local (Hands-Free)";
  /** TTS provider. */
  ttsProvider: "ElevenLabs (Premium)" | "gTTS (Basic)";
  /** ElevenLabs voice name. */
  ttsVoice: string;
}

function generateSessionId(): string {
  return (
    Math.random().toString(36).slice(2, 10) +
    "-" +
    Date.now().toString(36)
  );
}

const DEFAULT_SETTINGS: Settings = {
  chatProvider: "groq",
  chatModel: "llama-3.3-70b-versatile",
  retrieveK: 5,
  sessionId: "",
  voiceMode: "Browser (Standard)",
  ttsProvider: "gTTS (Basic)",
  ttsVoice: "Elli",
};

interface SettingsContextValue {
  settings: Settings;
  updateSettings: (patch: Partial<Settings>) => void;
}

const SettingsContext = createContext<SettingsContextValue>({
  settings: DEFAULT_SETTINGS,
  updateSettings: () => {},
});

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);

  // Generate sessionId on the client only (avoids SSR/hydration mismatch)
  useEffect(() => {
    setSettings((prev) =>
      prev.sessionId ? prev : { ...prev, sessionId: generateSessionId() }
    );
  }, []);

  const updateSettings = useCallback((patch: Partial<Settings>) => {
    setSettings((prev) => ({ ...prev, ...patch }));
  }, []);

  return (
    <SettingsContext.Provider value={{ settings, updateSettings }}>
      {children}
    </SettingsContext.Provider>
  );
}

export function useSettings() {
  return useContext(SettingsContext);
}
