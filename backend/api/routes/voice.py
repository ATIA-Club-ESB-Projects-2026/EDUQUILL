"""
Voice Assistant API endpoints.

This module handles voice-based conversational agent functionality.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
import io
import os
import time
import numpy as np
import librosa
import soundfile as sf # fallback or alternative

from backend.schemas.voice import VoiceProcessResponse
from backend.services.audio_pipeline import audio_pipeline, AudioConfig
from pydantic import BaseModel

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks, Depends
import os
import io
import base64
from typing import Optional

from backend.schemas.voice import VoiceProcessResponse, TTSRequest
from backend.services.audio_pipeline import audio_pipeline, AudioConfig
from backend.services.voice_utils import synthesize_speech
from backend.agents.voice_agent import VoiceAgent
from backend.core.auth import get_optional_user
from backend.models.database import User
from backend.services.activity_tracker import track

router = APIRouter(prefix="/voice", tags=["voice"])

# Initialize Agent
voice_agent = VoiceAgent()

@router.post("/converse")
async def converse(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    tts_provider: str = Form("elevenlabs"),
    voice_id: str = Form("Elli"),
    user: Optional[User] = Depends(get_optional_user),
):
    """
    Full conversation loop: Audio -> ASR -> RAG -> TTS
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
        
    import tempfile
    suffix = os.path.splitext(file.filename)[1] or ".wav"
    result = None
    file_metrics = {}
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp_path = tmp.name
        try:
            t_read = time.time()
            content = await file.read()
            file_metrics["upload_read_ms"] = (time.time() - t_read) * 1000

            t_write = time.time()
            tmp.write(content)
            tmp.flush()
            tmp.close()
            file_metrics["temp_file_write_ms"] = (time.time() - t_write) * 1000
            file_metrics["temp_file_io_ms"] = (
                file_metrics.get("upload_read_ms", 0.0)
                + file_metrics.get("temp_file_write_ms", 0.0)
            )
            
            result = await voice_agent.converse(
                audio_path=tmp_path,
                session_id=session_id,
                tts_provider=tts_provider,
                voice_id=voice_id
            )
            if isinstance(result, dict):
                result.setdefault("metrics", {})
                result["metrics"].update(file_metrics)
            
            # Encode audio to base64 for JSON response
            if result.get("audio_response"):
                t_b64 = time.time()
                result["audio_base64"] = base64.b64encode(result["audio_response"]).decode('utf-8')
                result.setdefault("metrics", {})
                result["metrics"]["audio_base64_ms"] = (time.time() - t_b64) * 1000
                del result["audio_response"] # Remove bytes
            
            return result
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Converse failed: {str(e)}")
        finally:
            # Track activity for logged-in students
            if user and user.role == "student" and result:
                track(
                    user_id=user.id,
                    feature="voice",
                    action="query",
                    detail={"user_text": (result or {}).get("user_text", "")},
                )
            if os.path.exists(tmp_path):
                t_cleanup = time.time()
                os.unlink(tmp_path)
                if isinstance(result, dict):
                    result.setdefault("metrics", {})
                    result["metrics"]["temp_file_cleanup_ms"] = (time.time() - t_cleanup) * 1000

@router.post("/process", response_model=VoiceProcessResponse)
async def process_voice(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    enable_prosody: bool = Form(True)
):
    """
    Process an audio file and return resource-aware analytics.
    """
    print(f"DEBUG: API Received enable_prosody={enable_prosody}")

    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    # Create a temporary file to save the upload
    # This helps librosa/soundfile detect the format based on extension
    import tempfile
    import shutil

    suffix = os.path.splitext(file.filename)[1]
    if not suffix:
        suffix = ".wav" # Default to wav if no extension

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp_path = tmp.name
        try:
            # Write upload content to temp file
            content = await file.read()
            tmp.write(content)
            tmp.flush()
            tmp.close() # Close so other libs can open it

            # Pass file path directly to pipeline which uses faster_whisper.decode_audio
            # This is more robust than librosa.load for various formats
            
            # Configure pipeline
            cfg = AudioConfig(
                enable_prosody=enable_prosody,
                enable_speaker=False,
                enable_diarization=False
            )
            
            # Build user state
            user_state = audio_pipeline.build_user_state(
                audio=tmp_path, # Pass path as string
                sr=16000,
                session_id=session_id,
                cfg=cfg
            )
            
            return user_state
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Audio processing failed: {str(e)}")
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

# Keep existing TODOs commented out or remove them

from backend.schemas.voice import TTSRequest
from backend.services.voice_utils import synthesize_speech

@router.post("/synthesize")
async def process_synthesis(payload: TTSRequest):
    """
    Convert text to speech using either ElevenLabs TTS API or gTTS.
    Returns audio/mpeg stream.
    """
    return await synthesize_speech(payload)
