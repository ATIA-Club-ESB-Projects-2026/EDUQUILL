/**
 * Shared utility helpers used across the Next.js frontend.
 */

/** A model option shown in dropdowns. */
export interface ModelOption {
  value: string;
  label: string;
}

/** Available models per LLM provider. */
const MODEL_MAP: Record<string, ModelOption[]> = {
  ollama: [
    { value: "llama3", label: "Llama 3" },
    { value: "qwen2.5:14b-instruct", label: "Qwen 2.5 14B Instruct" },
    { value: "mistral", label: "Mistral" },
    { value: "codellama", label: "Code Llama" },
  ],
  groq: [
    { value: "llama-3.3-70b-versatile", label: "Llama 3.3 70B" },
    { value: "qwen-qwq-32b", label: "Qwen QwQ 32B" },
    { value: "qwen-3-32b", label: "Qwen 3 32B" },
    { value: "meta-llama/llama-4-scout-17b-16e-instruct", label: "Llama 4 Scout 17B" },
    { value: "mistral-saba-24b", label: "Mistral Saba 24B" },
    { value: "gemma2-9b-it", label: "Gemma 2 9B IT" },
  ],
};

/** Return the list of model options available for a given provider. */
export function getModelOptions(provider: string): ModelOption[] {
  return MODEL_MAP[provider] ?? MODEL_MAP.ollama;
}

/** Generate a random session ID. */
export function generateSessionId(): string {
  return (
    Math.random().toString(36).slice(2, 10) +
    "-" +
    Date.now().toString(36)
  );
}

/**
 * Build a feature-scoped session ID.
 * Each feature (chat, voice, translation) gets its own memory namespace
 * so conversation history doesn't leak between them.
 */
export function scopedSessionId(baseId: string, feature: "chat" | "voice" | "translation"): string {
  return `${feature}-${baseId}`;
}

/** Human-readable file-size string. */
export function formatBytes(bytes: number, decimals = 1): string {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(decimals))} ${sizes[i]}`;
}

/** Convert a base64 string to a Blob. */
export function base64ToBlob(base64: string, mimeType = "audio/mpeg"): Blob {
  const byteChars = atob(base64);
  const byteNumbers = new Uint8Array(byteChars.length);
  for (let i = 0; i < byteChars.length; i++) {
    byteNumbers[i] = byteChars.charCodeAt(i);
  }
  return new Blob([byteNumbers], { type: mimeType });
}

/** Format a duration value (seconds) into a readable string. */
export function formatDuration(value: number | undefined): string {
  if (value === undefined || value === null) return "–";
  if (value < 1) return `${(value * 1000).toFixed(0)} ms`;
  return `${value.toFixed(2)} s`;
}
