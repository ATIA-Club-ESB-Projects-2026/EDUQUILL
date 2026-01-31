
from typing import List, Optional, Any, Dict
from pydantic import BaseModel

class ASRSegment(BaseModel):
    start: float
    end: float
    text: str

class ASRData(BaseModel):
    confidence: float
    segments: List[ASRSegment]

class ProsodyData(BaseModel):
    speech_rate_wps: float
    pitch_mean_hz: float
    pitch_range_hz: float
    energy_db: float
    pause_ratio: float

class EmotionData(BaseModel):
    label: Optional[str] = None
    valence: Optional[float] = None
    arousal: Optional[float] = None
    confidence: Optional[float] = None

class Paralinguistics(BaseModel):
    emotion: Optional[EmotionData] = None
    prosody: Optional[ProsodyData] = None

class SpeakerData(BaseModel):
    id: Optional[str] = None
    similarity: Optional[float] = None
    verified: bool = False

class DiarizationTurn(BaseModel):
    speaker: str
    start: float
    end: float

class DiarizationData(BaseModel):
    enabled: bool
    turns: List[DiarizationTurn]

class DeviceContext(BaseModel):
    sample_rate: int
    duration_s: float

class VoiceProcessResponse(BaseModel):
    session_id: str
    text: str
    language: str
    asr: Dict[str, Any]
    paralinguistics: Dict[str, Any]
    speaker: Dict[str, Any]
    diarization: Dict[str, Any]
    device_context: Dict[str, Any]
    processing_time: Dict[str, float] = {}

class TTSRequest(BaseModel):
    text: str
    language: str = "en"
    voice: str = "Elli"  # Voice name or ID (for ElevenLabs)
    model: str = "eleven_multilingual_v2"  # Default model (for ElevenLabs)
    provider: str = "elevenlabs"  # "elevenlabs" or "gtts"
