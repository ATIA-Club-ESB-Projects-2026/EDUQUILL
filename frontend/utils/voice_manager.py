
import requests
import time
import streamlit as st
from typing import Optional, Dict, Any

# Constants
API_URL = "http://127.0.0.1:8000/api/v1"

class VoiceManager:
    """
    Handles API interactions for the Voice Assistant.
    """
    
    @staticmethod
    def process_voice(audio_bytes: bytes, session_id: str, enable_emotion: bool) -> Optional[Dict[str, Any]]:
        """
        Send audio to backend for ASR and optional emotion detection.
        """
        try:
            files = {"file": ("recording.wav", audio_bytes, "audio/wav")}
            data = {
                "session_id": session_id, 
                "enable_emotion": str(enable_emotion).lower(),
                "enable_prosody": "true"
            }
            
            start_time = time.time()
            response = requests.post(f"{API_URL}/voice/process", files=files, data=data)
            duration = (time.time() - start_time) * 1000
            
            if response.status_code != 200:
                return {"error": response.text}
            
            result = response.json()
            # Ensure processing_time exists
            if "processing_time" not in result:
                result["processing_time"] = {}
            
            # Add network round trip time roughly if not provided
            # result["processing_time"]["network_rtt"] = duration
            
            return result
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def chat_query(query: str, session_id: str, emotion: Optional[str]) -> Optional[Dict[str, Any]]:
        """
        Send text query to chat API.
        """
        try:
            payload = {
                "query": query,
                "session_id": session_id,
                "k": 3,
                "include_sources": False,
                "emotion": emotion
            }
            
            response = requests.post(f"{API_URL}/chat/query", json=payload)
            if response.status_code != 200:
                 return {"error": response.text}
            
            return response.json()
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def synthesize_speech(text: str, provider: str, voice: str) -> Optional[bytes]:
        """
        Request TTS audio.
        """
        try:
            payload = {
                "text": text, 
                "language": "en",
                "provider": provider.lower(), # "elevenlabs" or "gtts"
                "voice": voice
            }
            
            response = requests.post(f"{API_URL}/voice/synthesize", json=payload)
            if response.status_code != 200:
                print(f"TTS Error: {response.text}")
                return None
            
            return response.content
        except Exception as e:
            print(f"TTS Exception: {e}")
            return None
            
    @staticmethod
    def converse(audio_bytes: bytes, session_id: str, enable_emotion: bool, tts_provider: str, voice: str) -> Optional[Dict[str, Any]]:
        """
        Call the single-endpoint conversational loop.
        """
        try:
            files = {"file": ("recording.wav", audio_bytes, "audio/wav")}
            data = {
                "session_id": session_id,
                "enable_emotion": str(enable_emotion).lower(),
                "tts_provider": tts_provider,
                "voice_id": voice
            }
            
            start_time = time.time()
            response = requests.post(f"{API_URL}/voice/converse", files=files, data=data)
            duration = (time.time() - start_time) * 1000
            
            if response.status_code != 200:
                print(f"Converse Error: {response.text}")
                return {"error": response.text}
            
            result = response.json()
            
            # Decode audio if present
            import base64
            if "audio_base64" in result:
                result["audio_response"] = base64.b64decode(result["audio_base64"])
            
            # Ensure metrics exist
            if "metrics" not in result:
                result["metrics"] = {}
                
            return result
        except Exception as e:
            return {"error": str(e)}
