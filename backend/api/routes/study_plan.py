"""
Study Plan API Routes.

This module provides endpoints for the Study Plan Agent.
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

from backend.core.auth import get_optional_user
from backend.models.database import User
from backend.services.activity_tracker import track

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
    doc_ids: List[str] = []
    model: str = "llama-3.1-8b-instant"
    provider_type: str = "groq"
    api_key: Optional[str] = None


class ExtractChaptersRequest(BaseModel):
    """Request to extract chapters from a document."""
    doc_id: Optional[str] = None
    file_path: Optional[str] = None
    text_content: Optional[str] = None
    model: str = "llama-3.1-8b-instant"
    provider_type: str = "groq"
    api_key: Optional[str] = None


class ExtractScheduleRequest(BaseModel):
    """Request to extract schedule from a document."""
    doc_id: Optional[str] = None
    file_path: Optional[str] = None
    text_content: Optional[str] = None
    model: str = "llama-3.1-8b-instant"
    provider_type: str = "groq"
    api_key: Optional[str] = None


class MarkSessionRequest(BaseModel):
    """Request to mark a session as completed or missed."""
    plan_id: str
    session_id: str
    status: str = "completed"  # "completed" or "missed"


class RescheduleRequest(BaseModel):
    """Request to reschedule missed sessions."""
    plan_id: str
    missed_session_ids: List[str] = []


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
async def generate_plan(
    request: GenerateRequest,
    user: Optional[User] = Depends(get_optional_user),
):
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
            "doc_ids": request.doc_ids,
            "model": request.model,
            "provider_type": request.provider_type,
            "api_key": request.api_key
        })

        # Track study plan generation for logged-in students
        if user and user.role == "student":
            topic_names = []
            for t in (request.topics or []):
                if isinstance(t, dict):
                    topic_names.append(t.get("name", str(t)))
                else:
                    topic_names.append(str(t))
            exam_names = []
            for e in (request.exams or []):
                if isinstance(e, dict):
                    exam_names.append(e.get("name") or e.get("subject") or str(e))
                else:
                    exam_names.append(str(e))
            track(
                user_id=user.id,
                feature="study_plan",
                action="generate",
                topic=", ".join(topic_names[:5]) if topic_names else None,
                detail={
                    "topics": topic_names,
                    "exams": exam_names,
                    "target_date": request.target_date,
                    "doc_ids": request.doc_ids,
                },
            )
        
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


@router.post("/extract-chapters")
async def extract_chapters(request: ExtractChaptersRequest):
    """
    Extract chapters/topics from an uploaded document using LLM.
    
    Reads the document content (PDF/TXT) and returns structured
    chapter information including key concepts and estimated study hours.
    """
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        result = await agent.process({
            "action": "extract_chapters",
            "doc_id": request.doc_id,
            "file_path": request.file_path,
            "text_content": request.text_content,
            "model": request.model,
            "provider_type": request.provider_type,
            "api_key": request.api_key,
        })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract-schedule")
async def extract_schedule(request: ExtractScheduleRequest):
    """
    Extract school schedule information from an uploaded document using LLM.

    Reads the document content and extracts school hours, available times,
    and blocked slots for study planning.
    """
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent

        agent = StudyPlanAgent()
        result = await agent.process({
            "action": "extract_schedule",
            "doc_id": request.doc_id,
            "file_path": request.file_path,
            "text_content": request.text_content,
            "model": request.model,
            "provider_type": request.provider_type,
            "api_key": request.api_key,
        })

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mark-session")
async def mark_session(request: MarkSessionRequest, user: Optional[User] = Depends(get_optional_user)):
    """
    Mark a study session as completed or missed.
    
    If marked as missed, the system automatically creates makeup
    sessions to cover the missed content in remaining available slots.
    """
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        result = await agent.process({
            "action": "mark_session",
            "plan_id": request.plan_id,
            "session_id": request.session_id,
            "status": request.status,
        })

        # Track for logged-in students
        if user and user.role == "student":
            track(
                user_id=user.id,
                feature="study_plan",
                action="mark_session",
                detail={"plan_id": request.plan_id, "status": request.status},
            )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reschedule")
async def reschedule_plan(request: RescheduleRequest):
    """
    Reschedule missed sessions in a study plan.
    
    Creates makeup sessions to compensate for missed content,
    redistributing the work into remaining available time slots.
    """
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        result = await agent.process({
            "action": "reschedule",
            "plan_id": request.plan_id,
            "missed_session_ids": request.missed_session_ids,
        })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plans")
async def list_active_plans():
    """List all active study plans."""
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        plans = []
        for plan_id, plan_data in agent._active_plans.items():
            plans.append({
                "plan_id": plan_id,
                "title": plan_data.get("title", ""),
                "start_date": plan_data.get("start_date"),
                "end_date": plan_data.get("end_date"),
                "sessions_count": len(plan_data.get("sessions", [])),
                "discipline_metrics": plan_data.get("discipline_metrics", {}),
            })
        
        return {"plans": plans, "total": len(plans)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plan/{plan_id}")
async def get_plan(plan_id: str):
    """Get a specific study plan with all sessions."""
    try:
        from backend.agents.study_plan_agent import StudyPlanAgent
        
        agent = StudyPlanAgent()
        if plan_id not in agent._active_plans:
            raise HTTPException(status_code=404, detail="Plan not found")
        
        plan_data = agent._active_plans[plan_id]
        return {
            "success": True,
            "plan": {
                "plan_id": plan_id,
                "title": plan_data.get("title", ""),
                "sessions": plan_data.get("sessions", []),
                "discipline_metrics": plan_data.get("discipline_metrics", {}),
                "adaptations": plan_data.get("adaptations", []),
                "start_date": plan_data.get("start_date"),
                "end_date": plan_data.get("end_date"),
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
