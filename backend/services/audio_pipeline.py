
import time
from dataclasses import dataclass, field
from typing import Any, Dict
import numpy as np
import librosa
from faster_whisper import WhisperModel

# Global/Singleton models to avoid reloading
_ASR_MODEL = None

def _detect_device() -> str:
    """Auto-detect whether CUDA is available."""
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"

_DEVICE = _detect_device()

@dataclass
class AudioConfig:
    enable_speaker: bool = False
    enable_diarization: bool = False
    enable_prosody: bool = True
    # Use smaller model on CPU for speed; large model only if GPU available
    model_size: str = field(default_factory=lambda: "Systran/faster-whisper-large-v3" if _DEVICE == "cuda" else "base")
    device: str = field(default_factory=lambda: _DEVICE)
    # float16 requires GPU; use int8 on CPU
    compute_type: str = field(default_factory=lambda: "float16" if _DEVICE == "cuda" else "int8")

class AudioPipeline:
    def __init__(self):
        global _ASR_MODEL
        # Initialize ASR model lazily or here
        # For this implementation, we will check if it's already loaded
        self.asr_model = _ASR_MODEL
    
    def load_models(self, cfg: AudioConfig) -> float:
        """
        Explicitly load models if not already loaded.
        """
        global _ASR_MODEL
        if _ASR_MODEL is None:
            print(f"Loading Faster-Whisper model: {cfg.model_size} on {cfg.device}...")
            try:
                t0 = time.time()
                _ASR_MODEL = WhisperModel(
                    cfg.model_size, 
                    device=cfg.device, 
                    compute_type=cfg.compute_type
                )
                self.asr_model = _ASR_MODEL
                load_ms = (time.time() - t0) * 1000
                print("Faster-Whisper model loaded.")
                return load_ms
            except Exception as e:
                print(f"Error loading Faster-Whisper: {e}")
                # Do not fallback to CPU when CUDA is requested.
                raise
        self.asr_model = _ASR_MODEL
        return 0.0

    def build_user_state(self, audio: str | np.ndarray, sr: int, session_id: str, cfg: AudioConfig) -> Dict[str, Any]:
        """
        Main pipeline entry point.
        """
        processing_start = time.time()
        metrics = {
            "asr": 0.0,
            "prosody": 0.0,
            "total": 0.0,
            "audio_decode_ms": 0.0,
            "audio_preprocess_ms": 0.0,
            "model_load_ms": 0.0,
        }

        # Ensure models are loaded
        if self.asr_model is None:
            metrics["model_load_ms"] = self.load_models(cfg)

        # Decode audio if string (path) provided
        if isinstance(audio, str):
            from faster_whisper import decode_audio
            # decode_audio returns formatted audio for whisper (16k mono)
            # It handles various formats using av/ffmpeg if available
            t0 = time.time()
            audio = decode_audio(audio)
            metrics["audio_decode_ms"] = (time.time() - t0) * 1000
            sr = 16000 # decode_audio resamples to 16k
            
        # --- PREPROCESSING (VAD & Noise Reduction) ---
        t0 = time.time()
        try:
            from backend.services.vad import VoiceProcessor
            processor = VoiceProcessor(sample_rate=sr)
            # Apply processing
            audio = processor.process_array(audio)
            # Clip to valid range for float32 audio [-1.0, 1.0] if needed, though whisper is robust
        except Exception as e:
            print(f"Preprocessing failed: {e}")
        finally:
            metrics["audio_preprocess_ms"] = (time.time() - t0) * 1000
        # ---------------------------------------------

        # 1) ASR (always)
        t0 = time.time()
        # Force English as requested
        segments, info = self.asr_model.transcribe(
            audio,
            beam_size=5,
            language="en",
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        
        # Collect segments
        seg_list = list(segments)
        full_text = " ".join([s.text for s in seg_list]).strip()
        
        # Calculate confidence and no-speech probability
        avg_confidence = 0.0
        avg_no_speech_prob = 0.0
        if seg_list:
            avg_confidence = sum([np.exp(s.avg_logprob) for s in seg_list]) / len(seg_list)
            no_speech_probs = [
                s.no_speech_prob for s in seg_list if hasattr(s, "no_speech_prob")
            ]
            if no_speech_probs:
                avg_no_speech_prob = float(np.mean(no_speech_probs))
        
        metrics["asr"] = (time.time() - t0) * 1000 # ms

        formatted_segments = [
            {"start": s.start, "end": s.end, "text": s.text} for s in seg_list
        ]

        user_state: Dict[str, Any] = {
            "session_id": session_id,
            "text": full_text,
            "language": info.language,
            "asr": {
                "confidence": float(avg_confidence),
                "no_speech_prob": float(avg_no_speech_prob),
                "segments": formatted_segments,
            },
            "paralinguistics": {},
            "speaker": {},
            "diarization": {"enabled": False, "turns": []},
            "device_context": {"sample_rate": sr, "duration_s": float(len(audio) / sr)},
        }

        # 2) Prosody (cheap)
        if cfg.enable_prosody:
            t0 = time.time()
            user_state["paralinguistics"]["prosody"] = self._extract_prosody(audio, sr)
            metrics["prosody"] = (time.time() - t0) * 1000

        # If the model is likely hallucinating on silence, discard text.
        if full_text and avg_no_speech_prob > 0.6 and avg_confidence < 0.2:
            print("ASR likely hallucinated on silence; clearing transcription.")
            user_state["text"] = ""

        metrics["total"] = (time.time() - processing_start) * 1000
        user_state["processing_time"] = metrics

        return user_state

    def _extract_prosody(self, y: np.ndarray, sr: int) -> Dict[str, float]:
        """
        Extract basic prosody features using librosa.
        """
        # Pitch (F0)
        # use piptrack or pyin. pyin is better but slower.
        # fast approximation: rms energy and zero crossing rate?
        # Let's try simple pitch estimate
        
        def _safe_float(value: float, default: float = 0.0) -> float:
            try:
                if value is None or not np.isfinite(value):
                    return default
            except Exception:
                return default
            return float(value)

        try:
            # Pitch
            f0, voiced_flag, voiced_probs = librosa.pyin(
                y, 
                fmin=librosa.note_to_hz('C2'), 
                fmax=librosa.note_to_hz('C7'),
                sr=sr
            )
            finite_f0 = f0[np.isfinite(f0)] if f0 is not None else np.array([])
            if finite_f0.size > 0:
                pitch_mean = float(np.mean(finite_f0))
                pitch_range = float(np.max(finite_f0) - np.min(finite_f0))
            else:
                pitch_mean = 0.0
                pitch_range = 0.0
            
            # Energy (RMS)
            rmse = librosa.feature.rms(y=y)
            # Convert to dB roughly? 
            energy_db = _safe_float(librosa.amplitude_to_db(rmse).mean())

            # Speech Rate (pseudo)
            # This requires text or reliable segmentation.
            # We can approximate with onset detection or simply count non-silent frames?
            # For now, placeholder or extremely simple metric
            
            # Pauses: ratio of silence
            # simple silence detection
            non_silent = librosa.effects.split(y, top_db=20) # array of [start, end]
            non_silent_samples = sum([e-s for s,e in non_silent])
            total_samples = len(y)
            pause_ratio = 1.0 - (non_silent_samples / total_samples) if total_samples > 0 else 0.0

            return {
                "speech_rate_wps": 0.0, # Hard to do without alignment
                "pitch_mean_hz": _safe_float(pitch_mean),
                "pitch_range_hz": _safe_float(pitch_range),
                "energy_db": _safe_float(energy_db),
                "pause_ratio": _safe_float(pause_ratio)
            }
        except Exception as e:
            print(f"Error in prosody extraction: {e}")
            return {}

audio_pipeline = AudioPipeline()
