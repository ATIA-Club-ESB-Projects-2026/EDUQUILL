const STORAGE_KEY = "eduquill-voice-history";
const HANDSFREE_KEY = "eduquill-handsfree-start";

export type VoiceHistoryItem = {
  id: string;
  title: string;
  userText: string;
  assistantText: string;
  metrics: Record<string, number>;
  paralinguistics: Record<string, any>;
  createdAt: string;
};

export function loadVoiceHistory(): VoiceHistoryItem[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

export function saveVoiceHistory(items: VoiceHistoryItem[]): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items.slice(0, 30)));
  } catch {}
}

export function requestHandsFreeStart(): void {
  if (typeof window === "undefined") return;
  sessionStorage.setItem(HANDSFREE_KEY, "true");
}

export function consumeHandsFreeStartRequest(): boolean {
  if (typeof window === "undefined") return false;
  const val = sessionStorage.getItem(HANDSFREE_KEY);
  if (val === "true") {
    sessionStorage.removeItem(HANDSFREE_KEY);
    return true;
  }
  return false;
}
