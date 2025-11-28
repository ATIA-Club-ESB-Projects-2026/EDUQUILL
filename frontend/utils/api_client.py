"""
API Client Utility.

This module handles all API communication with the FastAPI backend.
"""

import requests
from typing import Dict, List, Optional, Any
import streamlit as st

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
                }
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"error": str(e), "answer": f"Error: {str(e)}", "sources": []}
    
    def get_chat_history(self, session_id: str) -> Dict[str, Any]:
        """Get chat history for a session."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/chat/history/{session_id}"
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"error": str(e), "messages": []}
    
    def clear_chat_history(self, session_id: str) -> Dict[str, Any]:
        """Clear chat history for a session."""
        try:
            response = self.session.delete(
                f"{self.base_url}/api/v1/chat/history/{session_id}"
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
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
                files=files
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"error": str(e)}
    
    def list_documents(self) -> Dict[str, Any]:
        """List all documents in the knowledge base."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/documents/"
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"error": str(e), "documents": [], "total": 0}
    
    def delete_document(self, doc_id: str) -> Dict[str, Any]:
        """Delete a document from the knowledge base."""
        try:
            response = self.session.delete(
                f"{self.base_url}/api/v1/documents/{doc_id}"
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"error": str(e)}
    
    # Health check
    def health_check(self) -> bool:
        """Check if the backend is running."""
        try:
            response = self.session.get(f"{self.base_url}/health")
            return response.status_code == 200
        except requests.RequestException:
            return False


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
