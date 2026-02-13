"""
Study Plan Schemas.

Pydantic models for study plan-related data validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from enum import Enum


class DayOfWeek(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


class SessionStatus(str, Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    MISSED = "missed"
    RESCHEDULED = "rescheduled"


class PriorityLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DifficultyLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class TimeSlot(BaseModel):
    """A time slot for scheduling."""
    start_time: str
    end_time: str


class DailyAvailability(BaseModel):
    """Availability for a single day."""
    day: DayOfWeek
    slots: List[TimeSlot]
    is_available: bool = True


class WeeklyAvailability(BaseModel):
    """Weekly availability schedule."""
    days: Dict[str, List[str]] = Field(default_factory=dict)


class StudyGoal(BaseModel):
    """Schema for a study goal."""
    goal_id: str
    title: str
    description: str = ""
    target_date: date
    related_topics: List[str] = Field(default_factory=list)
    completed: bool = False
    progress: float = 0.0


class Topic(BaseModel):
    """Schema for a topic to study."""
    name: str
    description: str = ""
    estimated_hours: float = 2.0
    difficulty: DifficultyLevel = DifficultyLevel.INTERMEDIATE
    prerequisites: List[str] = Field(default_factory=list)
    subtopics: List[str] = Field(default_factory=list)


class Curriculum(BaseModel):
    """Schema for extracted curriculum."""
    curriculum_name: str
    description: str = ""
    topics: List[Topic] = Field(default_factory=list)
    total_estimated_hours: float = 0.0
    recommended_order: List[str] = Field(default_factory=list)


class StudySession(BaseModel):
    """Schema for a study session."""
    session_id: str
    title: str
    topic_name: str
    scheduled_date: date
    start_time: str
    end_time: str
    duration_minutes: int
    priority: PriorityLevel = PriorityLevel.MEDIUM
    status: SessionStatus = SessionStatus.SCHEDULED
    objectives: List[str] = Field(default_factory=list)
    notes: str = ""
    is_review_session: bool = False
    is_makeup_session: bool = False
    color: str = "#4A90D9"
    session_type: str = "study"


class DisciplineMetrics(BaseModel):
    """Metrics for tracking student discipline."""
    total_sessions: int = 0
    completed_sessions: int = 0
    missed_sessions: int = 0
    completion_rate: float = 0.0
    current_streak: int = 0
    longest_streak: int = 0
    discipline_score: float = 0.0


class AdaptationRecord(BaseModel):
    """Record of plan adaptations."""
    adaptation_id: str
    timestamp: datetime
    adaptation_type: str
    reason: str
    details: Dict[str, Any] = Field(default_factory=dict)


class SessionFeedback(BaseModel):
    """Feedback for a completed session."""
    session_id: str
    difficulty_rating: int = Field(ge=1, le=5)
    comprehension_rating: int = Field(ge=1, le=5)
    time_spent_minutes: int
    notes: str = ""
    topics_struggled: List[str] = Field(default_factory=list)


class StudyPlan(BaseModel):
    """Schema for a complete study plan."""
    plan_id: str
    user_id: str
    title: str
    description: str = ""
    goals: List[StudyGoal] = Field(default_factory=list)
    curriculum: Optional[Curriculum] = None
    sessions: List[StudySession] = Field(default_factory=list)
    weekly_availability: Optional[WeeklyAvailability] = None
    start_date: date
    end_date: date
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    discipline_metrics: DisciplineMetrics = Field(default_factory=DisciplineMetrics)
    adaptations: List[AdaptationRecord] = Field(default_factory=list)
    is_active: bool = True


class StudentInfoRequest(BaseModel):
    """Request for gathering student info."""
    message: str
    session_id: Optional[str] = None
    user_id: str = "default"


class StudentInfoResponse(BaseModel):
    """Response with gathered student info."""
    response: str
    session_id: str
    info_complete: bool = False
    collected_info: Dict[str, Any] = Field(default_factory=dict)


class StudyPlanGenerationRequest(BaseModel):
    """Request for generating a study plan."""
    user_id: str = "default"
    session_id: Optional[str] = None
    topics: List[Dict[str, Any]] = Field(default_factory=list)
    availability: Dict[str, List[str]] = Field(default_factory=dict)
    target_date: Optional[str] = None
    session_duration: int = 60
    include_breaks: bool = True
    include_review_sessions: bool = True
    exams: List[Dict[str, Any]] = Field(default_factory=list)
    school_schedule: Optional[Dict[str, Any]] = None
    model: str = "llama-3.1-8b-instant"
    provider_type: str = "groq"
    api_key: Optional[str] = None


class StudyPlanResponse(BaseModel):
    """Response containing a study plan."""
    success: bool
    plan: Optional[StudyPlan] = None
    message: str = ""
    sessions_count: int = 0


class ProgressUpdateRequest(BaseModel):
    """Request for updating progress."""
    plan_id: str
    session_id: str
    status: SessionStatus
    feedback: Optional[SessionFeedback] = None


class ProgressUpdateResponse(BaseModel):
    """Response for progress update."""
    success: bool
    message: str
    updated_metrics: Optional[DisciplineMetrics] = None


class RescheduleRequest(BaseModel):
    """Request for rescheduling sessions."""
    plan_id: str
    session_ids: List[str]
    new_availability: Optional[WeeklyAvailability] = None


class AdaptPlanRequest(BaseModel):
    """Request for adapting a plan."""
    plan_id: str
    reason: str
    preferences: Dict[str, Any] = Field(default_factory=dict)


class PlanAnalyticsResponse(BaseModel):
    """Analytics for a study plan."""
    plan_id: str
    total_study_hours: float
    completed_hours: float
    remaining_hours: float
    topics_completed: int
    topics_remaining: int
    average_session_duration: float
    discipline_metrics: DisciplineMetrics
    recommendations: List[str] = Field(default_factory=list)
