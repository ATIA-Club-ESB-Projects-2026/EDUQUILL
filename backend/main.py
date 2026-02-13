"""
Main FastAPI application entry point.

This file initializes the FastAPI application, sets up middleware,
includes all routers, and configures CORS settings.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import chat, documents, study_plan

try:
    from backend.api.routes import voice
except ImportError:
    voice = None

try:
    from backend.services.rag_fast import init_rag
except ImportError:
    init_rag = None

# Load .env if available (keep optional to avoid hard dependency).
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# Initialize FastAPI application
app = FastAPI(
    title="EduQuill API",
    description="AI-powered learning companion for students and teachers",
    version="1.0.0"
)

# Configure CORS settings
origins = [
    "http://localhost:8501",     # Streamlit default port
    "http://127.0.0.1:8501",
    "http://localhost:5173",     # Vite/React default port
    "http://127.0.0.1:5173",
    "http://localhost:3000",     # Next.js default port
    "http://127.0.0.1:3000",
    "http://localhost:8010",     # Alternate backend port
    "http://127.0.0.1:8010",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router, prefix="/api/v1", tags=["chat"])
app.include_router(documents.router, prefix="/api/v1", tags=["documents"])
app.include_router(study_plan.router, prefix="/api/v1", tags=["study-plan"])
if voice:
    app.include_router(voice.router, prefix="/api/v1", tags=["voice"])

# Initialize RAG components once at startup
if init_rag:
    init_rag()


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


# Run with: uvicorn backend.main:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
