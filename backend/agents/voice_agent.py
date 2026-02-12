"""
Voice Agent.

This module implements the main Voice Agent which serves as an orchestrator
combining Speech-to-Text (ASR), Thinking (RAG/LLM), and Text-to-Speech (TTS).
"""

import time
import asyncio
import os
import re
import logging
from typing import Dict, Any, Optional

from backend.agents.base_agent import BaseAgent
from backend.agents.rag_agent import RAGAgent
from backend.services.audio_pipeline import audio_pipeline, AudioConfig
from backend.services.voice_utils import synthesize_speech
from backend.schemas.voice import TTSRequest

logger = logging.getLogger("voice_agent")

# Default LLM provider for voice — prefer Groq (cloud, fast) over Ollama (local)
VOICE_LLM_PROVIDER = os.getenv("VOICE_LLM_PROVIDER", "groq")
VOICE_LLM_MODEL = os.getenv("VOICE_LLM_MODEL", "llama-3.1-8b-instant")
VOICE_GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

class VoiceAgent(BaseAgent):
    """
    Orchestrator Agent for voice-based interactions.
    
    Flow:
    1. Receive Audio
    2. Transcribe & Analyze (ASR + Prosody) -> AudioPipeline
    3. Generate Response (RAG) -> RAGAgent
    4. Synthesize Speech (TTS) -> VoiceUtils
    """
    
    def __init__(self, rag_agent: Optional[RAGAgent] = None):
        """
        Initialize voice agent.
        """
        super().__init__(name="Voice Agent", description="Voice Orchestrator")
        self.rag_agent = rag_agent or RAGAgent()

    async def run(self, input_data: Dict) -> Dict:
        """
        Run the voice agent wrapper for BaseAgent interface.
        """
        return await self.converse(
            audio_path=input_data.get("audio_path"),
            session_id=input_data.get("session_id"),
            tts_provider=input_data.get("tts_provider", "elevenlabs"),
            voice_id=input_data.get("voice_id", "Elli")
        )
        
    async def converse(
        self, 
        audio_path: str, # Path to temporary audio file
        session_id: str,
        tts_provider: str = "elevenlabs",
        voice_id: str = "Elli"
    ) -> Dict[str, Any]:
        """
        Run the full conversation loop.
        
        Returns:
            Dict containing:
            - user_text: Transcribed text
            - assistant_text: Generated answer
            - audio_response: TTS audio bytes
            - metrics: Performance data
        """
        t_start = time.time()
        metrics = {}
        
        # 1. PROCESS AUDIO (ASR + Prosody)
        # ---------------------------------------------------------
        cfg = AudioConfig(enable_prosody=True)
        
        # Run ASR pipeline (synchronous CPU bound, run in executor if needed, 
        # but faster-whisper releases GIL well)
        user_state = audio_pipeline.build_user_state(
            audio=audio_path,
            sr=16000,
            session_id=session_id,
            cfg=cfg
        )
        
        user_text = user_state.get("text", "")
        processing_time = user_state.get("processing_time", {})
        metrics.update(processing_time)
        
        paralinguistics = user_state.get("paralinguistics", {})
        
        if not user_text:
            return {
                "error": "No speech detected", 
                "metrics": metrics
            }

        # 2. GENERATE RESPONSE (RAG)
        # ---------------------------------------------------------
        t_rag = time.time()
        
        rag_input = {
            "query": user_text,
            "session_id": session_id,
            "k": 3,
            "include_sources": False,
            "provider_type": VOICE_LLM_PROVIDER,
            "model": VOICE_LLM_MODEL,
            "api_key": VOICE_GROQ_API_KEY or None,
        }
        
        try:
            rag_result = await self.rag_agent.run(rag_input)
            assistant_text = rag_result.get("response", "I'm not sure how to respond.")
        except Exception as e:
            logger.warning("RAG with %s failed (%s), trying fallback...", VOICE_LLM_PROVIDER, e)
            # Fallback: try the other provider
            fallback_provider = "groq" if VOICE_LLM_PROVIDER == "ollama" else "ollama"
            fallback_model = "llama-3.1-8b-instant" if fallback_provider == "groq" else "mistral:7b-instruct-q4_K_M"
            rag_input["provider_type"] = fallback_provider
            rag_input["model"] = fallback_model
            try:
                rag_result = await self.rag_agent.run(rag_input)
                assistant_text = rag_result.get("response", "I'm not sure how to respond.")
            except Exception as e2:
                logger.error("Both LLM providers failed: %s", e2)
                assistant_text = "I'm sorry, I'm having trouble generating a response right now. Please try again."
        
        metrics["rag"] = (time.time() - t_rag) * 1000

        # 3. SYNTHESIZE SPEECH (TTS)
        # ---------------------------------------------------------
        t_tts = time.time()

        def _prepare_tts_text(text: str) -> str:
            """Trim text for faster TTS while preserving sentence boundaries."""
            max_chars = int(os.getenv("TTS_MAX_CHARS", "350"))
            max_sentences = int(os.getenv("TTS_MAX_SENTENCES", "2"))
            cleaned = " ".join(text.split())
            if not cleaned:
                return cleaned
            # Split on sentence endings.
            parts = [p for p in re.split(r"(?<=[.!?])\s+", cleaned) if p]
            if parts:
                trimmed = " ".join(parts[:max_sentences])
            else:
                trimmed = cleaned
            if len(trimmed) > max_chars:
                trimmed = trimmed[:max_chars].rsplit(" ", 1)[0].rstrip()
            return trimmed

        tts_text = _prepare_tts_text(assistant_text)

        # Default to gTTS if ElevenLabs key is not configured
        if tts_provider == "elevenlabs":
            from backend.services.voice_utils import ELEVENLABS_API_KEY, elevenlabs_client
            if not elevenlabs_client:
                logger.info("ElevenLabs not configured, falling back to gTTS")
                tts_provider = "gtts"
        
        tts_model = (
            os.getenv("ELEVENLABS_MODEL", "eleven_turbo_v2")
            if tts_provider == "elevenlabs"
            else "eleven_multilingual_v2"
        )
        
        tts_payload = TTSRequest(
            text=tts_text,
            language="en",
            voice=voice_id,
            provider=tts_provider,
            model=tts_model
        )
        
        try:
            # synthesize_speech returns a StreamingResponse
            # We need the bytes for the frontend to play immediately
            stream_resp = await synthesize_speech(tts_payload)
            
            # Read all bytes from the iterator
            audio_bytes = b""
            async for chunk in stream_resp.body_iterator:
                if isinstance(chunk, bytes):
                    audio_bytes += chunk
                else:
                    audio_bytes += bytes(chunk)
                    
        except Exception as e:
            print(f"TTS Failed: {e}")
            audio_bytes = None
            metrics["tts_error"] = str(e)

        metrics["tts"] = (time.time() - t_tts) * 1000
        metrics["total_conversation"] = (time.time() - t_start) * 1000
        
        return {
            "user_text": user_text,
            "assistant_text": assistant_text,
            "audio_response": audio_bytes,
            "metrics": metrics,
            "paralinguistics": paralinguistics
        }
