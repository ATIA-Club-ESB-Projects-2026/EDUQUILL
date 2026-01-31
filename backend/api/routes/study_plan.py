"""
Study Plan API Routes.

This module provides endpoints for the Study Plan Agent.
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/study-plan", tags=["study-plan"])


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str
    session_id: Optional[str] = None
    user_id: str = "default"
    model: str = "llama-3.1-8b-instant"
    provider_type: str = "groq"
    api_key: Optional[str] = None
    uploaded_resources: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str
    session_id: str
    info_complete: bool = False
    collected_info: Dict[str, Any] = {}


class GenerateRequest(BaseModel):
    """Generate plan request model."""
    user_id: str = "default"
    session_id: Optional[str] = None
    topics: list = []
    availability: Dict[str, list] = {}
    target_date: Optional[str] = None
    session_duration: int = 60
    include_breaks: bool = True
    include_review_sessions: bool = True
    exams: list = []
    school_schedule: Optional[Dict] = None
    model: str = "llama-3.1-8b-instant"
    provider_type: str = "groq"
    api_key: Optional[str] = None


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the Study Plan Agent.
    
    This endpoint handles conversational interactions for gathering
    student information and preferences.
    """
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        result = await agent.process({
            "action": "chat",
            "message": request.message,
            "session_id": request.session_id,
            "user_id": request.user_id,
            "model": request.model,
            "provider_type": request.provider_type,
            "api_key": request.api_key,
            "uploaded_resources": request.uploaded_resources
        })
        
        return ChatResponse(
            response=result.get("response", ""),
            session_id=result.get("session_id", ""),
            info_complete=result.get("info_complete", False),
            collected_info=result.get("collected_info", {})
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate")
async def generate_plan(request: GenerateRequest):
    """
    Generate a study plan using OR-Tools optimization.
    """
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        result = await agent.process({
            "action": "generate_plan",
            "user_id": request.user_id,
            "session_id": request.session_id,
            "topics": request.topics,
            "availability": request.availability,
            "target_date": request.target_date,
            "session_duration": request.session_duration,
            "include_breaks": request.include_breaks,
            "include_review_sessions": request.include_review_sessions,
            "exams": request.exams,
            "school_schedule": request.school_schedule,
            "model": request.model,
            "provider_type": request.provider_type,
            "api_key": request.api_key
        })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """Get information about a planning session."""
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        if session_id in agent._conversation_states:
            state = agent._conversation_states[session_id]
            return {
                "session_id": session_id,
                "collected_info": state.get("collected_info", {}),
                "info_complete": all([
                    state.get("curriculum_topics"),
                    state.get("target_date"),
                    state.get("availability")
                ])
            }
        else:
            raise HTTPException(status_code=404, detail="Session not found")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a planning session."""
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        if session_id in agent._conversation_states:
            del agent._conversation_states[session_id]
            return {"message": f"Session {session_id} deleted"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
