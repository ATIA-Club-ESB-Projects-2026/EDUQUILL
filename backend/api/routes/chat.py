"""
Chat/RAG API endpoints.

This module handles the main conversational chatbot functionality
using the RAG pipeline.

TODO:
- Implement POST endpoint to send messages and get responses
- Implement GET endpoint to retrieve chat history
- Implement DELETE endpoint to clear chat history
- Implement session management for conversation context
- Add streaming response support for real-time chat
- Integrate with RAG pipeline (retrieval + generation)
- Add source citation in responses
- Implement follow-up query handling with memory
"""

# from fastapi import APIRouter, Depends, HTTPException
# from backend.agents.rag_agent import RAGAgent
# from backend.schemas.chat import ChatRequest, ChatResponse, ChatHistory

# router = APIRouter(prefix="/chat", tags=["chat"])

# TODO: POST /chat/message - Send message and get AI response
# TODO: GET /chat/history/{session_id} - Get chat history for a session
# TODO: DELETE /chat/history/{session_id} - Clear chat history
# TODO: POST /chat/stream - Stream chat responses (SSE or WebSocket)
# TODO: GET /chat/sessions - Get all user chat sessions
