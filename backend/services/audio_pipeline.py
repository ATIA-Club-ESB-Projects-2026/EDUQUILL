
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import numpy as np
import librosa
from faster_whisper import WhisperModel

# Global/Singleton models to avoid reloading
_ASR_MODEL = None

@dataclass
class AudioConfig:
    enable_emotion: bool = True
    enable_speaker: bool = False
    enable_diarization: bool = False
    enable_prosody: bool = True
    model_size: str = "tiny" # or "base", "small", "medium", "large-v3"
    device: str = "cpu" # or "cuda"
    compute_type: str = "int8" # or "float16", "int8_float16"

class AudioPipeline:
    def __init__(self):
        global _ASR_MODEL
        # Initialize ASR model lazily or here
        # For this implementation, we will check if it's already loaded
        self.asr_model = _ASR_MODEL
    
    def load_models(self, cfg: AudioConfig):
        """
        Explicitly load models if not already loaded.
        """
        global _ASR_MODEL
        if _ASR_MODEL is None:
            print(f"Loading Faster-Whisper model: {cfg.model_size} on {cfg.device}...")
            try:
                _ASR_MODEL = WhisperModel(
                    cfg.model_size, 
                    device=cfg.device, 
                    compute_type=cfg.compute_type
                )
                print("Faster-Whisper model loaded.")
            except Exception as e:
                print(f"Error loading Faster-Whisper: {e}")
                # Fallback to CPU if CUDA fails? For now just re-raise or handle gracefully
                if cfg.device == "cuda":
                    print("Retrying on CPU...")
                    _ASR_MODEL = WhisperModel(
                        cfg.model_size, 
                        device="cpu", 
                        compute_type="int8"
                    )
        self.asr_model = _ASR_MODEL

    def build_user_state(self, audio: str | np.ndarray, sr: int, session_id: str, cfg: AudioConfig) -> Dict[str, Any]:
        """
        Main pipeline entry point.
        """
        # Ensure models are loaded
        if self.asr_model is None:
            self.load_models(cfg)

        # Decode audio if string (path) provided
        if isinstance(audio, str):
            from faster_whisper import decode_audio
            # decode_audio returns formatted audio for whisper (16k mono)
            # It handles various formats using av/ffmpeg if available
            audio = decode_audio(audio)
            sr = 16000 # decode_audio resamples to 16k

        # 1) ASR (always)
        # Force English as requested
        segments, info = self.asr_model.transcribe(audio, beam_size=5, language="en")
        
        # Collect segments immediately as it's a generator
        seg_list = list(segments)
        full_text = " ".join([s.text for s in seg_list]).strip()
        
        # Use first segment confidence or average
        avg_confidence = 0.0
        if seg_list:
            avg_confidence = sum([s.avg_logprob for s in seg_list]) / len(seg_list)
            # transform logprob to linear confidence roughly if needed, 
            # but faster-whisper gives avg_logprob. 
            # Let's just use it as is or map it. 
            # Actually faster-whisper segments have 'no_speech_prob' too.
            # Simplified for now: exp(avg_logprob) is a proxy for probability
            avg_confidence = np.exp(avg_confidence) 

        formatted_segments = [
            {"start": s.start, "end": s.end, "text": s.text} for s in seg_list
        ]

        user_state: Dict[str, Any] = {
            "session_id": session_id,
            "text": full_text,
            "language": info.language,
            "asr": {
                "confidence": float(avg_confidence),
                "segments": formatted_segments,
            },
            "paralinguistics": {},
            "speaker": {},
            "diarization": {"enabled": False, "turns": []},
            "device_context": {"sample_rate": sr, "duration_s": float(len(audio) / sr)},
        }

        # 2) Prosody (cheap)
        if cfg.enable_prosody:
            user_state["paralinguistics"]["prosody"] = self._extract_prosody(audio, sr)

        # 3) Emotion (optional - stub for now as we use generic one)
        if cfg.enable_emotion:
            print(f"DEBUG: Emotion Enabled. Audio Shape: {audio.shape if hasattr(audio, 'shape') else 'Unknown'}")
            try:
                user_state["paralinguistics"]["emotion"] = self._extract_emotion(audio, sr)
            except Exception as e:
                print(f"Emotion extraction failed: {e}")
                # Pass error to frontend for debugging
                user_state["paralinguistics"]["emotion"] = {
                    "primary": f"Error: {str(e)}", 
                    "confidence": 0.0
                }
        else:
            print("DEBUG: Emotion disabled in config.")

        return user_state

    def _extract_emotion(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """
        Extract emotion using HuggingFace pipeline.
        """
        # Load model lazily
        if not hasattr(self, "emotion_classifier") or self.emotion_classifier is None:
            from transformers import pipeline
            print("Loading Emotion Recognition model...")
            # Using Harshit345 model: 8 emotions (Angry, Calm, Disgust, Fearful, Happy, Neutral, Sad, Surprised)
            self.emotion_classifier = pipeline(
                "audio-classification", 
                model="harshit345/xlsr-wav2vec-speech-emotion-recognition"
            )
            print("Emotion model loaded.")

        # Run inference
        try:
            # Ensure audio is float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            predictions = self.emotion_classifier(audio, top_k=3)
            print(f"DEBUG: Emotion Predictions Raw: {predictions}")
        except Exception as e:
            print(f"DEBUG: Pipeline Inference Error: {e}")
            raise e
        
        # Structure: [{'score': 0.9, 'label': 'neu'}, ...]
        if not predictions:
            print("DEBUG: Predictions were empty")
            return {
                "primary": "Debug: Empty Preds",
                "confidence": 0.0,
                "all_scores": {}
            }
        
        # Map labels (Harshit345 labels are usually capitalized or specific)
        # raw labels: "angry", "calm", "disgust", "fearful", "happy", "neutral", "sad", "surprised"
        label_map = {
            "fearful": "afraid", # User requested "afraid"
            "disgust": "disgusted",
            "surprised": "surprised",
            "calm": "calm",
            "angry": "angry",
            "happy": "happy",
            "sad": "sad",
            "neutral": "neutral"
        }
        
        top_label = predictions[0]['label']
        # Normalize to lowercase comparison
        mapped_label = label_map.get(top_label.lower(), top_label)
        
        mapped_predictions = {
            label_map.get(p['label'].lower(), p['label']): p['score'] 
            for p in predictions
        }
            
        return {
            "primary": mapped_label,
            "confidence": predictions[0]['score'],
            "all_scores": mapped_predictions
        }

    def _extract_prosody(self, y: np.ndarray, sr: int) -> Dict[str, float]:
        """
        Extract basic prosody features using librosa.
        """
        # Pitch (F0)
        # use piptrack or pyin. pyin is better but slower.
        # fast approximation: rms energy and zero crossing rate?
        # Let's try simple pitch estimate
        
        try:
            # Pitch
            f0, voiced_flag, voiced_probs = librosa.pyin(
                y, 
                fmin=librosa.note_to_hz('C2'), 
                fmax=librosa.note_to_hz('C7'),
                sr=sr
            )
            pitch_mean = np.nanmean(f0) if np.any(f0) else 0.0
            pitch_range = (np.nanmax(f0) - np.nanmin(f0)) if np.any(f0) else 0.0
            
            # Energy (RMS)
            rmse = librosa.feature.rms(y=y)
            energy_mean = float(np.mean(rmse))
            # Convert to dB roughly? 
            energy_db = float(librosa.amplitude_to_db(rmse).mean())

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
                "pitch_mean_hz": float(pitch_mean),
                "pitch_range_hz": float(pitch_range),
                "energy_db": energy_db,
                "pause_ratio": float(pause_ratio)
            }
        except Exception as e:
            print(f"Error in prosody extraction: {e}")
            return {}

audio_pipeline = AudioPipeline()
