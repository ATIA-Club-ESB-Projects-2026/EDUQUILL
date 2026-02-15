"""
Translation and Multilingual Support API endpoints.

This module handles multilingual support and translation services.

TODO:
- Implement POST endpoint to translate text
- Implement GET endpoint to get supported languages
- Implement automatic language detection
- Add support for translating chat conversations
- Integrate with translation services (Google Translate, DeepL, etc.)
- Implement language preference management
"""

# from fastapi import APIRouter, Depends, HTTPException
# from backend.agents.translation_agent import TranslationAgent
# from backend.schemas.translation import TranslationRequest, TranslationResponse

# router = APIRouter(prefix="/translation", tags=["translation"])

# TODO: POST /translation/translate - Translate text
# TODO: POST /translation/detect - Detect language
# TODO: GET /translation/languages - Get supported languages
# TODO: POST /translation/chat - Translate entire chat conversation
# TODO: PUT /translation/preferences - Update language preferences
"""
Translation API endpoints.
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import logging

from backend.schemas.translation import (
    LanguageDetectionRequest,
    LanguageDetectionResponse,
    TranslationRequest,
    TranslationResponse,
    ChatTranslationRequest,
    ChatTranslationResponse
)
from backend.agents.translation_agent import TranslationAgent, multilingual_chat
from backend.core.auth import get_optional_user
from backend.models.database import User
from backend.services.activity_tracker import track

# Configure logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/translation", tags=["translation"])

# Initialize translation agent ONCE at module level
translation_agent = TranslationAgent()


@router.post("/detect", response_model=LanguageDetectionResponse)
async def detect_language(
    request: LanguageDetectionRequest,
    current_user = None
):
    """Detect the language of input text."""
    try:
        result = await translation_agent.detect_language(request.text)
        return LanguageDetectionResponse(**result)
    except Exception as e:
        logger.error(f"Detection error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/translate", response_model=TranslationResponse)
async def translate_text(
    request: TranslationRequest,
    current_user = None
):
    """Translate text from source to target language."""
    try:
        result = await translation_agent.translate(
            text=request.text,
            source_lang=request.source_lang,
            target_lang=request.target_lang
        )
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        return TranslationResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Translation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat")
async def multilingual_chat_endpoint(
    request: ChatTranslationRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Multilingual chat endpoint.
    IMPORTANT: Ne pas utiliser response_model pour éviter les problèmes de validation.
    """
    try:
        logger.info(f"📥 Received chat request: {request.query[:50]}...")
        
        # Appeler l'agent
        result = await translation_agent.process_multilingual_query(
            query=request.query,
            session_id=request.session_id,
            user_lang=request.user_lang,
            k=request.k,
            model=request.model,
            provider_type=request.provider_type,
            api_key=request.api_key
        )
        
        logger.info(f"✅ Agent returned result successfully")

        # Track activity for logged-in students
        if current_user and current_user.role == "student":
            track(
                user_id=current_user.id,
                feature="translation",
                action="translate",
                detail={
                    "query": request.query,
                    "user_lang": getattr(result, "user_lang", request.user_lang) if not isinstance(result, dict) else result.get("user_lang", request.user_lang),
                },
            )
        
        # Retourner directement le résultat (déjà nettoyé dans l'agent)
        return result
        
    except Exception as e:
        logger.error(f"❌ Chat endpoint error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__
            }
        )


@router.get("/languages")
async def get_supported_languages(current_user = None):
    """Get list of supported languages."""
    try:
        return {
            "languages": translation_agent.translation_service.get_supported_languages()
        }
    except Exception as e:
        logger.error(f"Languages error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect-and-translate")
async def detect_and_translate(
    text: str,
    target_lang: str,
    current_user = None
):
    """Convenience endpoint: detect language and translate in one call."""
    try:
        # Detect language
        detection = await translation_agent.detect_language(text)
        source_lang = detection['detected_lang']
        
        # Translate
        result = await translation_agent.translate(
            text=text,
            source_lang=source_lang,
            target_lang=target_lang
        )
        
        return {
            **result,
            "detection_confidence": detection['confidence']
        }
    except Exception as e:
        logger.error(f"Detect-and-translate error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))