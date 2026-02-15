"""
Quiz API endpoints.

POST /quiz/generate  — generate quiz questions via LLM
POST /quiz/grade     — grade a full quiz submission
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.auth import get_optional_user
from backend.models.database import User, get_db
from backend.services.activity_tracker import track
from backend.agents.quiz_agent import generate_quiz
from backend.agents.assessment_agent import grade_quiz

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/quiz", tags=["quiz"])


# ── Request / Response schemas ──────────────────────────────────────

class QuizGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=500, description="Topic to generate questions about")
    num_questions: int = Field(5, ge=1, le=30)
    question_type: str = Field("mixed", pattern="^(mcq|true_false|short_answer|mixed)$")
    difficulty: str = Field("medium", pattern="^(easy|medium|hard)$")
    use_documents: bool = Field(True, description="Pull context from uploaded docs via RAG")
    doc_type: Optional[str] = None
    model: Optional[str] = None
    provider_type: Optional[str] = None
    api_key: Optional[str] = None


class QuizQuestion(BaseModel):
    id: int
    type: str
    question: str
    options: Optional[List[str]] = None
    correct_answer: str
    explanation: str
    difficulty: str


class QuizGenerateResponse(BaseModel):
    questions: List[QuizQuestion]
    topic: str
    difficulty: str
    question_type: str
    context_used: bool
    source_count: int


class AnswerItem(BaseModel):
    question_id: int
    answer: str


class QuestionItem(BaseModel):
    id: int
    type: str
    question: str
    options: Optional[List[str]] = None
    correct_answer: str


class QuizGradeRequest(BaseModel):
    questions: List[QuestionItem]
    answers: List[AnswerItem]
    rubric: str = Field("comprehensive", pattern="^(accuracy|critical_thinking|technical|conciseness|comprehensive)$")
    model: Optional[str] = None
    provider_type: Optional[str] = None
    api_key: Optional[str] = None


class GradeResultItem(BaseModel):
    question_id: int
    score: float
    max_score: int = 10
    feedback: str = ""
    grade_letter: str = ""
    strengths: Optional[List[str]] = None
    improvements: Optional[List[str]] = None
    is_correct: Optional[bool] = None


class QuizGradeResponse(BaseModel):
    results: List[GradeResultItem]
    total_score: float
    total_possible: int
    percentage: int
    grade_letter: str
    questions_graded: int


# ── Endpoints ───────────────────────────────────────────────────────

@router.post("/generate", response_model=QuizGenerateResponse)
async def api_generate_quiz(
    body: QuizGenerateRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Generate quiz questions from a topic (optionally enhanced with document context)."""
    try:
        result = await generate_quiz(
            topic=body.topic,
            num_questions=body.num_questions,
            question_type=body.question_type,
            difficulty=body.difficulty,
            use_documents=body.use_documents,
            doc_type=body.doc_type,
            model=body.model,
            provider_type=body.provider_type,
            api_key=body.api_key,
        )

        # Track activity
        if user:
            track(
                user_id=user.id,
                feature="quiz",
                action="generate",
                topic=body.topic,
                detail=f"{body.num_questions} {body.question_type} questions ({body.difficulty})",
                db=db,
            )

        return result

    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception:
        logger.exception("Quiz generation failed")
        raise HTTPException(status_code=500, detail="Quiz generation failed. Please try again.")


@router.post("/grade", response_model=QuizGradeResponse)
async def api_grade_quiz(
    body: QuizGradeRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Grade a full quiz submission."""
    try:
        result = await grade_quiz(
            questions=[q.dict() for q in body.questions],
            answers=[a.dict() for a in body.answers],
            rubric=body.rubric,
            model=body.model,
            provider_type=body.provider_type,
            api_key=body.api_key,
        )

        # Track activity
        if user:
            track(
                user_id=user.id,
                feature="quiz",
                action="grade",
                topic=f"Quiz grading ({len(body.questions)} questions)",
                detail=f"Score: {result['percentage']}% ({result['grade_letter']})",
                db=db,
            )

        return result

    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception:
        logger.exception("Quiz grading failed")
        raise HTTPException(status_code=500, detail="Quiz grading failed. Please try again.")
