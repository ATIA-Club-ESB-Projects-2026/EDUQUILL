# API routes package initialization
from backend.api.routes.chat import router as chat_router
from backend.api.routes.documents import router as documents_router
from backend.api.routes.voice import router as voice_router
from backend.api.routes.translation import router as translation_router  # Ajouté

__all__ = [
    "chat_router",
    "documents_router", 
    "voice_router",
    "translation_router",  # Ajouté
]