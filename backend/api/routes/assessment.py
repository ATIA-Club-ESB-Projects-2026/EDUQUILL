"""
Assessment / Auto-Grader API endpoints.

POST /assessment/grade       — grade a single student answer
POST /assessment/grade-bulk  — grade multiple answers in one call
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.auth import get_optional_user
from backend.models.database import User, get_db
from backend.services.activity_tracker import track
from backend.agents.assessment_agent import grade_answer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/assessment", tags=["assessment"])


# ── Request / Response schemas ──────────────────────────────────────

class GradeRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    student_answer: str = Field(..., min_length=1, max_length=5000)
    correct_answer: Optional[str] = Field(None, max_length=5000)
    question_type: str = Field("short_answer", pattern="^(mcq|true_false|short_answer)$")
    rubric: str = Field("comprehensive", pattern="^(accuracy|critical_thinking|technical|conciseness|comprehensive)$")
    model: Optional[str] = None
    provider_type: Optional[str] = None
    api_key: Optional[str] = None


class GradeResponse(BaseModel):
    score: float
    max_score: int = 10
    percentage: int
    grade_letter: str
    feedback: str
    strengths: List[str] = []
    improvements: List[str] = []
    key_concepts_covered: List[str] = []
    key_concepts_missing: List[str] = []
    is_correct: Optional[bool] = None


class BulkGradeItem(BaseModel):
    id: int
    question: str
    student_answer: str
    correct_answer: Optional[str] = None
    question_type: str = "short_answer"


class BulkGradeRequest(BaseModel):
    items: List[BulkGradeItem] = Field(..., min_length=1)
    rubric: str = Field("comprehensive", pattern="^(accuracy|critical_thinking|technical|conciseness|comprehensive)$")
    model: Optional[str] = None
    provider_type: Optional[str] = None
    api_key: Optional[str] = None


class BulkGradeResultItem(BaseModel):
    id: int
    score: float
    max_score: int = 10
    percentage: int
    grade_letter: str
    feedback: str
    strengths: List[str] = []
    improvements: List[str] = []
    is_correct: Optional[bool] = None


class BulkGradeResponse(BaseModel):
    results: List[BulkGradeResultItem]
    total_score: float
    total_possible: int
    average_percentage: int
    overall_grade: str
    items_graded: int


# ── Endpoints ───────────────────────────────────────────────────────

@router.post("/grade", response_model=GradeResponse)
async def api_grade_answer(
    body: GradeRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Grade a single student answer against a question and optional correct answer."""
    try:
        result = await grade_answer(
            question=body.question,
            student_answer=body.student_answer,
            correct_answer=body.correct_answer,
            question_type=body.question_type,
            rubric=body.rubric,
            model=body.model,
            provider_type=body.provider_type,
            api_key=body.api_key,
        )

        # Track activity
        if user:
            track(
                user_id=user.id,
                feature="assessment",
                action="grade",
                topic=body.question[:100],
                detail=f"Score: {result['score']}/10 ({result['grade_letter']})",
                db=db,
            )

        return result

    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception:
        logger.exception("Grading failed")
        raise HTTPException(status_code=500, detail="Grading failed. Please try again.")


@router.post("/grade-bulk", response_model=BulkGradeResponse)
async def api_grade_bulk(
    body: BulkGradeRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Grade multiple student answers in one call."""
    try:
        results = []
        total_score = 0.0
        total_possible = 0

        for item in body.items:
            grade = await grade_answer(
                question=item.question,
                student_answer=item.student_answer,
                correct_answer=item.correct_answer,
                question_type=item.question_type,
                rubric=body.rubric,
                model=body.model,
                provider_type=body.provider_type,
                api_key=body.api_key,
            )
            results.append(BulkGradeResultItem(
                id=item.id,
                score=grade["score"],
                max_score=grade.get("max_score", 10),
                percentage=grade.get("percentage", 0),
                grade_letter=grade.get("grade_letter", ""),
                feedback=grade.get("feedback", ""),
                strengths=grade.get("strengths", []),
                improvements=grade.get("improvements", []),
                is_correct=grade.get("is_correct"),
            ))
            total_score += grade["score"]
            total_possible += grade.get("max_score", 10)

        avg_pct = round(total_score / total_possible * 100) if total_possible else 0
        overall = "A" if avg_pct >= 90 else "B" if avg_pct >= 70 else "C" if avg_pct >= 50 else "D" if avg_pct >= 30 else "F"

        # Track activity
        if user:
            track(
                user_id=user.id,
                feature="assessment",
                action="grade_bulk",
                topic=f"Bulk grading ({len(body.items)} items)",
                detail=f"Average: {avg_pct}% ({overall})",
                db=db,
            )

        return BulkGradeResponse(
            results=results,
            total_score=round(total_score, 1),
            total_possible=total_possible,
            average_percentage=avg_pct,
            overall_grade=overall,
            items_graded=len(results),
        )

    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception:
        logger.exception("Bulk grading failed")
        raise HTTPException(status_code=500, detail="Bulk grading failed. Please try again.")
