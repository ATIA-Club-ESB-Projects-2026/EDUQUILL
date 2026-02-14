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
    translation_router
)
from backend.services.rag_fast import init_rag

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load .env if available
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

# Middleware de debug AMÉLIORÉ
@app.middleware("http")
async def debug_errors(request, call_next):
    """
    Middleware de debug qui capture et affiche toutes les erreurs.
    """
    try:
        print(f"\n🔵 REQUEST: {request.method} {request.url}")
        response = await call_next(request)
        print(f"🟢 RESPONSE: {response.status_code}")
        
        # Si erreur 500, essayer de lire le body
        if response.status_code == 500:
            print("⚠️ ERREUR 500 DÉTECTÉE - Tentative de lecture du body...")
            try:
                import json
                body = b""
                async for chunk in response.body_iterator:
                    body += chunk
                print(f"📄 Response body: {body.decode()}")
                
                # Recréer la réponse
                from starlette.responses import Response
                return Response(
                    content=body,
                    status_code=500,
                    headers=dict(response.headers),
                    media_type=response.media_type
                )
            except Exception as e:
                print(f"❌ Impossible de lire le body: {e}")
        
        return response
        
    except Exception as e:
        print(f"\n{'='*80}")
        print(f"🔴 ERREUR CRITIQUE DANS LE MIDDLEWARE")
        print(f"{'='*80}")
        print(f"Type: {type(e).__name__}")
        print(f"Message: {str(e)}")
        print(f"\nTraceback complet:")
        print(traceback.format_exc())
        print(f"{'='*80}\n")
        
        return JSONResponse(
            status_code=500,
            content={
                "detail": str(e),
                "type": type(e).__name__,
                "traceback": traceback.format_exc().split('\n')
            }
        )

# Configure CORS
origins = [
    "http://localhost:8501",
    "http://127.0.0.1:8501",
    "http://localhost:8502",
    "http://127.0.0.1:8502",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router, prefix="/api/v1", tags=["chat"])
app.include_router(documents_router, prefix="/api/v1", tags=["documents"])
app.include_router(voice_router, prefix="/api/v1", tags=["voice"])
app.include_router(translation_router, prefix="/api/v1", tags=["translation"])

# Initialize RAG components once at startup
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)