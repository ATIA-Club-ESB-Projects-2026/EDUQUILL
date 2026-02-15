"""
Main FastAPI application entry point.

This file initializes the FastAPI application, sets up middleware,
includes all routers, and configures CORS settings.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import traceback
import logging

from backend.api.routes import (
    chat_router,
    documents_router,
    voice_router,
    translation_router,
    auth_router,
    teacher_router,
    recommendations_router,
    student_dashboard_router,
    quiz_router,
    assessment_router,
)
from backend.api.routes import study_plan

from backend.services.rag_fast import init_rag
from backend.models.database import init_db

try:
    from backend.services.rag_fast import warmup_ollama
except ImportError:
    warmup_ollama = None

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load .env if available
try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except Exception:
    pass

# Initialize FastAPI application
app = FastAPI(
    title="EduQuill API",
    description="AI-powered learning companion for students and teachers",
    version="1.0.0"
)

# Configure CORS settings
origins = ["*"]  # Allow all origins in development

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api/v1", tags=["authentication"])
app.include_router(chat_router, prefix="/api/v1", tags=["chat"])
app.include_router(documents_router, prefix="/api/v1", tags=["documents"])
app.include_router(voice_router, prefix="/api/v1", tags=["voice"])
app.include_router(translation_router, prefix="/api/v1", tags=["translation"])
app.include_router(study_plan.router, prefix="/api/v1", tags=["study-plan"])
app.include_router(teacher_router, prefix="/api/v1", tags=["teacher"])
app.include_router(recommendations_router, prefix="/api/v1", tags=["recommendations"])
app.include_router(student_dashboard_router, prefix="/api/v1", tags=["student-dashboard"])
app.include_router(quiz_router, prefix="/api/v1", tags=["quiz"])
app.include_router(assessment_router, prefix="/api/v1", tags=["assessment"])

# Initialize database tables & RAG components once at startup
init_db()
init_rag()
if warmup_ollama:
    warmup_ollama()

@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "message": "Welcome to EduQuill API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)