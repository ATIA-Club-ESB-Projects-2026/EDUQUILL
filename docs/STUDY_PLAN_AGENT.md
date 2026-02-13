# Study Plan Agent Documentation

## Overview

The Study Plan Agent is an AI-powered component of EduQuill that creates personalized, adaptive study plans for students. It uses RAG (Retrieval-Augmented Generation) to extract curriculum information from uploaded documents and conversational AI to gather student preferences.

## Key Features

### 1. **Conversational Information Gathering**
- Ask students about their study goals, subjects, and deadlines
- Gather weekly availability through natural conversation
- Extract curriculum from uploaded documents using RAG

### 2. **Intelligent Plan Generation**
- Create realistic study schedules based on availability
- Include spaced repetition for better retention
- Add buffer time for difficult topics
- Generate milestones and goals

### 3. **Adaptive Scheduling**
- Automatically create makeup sessions for missed sessions
- Add extra sessions for topics students struggle with
- Adjust session duration based on feedback
- Reorder topics based on performance

### 4. **Discipline Tracking**
- Track completion rates and streaks
- Calculate discipline scores
- Monitor study time vs planned time
- Provide motivational feedback

### 5. **Feedback Loop**
- Collect session feedback (difficulty, focus level)
- Identify struggling topics
- Continuously improve plan based on performance

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Study Plan Agent                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   RAG Agent  │───▶│  Info       │───▶│    Plan      │  │
│  │  (Curriculum)│    │  Gathering  │    │  Generation  │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                   │                   │           │
│         ▼                   ▼                   ▼           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                  Study Plan Storage                   │  │
│  │  - Sessions, Goals, Topics, Metrics, Adaptations     │  │
│  └──────────────────────────────────────────────────────┘  │
│         │                   │                   │           │
│         ▼                   ▼                   ▼           │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Progress   │───▶│  Adaptation  │───▶│  Analytics   │  │
│  │   Tracking   │    │    Engine    │    │   & Reports  │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## API Endpoints

### Conversational Endpoints

#### `POST /api/study-plan/chat`
Chat with the study planner to provide information.

**Request:**
```json
{
  "session_id": "string",
  "user_id": "string",
  "message": "I need to study calculus for my exam in 3 weeks"
}
```

**Response:**
```json
{
  "message": "I'd love to help you prepare for your calculus exam!...",
  "questions": ["What topics are covered in the exam?"],
  "collected_info": {"subject": "calculus", "deadline": "3 weeks"},
  "info_complete": false,
  "ready_to_generate": false,
  "session_id": "string"
}
```

### Plan Generation

#### `POST /api/study-plan/generate`
Generate a study plan from collected information.

**Request:**
```json
{
  "user_id": "string",
  "session_id": "string",
  "model": "llama3",
  "provider_type": "ollama",
  "include_breaks": true,
  "include_review_sessions": true
}
```

### Progress Tracking

#### `POST /api/study-plan/{plan_id}/progress`
Update progress on a study session.

**Request:**
```json
{
  "plan_id": "string",
  "session_id": "string",
  "status": "completed",
  "completion_percentage": 100,
  "feedback": {
    "difficulty_felt": "appropriate",
    "focus_level": "good",
    "topics_struggled_with": [],
    "topics_mastered": ["derivatives"]
  }
}
```

### Adaptation

#### `POST /api/study-plan/{plan_id}/adapt`
Trigger AI-powered plan adaptation.

### Analytics

#### `GET /api/study-plan/{plan_id}/analytics`
Get comprehensive analytics.

**Response:**
```json
{
  "plan_id": "string",
  "discipline_metrics": {
    "discipline_score": 75,
    "average_completion_rate": 85,
    "current_streak": 5,
    "sessions_completed": 10,
    "sessions_missed": 2
  },
  "weekly_summary": {...},
  "topic_progress": {...},
  "recommendations": ["Great job on your streak!"],
  "predicted_completion_date": "2024-02-15",
  "at_risk_goals": []
}
```

## Data Models

### StudyPlan
The main container for all plan data.

```python
class StudyPlan:
    plan_id: str
    user_id: str
    title: str
    goals: List[StudyGoal]
    topics: List[Topic]
    sessions: List[StudySession]
    weekly_availability: WeeklyAvailability
    discipline_metrics: DisciplineMetrics
    adaptations: List[AdaptationRecord]
    overall_progress: float  # 0-100%
```

### StudySession
Individual study sessions.

```python
class StudySession:
    session_id: str
    title: str
    topic_name: str
    scheduled_date: date
    start_time: str  # "HH:MM"
    end_time: str    # "HH:MM"
    duration_minutes: int
    status: SessionStatus  # scheduled, completed, missed, etc.
    completion_percentage: float
    is_makeup_session: bool
    feedback: Optional[SessionFeedback]
```

### DisciplineMetrics
Tracks student adherence to the plan.

```python
class DisciplineMetrics:
    total_sessions_scheduled: int
    sessions_completed: int
    sessions_missed: int
    average_completion_rate: float
    current_streak: int
    longest_streak: int
    discipline_score: float  # 0-100
```

## Adaptation Rules

The agent follows these rules for automatic adaptation:

### Missed Sessions
- Create a makeup session within the next 3 available slots
- Mark original session as "missed" in metrics
- Reset current streak

### Low Completion Rate (<50%)
- Add extra session for the same topic
- Consider reducing future session durations
- Prioritize review of struggling topics

### High Performance (>90% completion + streak)
- Consider adding challenge content
- May advance to more difficult topics
- Provide positive reinforcement

### Availability Changes
- Automatically reschedule affected sessions
- Find next available matching time slot
- Record adaptation in history

## Usage Example

### Python

```python
from backend.agents import chat_with_planner, generate_study_plan, update_session_progress

# Start conversation
result = await chat_with_planner(
    message="I need to study Python programming",
    session_id="my_session",
    user_id="student_001"
)
print(result["message"])  # AI will ask follow-up questions

# Continue conversation...
result = await chat_with_planner(
    message="I can study 2 hours per day on weekdays, mornings preferred",
    session_id="my_session",
    user_id="student_001"
)

# Generate plan when ready
if result["ready_to_generate"]:
    plan = await generate_study_plan(
        session_id="my_session",
        user_id="student_001"
    )
    print(f"Created plan: {plan['plan']['title']}")

# Update progress
await update_session_progress(
    plan_id=plan["plan"]["plan_id"],
    session_id=plan["plan"]["sessions"][0]["session_id"],
    status="completed",
    completion_percentage=100,
    feedback={
        "difficulty_felt": "appropriate",
        "focus_level": "good"
    }
)
```

### Frontend (Streamlit)

The Study Plan page (`frontend/pages/4_study_plan.py`) provides a full UI:

1. **Chat Tab**: Conversational interface to describe study needs
2. **Schedule Tab**: View and manage scheduled sessions
3. **Progress Tab**: Track metrics, streaks, and analytics

## Configuration

### LLM Settings
- Default: Ollama with llama3
- Alternative: Groq API for faster responses

### Session Defaults
- Duration: 60 minutes
- Break between sessions: 15 minutes
- Max sessions per day: 3

## Best Practices

1. **Be Specific**: When describing study needs, include:
   - Specific subjects/topics
   - Deadlines or exam dates
   - Preferred study times

2. **Upload Documents**: Upload syllabi or course outlines for automatic curriculum extraction

3. **Provide Feedback**: After each session, rate:
   - Difficulty level
   - Focus/concentration
   - Topics struggled with

4. **Mark Sessions**: Always mark sessions as completed/missed for accurate adaptation

5. **Review Analytics**: Check weekly to identify patterns and areas needing attention

## Troubleshooting

### Plan not generating
- Ensure all required information is provided
- Check that the LLM is running (Ollama) or API key is valid (Groq)

### Sessions not adapting
- Verify `auto_adapt_enabled` is True on the plan
- Ensure feedback is being submitted with progress updates

### Backend connection issues
- Start backend: `uvicorn backend.main:app --reload --port 8000`
- Check CORS settings if running frontend separately
