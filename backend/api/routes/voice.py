"""
Voice Assistant API endpoints.

This module handles voice-based conversational agent functionality.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
import io
import os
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
from elevenlabs import ElevenLabs
from gtts import gTTS

# Set ElevenLabs API key (from environment variable or use provided key)
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "sk_9d552e9aa1b10f8697d2698b2aab0e9b3368deea512e5996")

# Initialize ElevenLabs client
elevenlabs_client = None
if ELEVENLABS_API_KEY:
    elevenlabs_client = ElevenLabs(api_key=ELEVENLABS_API_KEY)

# Common voice IDs (fallback if name lookup fails)
DEFAULT_VOICE_IDS = {
    "Rachel": "yoZ06aMxZJJ28mfd3POQ",
    "Adam": "pNInz6obpgDQGcFmaJgB",
    "Antoni": "ErXwobaYiN019PkySvjV",
    "Bella": "EXAVITQu4vr4xnSDxMaL",
    "Elli": "MF3mGyEYCl7XYWbV9V6O",
    "Josh": "TxGEqnHWrfWFTfGW9XjX",
    "Arnold": "VR6AewLTigWG4xSOukaG",
    "Sam": "pMsXgVXv3BLzUgSkhplD"
}

def get_voice_id(voice_name_or_id: str) -> str:
    """
    Resolve voice name to voice ID, or return the ID if it's already an ID.
    Falls back to default voice IDs if lookup fails.
    """
    # If it looks like a UUID (36 chars with hyphens or 28 chars without), assume it's already an ID
    if len(voice_name_or_id) >= 28 and (len(voice_name_or_id) == 36 or '-' not in voice_name_or_id):
        return voice_name_or_id
    
    # Try to get from client if available
    if elevenlabs_client:
        try:
            if hasattr(elevenlabs_client, 'voices'):
                voices = elevenlabs_client.voices.get_all()
                # Handle different response structures
                if hasattr(voices, 'voices'):
                    voice_list = voices.voices
                elif isinstance(voices, list):
                    voice_list = voices
                else:
                    voice_list = []
                
                for voice in voice_list:
                    if hasattr(voice, 'name') and voice.name == voice_name_or_id:
                        return voice.voice_id
                    elif hasattr(voice, 'voice_id'):
                        return voice.voice_id
        except Exception as e:
            print(f"Warning: Could not fetch voices from API: {e}")
    
    # Fallback to default voice IDs
    return DEFAULT_VOICE_IDS.get(voice_name_or_id, DEFAULT_VOICE_IDS["Elli"])

class TTSRequest(BaseModel):
    text: str
    language: str = "en"
    voice: str = "Elli"  # Voice name or ID (for ElevenLabs)
    model: str = "eleven_multilingual_v2"  # Default model (for ElevenLabs)
    provider: str = "elevenlabs"  # "elevenlabs" or "gtts"

@router.post("/synthesize")
async def synthesize_speech(payload: TTSRequest):
    """
    Convert text to speech using either ElevenLabs TTS API or gTTS.
    Returns audio/mpeg stream.
    """
    try:
        # Route to appropriate provider
        if payload.provider.lower() == "gtts":
            # Use gTTS (basic/free TTS)
            return await _synthesize_gtts(payload)
        else:
            # Use ElevenLabs (premium TTS)
            return await _synthesize_elevenlabs(payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {str(e)}")

async def _synthesize_gtts(payload: TTSRequest):
    """
    Synthesize speech using gTTS (Google Text-to-Speech).
    """
    try:
        mp3_fp = io.BytesIO()
        tts = gTTS(text=payload.text, lang=payload.language)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return StreamingResponse(mp3_fp, media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"gTTS synthesis failed: {str(e)}")

async def _synthesize_elevenlabs(payload: TTSRequest):
    """
    Synthesize speech using ElevenLabs TTS API.
    """
    try:
        if not elevenlabs_client:
            raise HTTPException(
                status_code=500, 
                detail="ElevenLabs API key not configured. Please set ELEVENLABS_API_KEY environment variable."
            )
        
        # Resolve voice name to voice ID
        voice_id = get_voice_id(payload.voice)
        
        # Try different methods based on SDK structure
        audio_result = None
        
        # Method 1: Try text_to_speech service (most common in newer SDKs)
        if hasattr(elevenlabs_client, 'text_to_speech'):
            try:
                audio_result = elevenlabs_client.text_to_speech.convert(
                    voice_id=voice_id,
                    text=payload.text,
                    model_id=payload.model
                )
            except Exception as e:
                print(f"Method 1 (text_to_speech) failed: {e}")
                audio_result = None
        
        # Method 2: Try generate method directly on client
        if audio_result is None and hasattr(elevenlabs_client, 'generate'):
            try:
                audio_result = elevenlabs_client.generate(
                    text=payload.text,
                    voice=voice_id,
                    model=payload.model
                )
            except Exception as e:
                print(f"Method 2 (generate) failed: {e}")
                audio_result = None
        
        # Method 3: Try using the voices API and then generate
        if audio_result is None and hasattr(elevenlabs_client, 'voices'):
            try:
                # Use text_to_speech via voices
                audio_result = elevenlabs_client.text_to_speech.convert(
                    voice_id=voice_id,
                    text=payload.text,
                    model_id=payload.model
                )
            except Exception as e:
                print(f"Method 3 (voices) failed: {e}")
                audio_result = None
        
        # Fallback: Use HTTP API directly with httpx
        if audio_result is None:
            import httpx
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": ELEVENLABS_API_KEY
            }
            data = {
                "text": payload.text,
                "model_id": payload.model
            }
            try:
                with httpx.Client() as client:
                    response = client.post(url, json=data, headers=headers)
                    response.raise_for_status()
                    audio_result = response.content
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"All TTS methods failed. Last error: {str(e)}"
                )
        
        # Handle both bytes and generator responses
        if isinstance(audio_result, bytes):
            audio_bytes = audio_result
        else:
            # Collect all audio chunks if it's a generator
            audio_bytes = b""
            for chunk in audio_result:
                if isinstance(chunk, bytes):
                    audio_bytes += chunk
                else:
                    audio_bytes += bytes(chunk)
        
        # Return as streaming response
        return StreamingResponse(
            io.BytesIO(audio_bytes), 
            media_type="audio/mpeg"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {str(e)}")
