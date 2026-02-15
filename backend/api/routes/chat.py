"""
Chat/RAG API endpoints.

This module handles the main conversational chatbot functionality
using the RAG pipeline.
"""

import re
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional

from backend.schemas.chat import ChatRequest, ChatResponse, ChatResponseSource
from backend.services.retrieval import rag_answer
from backend.core.memory import add_message, get_history, clear_memory
from backend.core.auth import get_optional_user
from backend.models.database import User
from backend.services.activity_tracker import track

router = APIRouter(prefix="/chat", tags=["chat"])


def _extract_topic(query: str) -> Optional[str]:
    """
    Fast, lightweight topic extraction from a user query.

    Tries a few heuristic patterns common in educational questions.
    Returns a short topic string or None.
    """
    q = query.strip()
    if not q:
        return None

    # "what is X", "explain X", "define X", "tell me about X"
    m = re.search(
        r"(?:what\s+is|explain|define|tell\s+me\s+about|describe|how\s+does|how\s+do|how\s+to)\s+(.+?)[\?\.]?$",
        q, re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()[:80]

    # "… about X" / "… regarding X" / "… related to X"
    m = re.search(r"(?:about|regarding|related\s+to|concerning)\s+(.+?)[\?\.]?$", q, re.IGNORECASE)
    if m:
        return m.group(1).strip()[:80]

    # Fallback: first 60 chars of the query itself (acts as a rough topic)
    return q[:60]


@router.post("/query", response_model=ChatResponse)
async def chat_query(payload: ChatRequest, user: Optional[User] = Depends(get_optional_user)):
    """
    Send a message to EduQuill and get a RAG-powered response.
    
    This endpoint:
    1. Retrieves relevant documents from the knowledge base
    2. Generates an answer using the LLM with context
    3. Saves the conversation to memory if session_id is provided
    4. Returns the answer with source citations
    """
    answer = ""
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
    finally:
        # Track activity for logged-in students
        if user and user.role == "student" and answer:
            track(
                user_id=user.id,
                feature="chat",
                action="query",
                topic=_extract_topic(payload.query),
                detail={"query": payload.query, "answer_len": len(answer)},
            )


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
