# API routes package initialization
from backend.api.routes.chat import router as chat_router
from backend.api.routes.documents import router as documents_router
from backend.api.routes.voice import router as voice_router
from backend.api.routes.translation import router as translation_router
from backend.api.routes.auth import router as auth_router
from backend.api.routes.teacher import router as teacher_router
from backend.api.routes.recommendations import router as recommendations_router
from backend.api.routes.student_dashboard import router as student_dashboard_router
from backend.api.routes.quiz import router as quiz_router
from backend.api.routes.assessment import router as assessment_router

__all__ = [
    "chat_router",
    "documents_router",
    "voice_router",
    "translation_router",
    "auth_router",
    "teacher_router",
    "recommendations_router",
    "student_dashboard_router",
    "quiz_router",
    "assessment_router",
]