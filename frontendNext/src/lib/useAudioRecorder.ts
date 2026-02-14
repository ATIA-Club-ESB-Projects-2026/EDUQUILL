"use client";

import { useCallback, useRef, useState } from "react";

export interface AudioRecorderState {
  /** Whether the recorder is currently capturing audio. */
  recording: boolean;
  /** The captured audio blob (available after stop). */
  audioBlob: Blob | null;
  /** Any error message from the last operation. */
  error: string | null;
  /** Start recording from the microphone. */
  start: () => void;
  /** Stop the current recording. */
  stop: () => void;
  /** Clear the captured blob so the UI resets. */
  reset: () => void;
}

/**
 * Hook that wraps the browser MediaRecorder API for simple
 * push-to-talk style recording.
 */
export function useAudioRecorder(): AudioRecorderState {
  const [recording, setRecording] = useState(false);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);

  const start = useCallback(async () => {
    setError(null);
    setAudioBlob(null);
    chunksRef.current = [];

    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Microphone access is not supported in this browser.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : "audio/webm";

      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: mimeType });
        setAudioBlob(blob);

        // Release mic
        streamRef.current?.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      };

      recorder.start();
      setRecording(true);
    } catch (err) {
      setError("Microphone permission denied or unavailable.");
    }
  }, []);

  const stop = useCallback(() => {
    if (
      mediaRecorderRef.current &&
      mediaRecorderRef.current.state === "recording"
    ) {
      mediaRecorderRef.current.stop();
    }
    setRecording(false);
  }, []);

  const reset = useCallback(() => {
    setAudioBlob(null);
    setError(null);
  }, []);

  return { recording, audioBlob, error, start, stop, reset };
}
