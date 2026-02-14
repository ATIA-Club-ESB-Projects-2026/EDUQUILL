"""
Translation Schemas.

Pydantic models for translation-related data validation.

TODO:
- Define TranslationRequest schema
- Define TranslationResponse schema
- Define LanguageDetection schema
- Add validation rules
"""

# from pydantic import BaseModel, Field
# from typing import Optional, List
# from datetime import datetime

# class TranslationRequest(BaseModel):
#     """Schema for translation request."""
#     text: str
#     source_language: Optional[str] = None  # auto-detect if None
#     target_language: str
#     preserve_formatting: bool = True

# class TranslationResponse(BaseModel):
#     """Schema for translation response."""
#     translated_text: str
#     source_language: str
#     target_language: str
#     confidence: Optional[float] = None

# class LanguageDetectionRequest(BaseModel):
#     """Schema for language detection request."""
#     text: str

# class LanguageDetectionResponse(BaseModel):
#     """Schema for language detection response."""
#     detected_language: str
#     confidence: float
#     alternatives: Optional[List[Dict[str, float]]] = None

# class SupportedLanguage(BaseModel):
#     """Schema for supported language."""
#     code: str
#     name: str
#     native_name: str

# class SupportedLanguagesResponse(BaseModel):
#     """Schema for supported languages response."""
#     languages: List[SupportedLanguage]

# class ConversationTranslationRequest(BaseModel):
#     """Schema for translating entire conversation."""
#     session_id: str
#     target_language: str

# TODO: Add more translation-related schemas as needed
# TODO: Add validation rules
# TODO: Add documentation strings
"""
Translation schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class LanguageDetectionRequest(BaseModel):
    """Request model for language detection."""
    text: str = Field(..., description="Text to detect language for", min_length=1)


class LanguageDetectionResponse(BaseModel):
    """Response model for language detection."""
    detected_lang: str
    confidence: float
    alternatives: Optional[List[Dict[str, Any]]] = None


class TranslationRequest(BaseModel):
    """Request model for text translation."""
    text: str = Field(..., min_length=1)
    source_lang: Optional[str] = None
    target_lang: str
    preserve_formatting: bool = True


class TranslationResponse(BaseModel):
    """Response model for text translation."""
    original_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    confidence: Optional[float] = None


class ChatTranslationRequest(BaseModel):
    """Request model for chat message translation."""
    query: str = Field(..., min_length=1)
    session_id: str = Field(default="default")
    user_lang: Optional[str] = None  # Auto-detect si None
    k: int = Field(default=5, ge=1, le=20)
    model: str = Field(default="llama3")
    provider_type: str = Field(default="ollama")
    api_key: Optional[str] = None
    
    class Config:
        # Permettre des champs supplémentaires
        extra = "allow"


class ChatTranslationResponse(BaseModel):
    """Response model for translated chat."""
    original_query: str
    response: str
    sources: List[Dict[str, Any]] = []
    session_id: str
    user_lang: str
    needs_translation: bool = False
    translated_query: Optional[str] = None
    original_response: Optional[str] = None
    
    class Config:
        # Permettre des champs supplémentaires
        extra = "allow"