"""
Chat/RAG API endpoints.

This module handles the main conversational chatbot functionality
using the RAG pipeline.
"""

from fastapi import APIRouter, HTTPException

from backend.schemas.chat import ChatRequest, ChatResponse, ChatResponseSource
from backend.services.retrieval import rag_answer
from backend.core.memory import add_message, get_history, clear_memory

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/query", response_model=ChatResponse)
async def chat_query(payload: ChatRequest):
    """
    Send a message to EduQuill and get a RAG-powered response.
    
    This endpoint:
    1. Retrieves relevant documents from the knowledge base
    2. Generates an answer using the LLM with context
    3. Saves the conversation to memory if session_id is provided
    4. Returns the answer with source citations
    """
    try:
        answer, data = await rag_answer(
            query=payload.query, 
            k=payload.k, 
            session_id=payload.session_id,
            model=payload.model,
            provider_type=payload.provider_type,
            api_key=payload.api_key,
            doc_type="course_material",
        )

        # Save conversation history if session_id is provided
        if payload.session_id:
            add_message(payload.session_id, payload.query, answer)

        # Format sources
        sources = []
        if payload.include_sources:
            for text, meta, score in zip(
                data["docs"], data["metadatas"], data["scores"]
            ):
                sources.append(
                    ChatResponseSource(
                        doc_id=meta.get("doc_id", ""),
                        title=meta.get("title", ""),
                        chunk_index=meta.get("chunk_index", -1),
                        text=text,
                        score=float(score),
                    )
                )

        return ChatResponse(
            answer=answer, 
            sources=sources,
            session_id=payload.session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}")
async def get_chat_history(session_id: str):
    """
    Get chat history for a session.
    
    Returns list of (user_message, assistant_message) pairs.
    """
    try:
        history = get_history(session_id)
        return {
            "session_id": session_id,
            "messages": [
                {"user": user_msg, "assistant": assistant_msg}
                for user_msg, assistant_msg in history
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history/{session_id}")
async def clear_chat_history(session_id: str):
    """
    Clear chat history for a session.
    """
    try:
        clear_memory(session_id)
        return {"message": f"Chat history cleared for session {session_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
