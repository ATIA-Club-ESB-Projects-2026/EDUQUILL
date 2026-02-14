"""
API Client Utility.
This module handles all API communication with the FastAPI backend.
"""
import requests
from typing import Dict, List, Optional, Any
import streamlit as st
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_BASE = "http://localhost:8000"


class APIClient:
    """Client for communicating with the FastAPI backend."""

    def __init__(self, base_url: str = API_BASE):
        """
        Initialize API client.
        
        Args:
            base_url: Base URL of the backend API
        """
        self.base_url = base_url
        self.session = requests.Session()
        # Timeout pour éviter les blocages
        self.timeout = 120  # 2 minutes

    def _get_headers(self) -> Dict[str, str]:
        """Get headers with authentication token."""
        headers = {"Content-Type": "application/json"}
        if 'access_token' in st.session_state:
            headers["Authorization"] = f"Bearer {st.session_state.access_token}"
        return headers

    # Chat endpoints
    def send_message(
        self,
        message: str,
        session_id: Optional[str] = None,
        k: int = 5,
        model: str = "llama3",
        provider_type: str = "ollama",
        api_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send message to chat API.
        
        Args:
            message: User's question
            session_id: Session ID for conversation memory
            k: Number of documents to retrieve
            model: LLM model name
            provider_type: LLM provider (ollama or groq)
            api_key: Optional API key for cloud providers
            
        Returns:
            Response with answer and sources
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/v1/chat/query",
                json={
                    "query": message,
                    "session_id": session_id,
                    "k": k,
                    "model": model,
                    "provider_type": provider_type,
                    "api_key": api_key if provider_type == "groq" and api_key else None,
                    "include_sources": True
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Chat error: {e}")
            return {
                "error": str(e),
                "answer": f"Error: {str(e)}",
                "sources": []
            }

    def get_chat_history(self, session_id: str) -> Dict[str, Any]:
        """Get chat history for a session."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/chat/history/{session_id}",
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"History error: {e}")
            return {"error": str(e), "messages": []}

    def clear_chat_history(self, session_id: str) -> Dict[str, Any]:
        """Clear chat history for a session."""
        try:
            response = self.session.delete(
                f"{self.base_url}/api/v1/chat/history/{session_id}",
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Clear history error: {e}")
            return {"error": str(e)}

    # Document endpoints
    def upload_document(self, file) -> Dict[str, Any]:
        """
        Upload a document to the knowledge base.
        
        Args:
            file: File object to upload
            
        Returns:
            Response with doc_id and filename
        """
        try:
            files = {"file": (file.name, file.getvalue(), "application/pdf")}
            response = self.session.post(
                f"{self.base_url}/api/v1/documents/upload",
                files=files,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Upload error: {e}")
            return {"error": str(e)}

    def list_documents(self) -> Dict[str, Any]:
        """List all documents in the knowledge base."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/documents/",
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"List documents error: {e}")
            return {"error": str(e), "documents": [], "total": 0}

    def delete_document(self, doc_id: str) -> Dict[str, Any]:
        """Delete a document from the knowledge base."""
        try:
            response = self.session.delete(
                f"{self.base_url}/api/v1/documents/{doc_id}",
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Delete document error: {e}")
            return {"error": str(e)}

    # Health check
    def health_check(self) -> bool:
        """Check if the backend is running."""
        try:
            response = self.session.get(
                f"{self.base_url}/health",
                timeout=5
            )
            return response.status_code == 200
        except requests.RequestException:
            return False

    # Translation endpoints
    def detect_language(self, text: str) -> Dict[str, Any]:
        """
        Detect language of text.
        
        Args:
            text: Text to detect language for
            
        Returns:
            Dictionary with detected language and confidence
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/v1/translation/detect",
                json={"text": text},
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Language detection error: {e}")
            return {
                "error": str(e),
                "detected_lang": "en",
                "confidence": 0.5
            }

    def translate_text(
        self,
        text: str,
        target_lang: str,
        source_lang: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Translate text to target language.
        
        Args:
            text: Text to translate
            target_lang: Target language code
            source_lang: Source language (auto-detect if None)
            
        Returns:
            Dictionary with original and translated text
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/v1/translation/translate",
                json={
                    "text": text,
                    "source_lang": source_lang,
                    "target_lang": target_lang,
                    "preserve_formatting": True
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Translation error: {e}")
            return {
                "error": str(e),
                "original_text": text,
                "translated_text": text,
                "source_lang": source_lang or "unknown",
                "target_lang": target_lang
            }

    def multilingual_chat(
        self,
        query: str,
        session_id: Optional[str] = None,
        user_lang: Optional[str] = None,
        k: int = 5,
        model: str = "llama3",
        provider_type: str = "ollama",
        api_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send message to multilingual chat API.
        
        Args:
            query: User's question
            session_id: Session identifier
            user_lang: User's language (auto-detect if None)
            k: Number of documents to retrieve
            model: LLM model name
            provider_type: LLM provider
            api_key: API key for cloud providers
            
        Returns:
            Dictionary with response and metadata
        """
        try:
            # Construire le payload
            payload = {
                "query": query,
                "session_id": session_id or "default",
                "k": k,
                "model": model,
                "provider_type": provider_type,
            }
            
            # Ajouter user_lang seulement s'il est fourni
            if user_lang:
                payload["user_lang"] = user_lang
            
            # Ajouter api_key seulement pour Groq
            if provider_type == "groq" and api_key:
                payload["api_key"] = api_key
            
            logger.info(f"🚀 Sending request to /translation/chat")
            logger.info(f"Payload: {payload}")
            
            # Envoyer la requête
            response = self.session.post(
                f"{self.base_url}/api/v1/translation/chat",
                json=payload,
                timeout=300
            )
            
            logger.info(f"📥 Response status: {response.status_code}")
            
            # Vérifier le statut
            response.raise_for_status()
            
            # Parser la réponse JSON
            result = response.json()
            logger.info(f"✅ Successfully parsed JSON response")
            
            return result
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"❌ HTTP Error: {e}")
            logger.error(f"Response status: {e.response.status_code if e.response else 'N/A'}")
            logger.error(f"Response text: {e.response.text if e.response else 'N/A'}")
            
            return {
                "error": str(e),
                "original_query": query,
                "response": f"Erreur HTTP {e.response.status_code if e.response else 'inconnue'}: {str(e)}",
                "sources": [],
                "session_id": session_id or "default",
                "user_lang": user_lang or "en",
                "needs_translation": False
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Request Error: {e}")
            
            return {
                "error": str(e),
                "original_query": query,
                "response": f"Erreur de connexion: {str(e)}",
                "sources": [],
                "session_id": session_id or "default",
                "user_lang": user_lang or "en",
                "needs_translation": False
            }
            
        except Exception as e:
            logger.error(f"❌ Unexpected Error: {e}", exc_info=True)
            
            return {
                "error": str(e),
                "original_query": query,
                "response": f"Erreur inattendue: {str(e)}",
                "sources": [],
                "session_id": session_id or "default",
                "user_lang": user_lang or "en",
                "needs_translation": False
            }

    def get_supported_languages(self) -> Dict[str, Any]:
        """Get list of supported languages."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/translation/languages",
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Supported languages error: {e}")
            return {
                "error": str(e),
                "languages": {"en": "English"}
            }


# Singleton instance
_client: Optional[APIClient] = None


def get_api_client() -> APIClient:
    """Get or create the API client singleton."""
    global _client
    if _client is None:
        _client = APIClient()
    return _client


    
#     def text_to_speech(self, text: str, language: str = "en") -> bytes:
#         """Convert text to speech."""
#         pass

# TODO: Implement all API methods
# TODO: Add error handling and logging
# TODO: Implement retry logic with exponential backoff
# TODO: Add request timeout configuration
# TODO: Implement response caching where appropriate
