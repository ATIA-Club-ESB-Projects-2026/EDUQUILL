"""
Voice Assistant API endpoints.

This module handles voice-based conversational agent functionality.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
import io
import numpy as np
import librosa
import soundfile as sf # fallback or alternative

from backend.schemas.voice import VoiceProcessResponse
from backend.services.audio_pipeline import audio_pipeline, AudioConfig
from pydantic import BaseModel

router = APIRouter(prefix="/voice", tags=["voice"])

@router.post("/process", response_model=VoiceProcessResponse)
async def process_voice(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    enable_emotion: bool = Form(True),
    enable_prosody: bool = Form(True)
):
    """
    Process an audio file and return resource-aware analytics.
    """
    print(f"DEBUG: API Received enable_emotion={enable_emotion}, enable_prosody={enable_prosody}")

    
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    # Create a temporary file to save the upload
    # This helps librosa/soundfile detect the format based on extension
    import tempfile
    import os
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
                enable_emotion=enable_emotion,
                enable_prosody=enable_prosody,
                enable_speaker=False,
                enable_diarization=False,
                model_size="tiny",
                device="cpu" 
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

from fastapi.responses import StreamingResponse
from gtts import gTTS

class TTSRequest(BaseModel):
    text: str
    language: str = "en"

# ... (inside router)

@router.post("/synthesize")
async def synthesize_speech(payload: TTSRequest):
    """
    Convert text to speech using gTTS.
    Returns audio/mpeg stream.
    """
    try:
        mp3_fp = io.BytesIO()
        tts = gTTS(text=payload.text, lang=payload.language)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return StreamingResponse(mp3_fp, media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
