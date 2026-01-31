"""
Voice Agent.

This module implements the main Voice Agent which serves as an orchestrator
combining Speech-to-Text (ASR), Thinking (RAG/LLM), and Text-to-Speech (TTS).
"""

import time
import asyncio
from typing import Dict, Any, Optional, Tuple

from backend.agents.base_agent import BaseAgent
from backend.agents.rag_agent import RAGAgent
from backend.services.audio_pipeline import audio_pipeline, AudioConfig
from backend.services.voice_utils import synthesize_speech
from backend.schemas.voice import TTSRequest, VoiceProcessResponse

class VoiceAgent(BaseAgent):
    """
    Orchestrator Agent for voice-based interactions.
    
    Flow:
    1. Receive Audio
    2. Transcribe & Analyze (ASR + Emotion) -> AudioPipeline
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
            enable_emotion=input_data.get("enable_emotion", True),
            tts_provider=input_data.get("tts_provider", "elevenlabs"),
            voice_id=input_data.get("voice_id", "Elli")
        )
        
    async def converse(
        self, 
        audio_path: str, # Path to temporary audio file
        session_id: str,
        enable_emotion: bool = True,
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
            - metrics: Performance and emotion data
        """
        t_start = time.time()
        metrics = {}
        
        # 1. PROCESS AUDIO (ASR + Emotion)
        # ---------------------------------------------------------
        cfg = AudioConfig(
            enable_emotion=enable_emotion,
            enable_prosody=True,
            model_size="tiny",
            device="cpu"
        )
        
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
        emotion_data = paralinguistics.get("emotion", {})
        detected_emotion = emotion_data.get("label") if emotion_data else None
        
        if not user_text:
            return {
                "error": "No speech detected", 
                "metrics": metrics
            }

        # 2. GENERATE RESPONSE (RAG)
        # ---------------------------------------------------------
        t_rag = time.time()
        
        # Pass emotion to RAG for context-aware answering
        # We can append it to the query or handle it in RAGAgent.
        # RAGAgent currently accepts 'emotion' in input_data
        
        rag_input = {
            "query": user_text,
            "session_id": session_id,
            "k": 3,
            "include_sources": False, # Voice doesn't need sources usually
            "emotion": detected_emotion
        }
        
        rag_result = await self.rag_agent.run(rag_input)
        assistant_text = rag_result.get("response", "I'm not sure how to respond.")
        
        metrics["rag"] = (time.time() - t_rag) * 1000

        # 3. SYNTHESIZE SPEECH (TTS)
        # ---------------------------------------------------------
        t_tts = time.time()
        
        tts_payload = TTSRequest(
            text=assistant_text,
            language="en",
            voice=voice_id,
            provider=tts_provider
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
