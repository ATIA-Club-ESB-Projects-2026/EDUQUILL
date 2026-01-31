
import os
import time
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
        processing_start = time.time()
        metrics = {"asr": 0.0, "emotion": 0.0, "prosody": 0.0, "total": 0.0}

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
            
        # --- PREPROCESSING (VAD & Noise Reduction) ---
        try:
            from backend.services.vad import VoiceProcessor
            processor = VoiceProcessor(sample_rate=sr)
            # Apply processing
            audio = processor.process_array(audio)
            # Clip to valid range for float32 audio [-1.0, 1.0] if needed, though whisper is robust
        except Exception as e:
            print(f"Preprocessing failed: {e}")
        # ---------------------------------------------

        # 1) ASR (always)
        t0 = time.time()
        # Force English as requested
        segments, info = self.asr_model.transcribe(audio, beam_size=5, language="en")
        
        # Collect segments
        seg_list = list(segments)
        full_text = " ".join([s.text for s in seg_list]).strip()
        
        # Calculate confidence
        avg_confidence = 0.0
        if seg_list:
            avg_confidence = sum([np.exp(s.avg_logprob) for s in seg_list]) / len(seg_list)
        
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

        # 3) Emotion
        if cfg.enable_emotion:
            t0 = time.time()
            print(f"DEBUG: Emotion Enabled. Audio Shape: {audio.shape if hasattr(audio, 'shape') else 'Unknown'}")
            try:
                user_state["paralinguistics"]["emotion"] = self._extract_emotion(audio, sr)
            except Exception as e:
                print(f"Emotion extraction failed: {e}")
                # Pass error to frontend for debugging - use schema format
                user_state["paralinguistics"]["emotion"] = {
                    "label": f"Error: {str(e)}", 
                    "confidence": 0.0,
                    "valence": None,
                    "arousal": None
                }
            metrics["emotion"] = (time.time() - t0) * 1000
        else:
            print("DEBUG: Emotion disabled in config.")
        
        metrics["total"] = (time.time() - processing_start) * 1000
        user_state["processing_time"] = metrics

        return user_state

    def _extract_emotion(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """
        Extract emotion using Whisper-based emotion recognition model.
        Uses firdhokk/speech-emotion-recognition-with-openai-whisper-large-v3
        Falls back to simpler model if Whisper model fails to load.
        """
        # Load model lazily
        if not hasattr(self, "emotion_model") or self.emotion_model is None:
            from transformers import AutoModelForAudioClassification, AutoProcessor
            import torch
            import os
            from huggingface_hub import snapshot_download
            
            print("Loading Whisper-based Emotion Recognition model...")
            model_name = "firdhokk/speech-emotion-recognition-with-openai-whisper-large-v3"
            
            try:
                # 1. Try loading from local cache first (fastest, offline-friendly)
                print("Attempting to load emotion model from local cache...")
                self.emotion_model = AutoModelForAudioClassification.from_pretrained(
                    model_name,
                    trust_remote_code=True,
                    local_files_only=True
                )
                self.emotion_processor = AutoProcessor.from_pretrained(
                    model_name,
                    trust_remote_code=True,
                    local_files_only=True
                )
                self.emotion_model.eval()
                print("Whisper emotion model loaded from local cache.")
            
            except Exception as e_local:
                print(f"Local load failed (expected if first run): {e_local}")
                try:
                    # 2. If not local, try standard load (checks online, downloads if missing)
                    print("Downloading/Loading emotion model from Hub...")
                    self.emotion_model = AutoModelForAudioClassification.from_pretrained(
                        model_name,
                        trust_remote_code=True,
                        local_files_only=False
                    )
                    self.emotion_processor = AutoProcessor.from_pretrained(
                        model_name,
                        trust_remote_code=True,
                        local_files_only=False
                    )
                    self.emotion_model.eval()
                    print("Whisper emotion model loaded successfully.")
                except Exception as e_remote:
                    print(f"Failed to load Whisper emotion model: {e_remote}")
                    print("Falling back to simpler emotion recognition model...")
                    
                    # Fallback to the original wav2vec model (logic continues below if this block ends)
                    # We purposely removed the cache clearing/force_download logic 
                    # as it causes the 're-install every time' issue user reported.
                    self.emotion_model = None 
                    # Raise or let it fall through to the fallback check below
                    
                    # Fallback to the original wav2vec model
                    try:
                        from transformers import pipeline
                        self.emotion_classifier = pipeline(
                            "audio-classification", 
                            model="harshit345/xlsr-wav2vec-speech-emotion-recognition"
                        )
                        self.emotion_model = None  # Mark that we're using pipeline instead
                        print("Fallback emotion model (wav2vec) loaded.")
                    except Exception as e3:
                        print(f"Failed to load fallback model: {e3}")
                        return {
                            "label": f"Model loading failed: {str(e3)}",
                            "confidence": 0.0,
                            "valence": None,
                            "arousal": None
                        }

        # Run inference
        predictions = []
        try:
            # Ensure audio is float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)
            
            # Check audio length - need at least some audio
            if len(audio) < 1000:  # Less than ~0.06 seconds at 16kHz
                print("DEBUG: Audio too short for emotion detection")
                return {
                    "label": None,
                    "confidence": 0.0,
                    "valence": None,
                    "arousal": None
                }
            
            # Use fallback pipeline if Whisper model failed to load
            if hasattr(self, "emotion_classifier") and self.emotion_classifier is not None:
                # Use wav2vec fallback model
                print("Using fallback wav2vec emotion model")
                predictions_raw = self.emotion_classifier(audio, top_k=3)
                predictions = [
                    {
                        "label": p['label'],
                        "score": p['score']
                    }
                    for p in predictions_raw
                ]
                print(f"DEBUG: Emotion Predictions Raw (fallback): {predictions}")
            else:
                # Use Whisper model
                # Resample if needed (Whisper models typically expect 16kHz)
                if sr != 16000:
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)
                    sr = 16000

                # Process audio with Whisper processor
                inputs = self.emotion_processor(audio, sampling_rate=sr, return_tensors="pt")
                
                # Run inference
                import torch
                with torch.no_grad():
                    logits = self.emotion_model(**inputs).logits
                
                # Get probabilities using softmax
                probabilities = torch.nn.functional.softmax(logits, dim=-1)
                
                # Get top 3 predictions
                top_k = 3
                top_probs, top_indices = torch.topk(probabilities[0], k=top_k)
                
                # Map indices to labels
                id2label = self.emotion_model.config.id2label
                predictions = [
                    {
                        "label": id2label[idx.item()],
                        "score": prob.item()
                    }
                    for prob, idx in zip(top_probs, top_indices)
                ]
                
                print(f"DEBUG: Emotion Predictions Raw (Whisper): {predictions}")
        except Exception as e:
            print(f"DEBUG: Emotion Inference Error: {e}")
            import traceback
            traceback.print_exc()
            # Return error format instead of raising
            return {
                "label": f"Error: {str(e)}",
                "confidence": 0.0,
                "valence": None,
                "arousal": None
            }
        
        # Structure: [{'score': 0.9, 'label': 'neu'}, ...]
        if not predictions:
            print("DEBUG: Predictions were empty")
            return {
                "label": None,
                "confidence": 0.0,
                "valence": None,
                "arousal": None
            }
        
        # Map labels (Whisper model labels: Angry, Disgust, Fearful, Happy, Neutral, Sad, Surprised)
        # Also handles wav2vec fallback labels: angry, calm, disgust, fearful, happy, neutral, sad, surprised
        label_map = {
            "fearful": "afraid",  # User requested "afraid"
            "disgust": "disgusted",
            "surprised": "surprised",
            "angry": "angry",
            "happy": "happy",
            "sad": "sad",
            "neutral": "neutral",
            "calm": "calm"  # From wav2vec fallback
        }
        
        top_label = predictions[0]['label']
        # Normalize to lowercase comparison
        mapped_label = label_map.get(top_label.lower(), top_label)
        
        # Return format matching the schema: label, confidence, valence, arousal
        # Note: Whisper emotion model doesn't provide valence/arousal, so we set them to None
        return {
            "label": mapped_label,
            "confidence": float(predictions[0]['score']),
            "valence": None,  # Not provided by Whisper emotion model
            "arousal": None  # Not provided by Whisper emotion model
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
