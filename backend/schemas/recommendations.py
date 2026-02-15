"""
Recommendations Schemas.

Pydantic models for the recommendation system.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class RecommendationItem(BaseModel):
    """A single recommended resource."""

    title: str
    description: str
    source: str  # e.g. "Coursera", "YouTube", "Khan Academy", "arXiv"
    url: Optional[str] = None
    type: str  # course | video | book | paper | tutorial | exercise | certification
    relevance: int = Field(ge=0, le=100, description="0-100 relevance score")
    reason: str  # why this was recommended
    difficulty: str = "intermediate"  # beginner | intermediate | advanced
    estimated_time: Optional[str] = None  # e.g. "4 hours", "6 weeks"


class RecommendationCategory(BaseModel):
    """A group of recommendations under a common theme."""

    category: str  # e.g. "📖 Course Materials", "🎥 Videos"
    emoji: str = ""
    items: List[RecommendationItem]


class RecommendationResponse(BaseModel):
    """Full recommendation payload returned to the frontend."""

    categories: List[RecommendationCategory]
    learning_profile: "LearningProfile"
    generated_at: str


class LearningProfile(BaseModel):
    """Summary of the student's learning activity used to drive recommendations."""

    top_topics: List[str] = []
    total_interactions: int = 0
    features_used: List[str] = []
    weak_areas: List[str] = []
    strong_areas: List[str] = []
    study_plan_subjects: List[str] = []
    languages_used: List[str] = []
    documents_uploaded: List[str] = []
    activity_days: int = 0
    recent_queries: List[str] = []       # last N raw questions the student asked
    upcoming_exams: List[str] = []       # exams from study plan generation
    document_subjects: List[str] = []    # subjects extracted from uploaded docs


# Needed for forward ref
RecommendationResponse.model_rebuild()
