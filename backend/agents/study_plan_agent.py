"""
Study Plan Agent.

This module implements an AI agent for generating personalized
study plans and schedules with adaptive capabilities.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
import asyncio
import json
import uuid
import os
import re
from dotenv import load_dotenv

load_dotenv()

from backend.agents.base_agent import BaseAgent
from backend.core.llm_manager import get_llm, DEFAULT_MODEL, DEFAULT_PROVIDER, get_groq_api_key

# Import OR-Tools scheduler
try:
    from backend.services.scheduler import create_schedule_from_input, get_subject_color
    HAS_ORTOOLS = True
except ImportError:
    HAS_ORTOOLS = False
    print("Warning: OR-Tools scheduler not available.")

from backend.schemas.study_plan import (
    StudyPlan, StudySession, StudyGoal, Topic, Curriculum,
    WeeklyAvailability, PriorityLevel, DifficultyLevel,
    DisciplineMetrics, StudentInfoResponse, StudyPlanResponse
)


def parse_natural_date(text: str) -> Optional[str]:
    """Parse natural language date from text and return YYYY-MM-DD format."""
    text_lower = text.lower()
    today = date.today()
    
    month_names = {
        'january': 1, 'jan': 1, 'february': 2, 'feb': 2, 'march': 3, 'mar': 3,
        'april': 4, 'apr': 4, 'may': 5, 'june': 6, 'jun': 6, 'july': 7, 'jul': 7,
        'august': 8, 'aug': 8, 'september': 9, 'sep': 9, 'sept': 9,
        'october': 10, 'oct': 10, 'november': 11, 'nov': 11, 'december': 12, 'dec': 12
    }
    
    # Pattern: "February 14" or "Feb 14"
    for month_name, month_num in month_names.items():
        pattern = rf'{month_name}\s+(\d{{1,2}})(?:st|nd|rd|th)?'
        match = re.search(pattern, text_lower)
        if match:
            day = int(match.group(1))
            year = today.year if month_num >= today.month else today.year + 1
            try:
                return date(year, month_num, day).isoformat()
            except ValueError:
                pass
    
    # Pattern: "14 February"
    for month_name, month_num in month_names.items():
        pattern = rf'(\d{{1,2}})(?:st|nd|rd|th)?\s+{month_name}'
        match = re.search(pattern, text_lower)
        if match:
            day = int(match.group(1))
            year = today.year if month_num >= today.month else today.year + 1
            try:
                return date(year, month_num, day).isoformat()
            except ValueError:
                pass
    
    # Pattern: DD/MM or MM/DD
    match = re.search(r'(\d{1,2})[/\-](\d{1,2})(?:[/\-](\d{2,4}))?', text)
    if match:
        day, month = int(match.group(1)), int(match.group(2))
        year = int(match.group(3)) if match.group(3) else today.year
        if year < 100:
            year += 2000
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            try:
                return date(year, day, month).isoformat()
            except ValueError:
                pass
    
    # Relative dates
    if 'tomorrow' in text_lower:
        return (today + timedelta(days=1)).isoformat()
    if 'next week' in text_lower:
        return (today + timedelta(days=7)).isoformat()
    if 'in 2 weeks' in text_lower or 'in two weeks' in text_lower:
        return (today + timedelta(days=14)).isoformat()
    if 'in a week' in text_lower:
        return (today + timedelta(days=7)).isoformat()
    if 'next month' in text_lower:
        return (today + timedelta(days=30)).isoformat()
    
    match = re.search(r'in\s+(\d+)\s+days?', text_lower)
    if match:
        days = int(match.group(1))
        return (today + timedelta(days=days)).isoformat()
    
    return None


INFO_EXTRACTION_PROMPT = """
Extract study plan information from the student's message. Return ONLY a JSON object, no other text.

TODAY'S DATE: {current_date}

Student's message: "{message}"

ALREADY COLLECTED information:
{collected_info}

=== EXTRACTION RULES ===
1. Extract ONLY new info from the current message
2. If message says "everyday" or "every day" → set availability to all days
3. If message mentions times like "8 to 11 pm" → parse as start/end hours
4. If message says "45 minutes" or "45 min" → session_duration_minutes = 45

=== DATE PARSING ===
Today is {current_date}. Convert ALL dates to YYYY-MM-DD format:
- "February 14" → "2026-02-14"
- "next week" → add 7 days to today
- "in 2 weeks" → add 14 days to today

=== AVAILABILITY PARSING ===
- "everyday from 8 to 11 pm" → {{"daily": ["20:00-23:00"]}}
- "weekdays 8-11pm" → {{"monday": ["20:00-23:00"], "tuesday": ["20:00-23:00"], "wednesday": ["20:00-23:00"], "thursday": ["20:00-23:00"], "friday": ["20:00-23:00"]}}

Return this JSON (use null for info NOT in this message):
{{
    "curriculum_topics": ["topic1", "topic2"] or null,
    "target_date": "YYYY-MM-DD" or null,
    "availability": {{"daily": ["HH:MM-HH:MM"]}} or null,
    "session_duration_minutes": 45 or 60 or null,
    "difficulty_level": "beginner" or "intermediate" or "advanced" or null,
    "exams": [{{"subject": "General", "date": "YYYY-MM-DD"}}] or null
}}

Return ONLY the JSON object.
"""


INFO_GATHERING_PROMPT = """
You are a friendly study planning assistant.

=== INFORMATION ALREADY COLLECTED ===
{collected_info}
=== END ===

Student's message: {message}

=== RULES ===
1. NEVER ask for info that's already collected
2. If curriculum_topics has items → don't ask about topics
3. If target_date is set → don't ask about exam date
4. If availability is set → don't ask about study times

=== WHAT TO DO ===
1. Acknowledge what the student said
2. Check what's STILL MISSING
3. Ask about 1-2 missing items
4. If ALL info collected, say: "✅ I have everything! Click 'Generate Plan' to create your schedule."

Use emojis (📚, ✅, 📅, ⏰). Be BRIEF.
NEVER output JSON - just conversational text.
"""


class StudyPlanAgent(BaseAgent):
    """Agent for generating personalized study plans."""
    
    _conversation_states: Dict[str, Dict] = {}
    
    def __init__(self):
        """Initialize study plan agent."""
        super().__init__()
    
    async def process(self, input_data: Dict) -> Dict:
        """Process input and return response."""
        action = input_data.get("action", "chat")
        
        if action == "chat":
            return await self._handle_chat(input_data)
        elif action == "generate_plan":
            return await self._generate_plan(input_data)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _handle_chat(self, input_data: Dict) -> Dict:
        """Handle chat interaction for gathering student info."""
        message = input_data.get("message", "")
        session_id = input_data.get("session_id") or str(uuid.uuid4())[:8]
        user_id = input_data.get("user_id", "default")
        model = input_data.get("model", DEFAULT_MODEL)
        provider_type = input_data.get("provider_type", DEFAULT_PROVIDER)
        api_key = input_data.get("api_key", get_groq_api_key())
        uploaded_resources = input_data.get("uploaded_resources", {})
        
        # Initialize or get state
        if session_id not in self._conversation_states:
            self._conversation_states[session_id] = {
                "user_id": user_id,
                "messages": [],
                "curriculum_topics": [],
                "target_date": None,
                "availability": {},
                "session_duration": 60,
                "difficulty_level": "intermediate",
                "goals": [],
                "exams": [],
                "school_schedule": None,
                "collected_info": {}
            }
        
        state = self._conversation_states[session_id]
        state["messages"].append({"role": "user", "content": message})
        
        # Apply uploaded resources
        if uploaded_resources:
            if uploaded_resources.get("chapters"):
                for ch in uploaded_resources["chapters"]:
                    name = ch.get("name") if isinstance(ch, dict) else str(ch)
                    if name and name not in state["curriculum_topics"]:
                        state["curriculum_topics"].append(name)
            
            if uploaded_resources.get("exams"):
                state["exams"] = uploaded_resources["exams"]
                if not state["target_date"] and state["exams"]:
                    state["target_date"] = state["exams"][0].get("date")
        
        # Get LLM
        llm = get_llm(model=model, provider_type=provider_type, api_key=api_key)
        
        from langchain_core.messages import HumanMessage, SystemMessage
        loop = asyncio.get_event_loop()
        
        # Extract info from message
        current_date = date.today().isoformat()
        extraction_prompt = INFO_EXTRACTION_PROMPT.format(
            message=message,
            collected_info=json.dumps(state["collected_info"], indent=2, default=str),
            current_date=current_date
        )
        
        extraction_messages = [
            SystemMessage(content="You are a JSON extraction assistant. Return ONLY valid JSON."),
            HumanMessage(content=extraction_prompt)
        ]
        
        extraction_response = await loop.run_in_executor(None, lambda: llm.invoke(extraction_messages))
        extraction_text = extraction_response.content if hasattr(extraction_response, 'content') else str(extraction_response)
        
        # Parse extracted info
        try:
            json_start = extraction_text.find('{')
            json_end = extraction_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                extracted = json.loads(extraction_text[json_start:json_end])
            else:
                extracted = {}
        except json.JSONDecodeError:
            extracted = {}
        
        # Update state with extracted info
        if extracted:
            if extracted.get("curriculum_topics") and extracted["curriculum_topics"] != [None]:
                for t in extracted["curriculum_topics"]:
                    if t and t not in state["curriculum_topics"]:
                        state["curriculum_topics"].append(t)
            
            if extracted.get("target_date") and extracted["target_date"] not in [None, "null"]:
                state["target_date"] = extracted["target_date"]
            
            if extracted.get("availability") and extracted["availability"] not in [None, {}]:
                state["availability"] = extracted["availability"]
            
            if extracted.get("session_duration_minutes"):
                state["session_duration"] = extracted["session_duration_minutes"]
            
            if extracted.get("difficulty_level"):
                state["difficulty_level"] = extracted["difficulty_level"]
            
            if extracted.get("exams") and extracted["exams"] not in [None, []]:
                state["exams"] = extracted["exams"]
                if not state["target_date"] and state["exams"]:
                    state["target_date"] = state["exams"][0].get("date")
        
        # Fallback date parsing
        if not state["target_date"]:
            fallback_date = parse_natural_date(message)
            if fallback_date:
                state["target_date"] = fallback_date
        
        # Update collected_info
        state["collected_info"] = {
            k: v for k, v in {
                "curriculum_topics": state["curriculum_topics"] if state["curriculum_topics"] else None,
                "target_date": state["target_date"],
                "availability": state["availability"] if state["availability"] else None,
                "session_duration": state["session_duration"],
                "difficulty_level": state["difficulty_level"],
                "exams": state["exams"] if state["exams"] else None,
            }.items() if v is not None
        }
        
        # Check completeness
        missing = []
        if not state["curriculum_topics"]:
            missing.append("topics")
        if not state["target_date"]:
            missing.append("exam date")
        if not state["availability"]:
            missing.append("study times")
        
        if not missing:
            response_text = f"""✅ **I have all the information!**

📚 **Topics:** {', '.join(state['curriculum_topics'])}
📅 **Target Date:** {state['target_date']}
⏰ **Availability:** {json.dumps(state['availability'])}
📝 **Session Duration:** {state['session_duration']} minutes

Click **'Generate Plan'** to create your personalized study schedule! 🚀"""
        else:
            # Generate conversational response
            gathering_prompt = INFO_GATHERING_PROMPT.format(
                collected_info=json.dumps(state["collected_info"], indent=2, default=str),
                message=message
            )
            
            gathering_messages = [
                SystemMessage(content="You are a friendly study planning assistant. Be concise and helpful."),
                HumanMessage(content=gathering_prompt)
            ]
            
            gathering_response = await loop.run_in_executor(None, lambda: llm.invoke(gathering_messages))
            response_text = gathering_response.content if hasattr(gathering_response, 'content') else str(gathering_response)
        
        state["messages"].append({"role": "assistant", "content": response_text})
        
        return {
            "response": response_text,
            "session_id": session_id,
            "info_complete": len(missing) == 0,
            "collected_info": state["collected_info"]
        }
    
    async def _generate_plan(self, input_data: Dict) -> Dict:
        """Generate a study plan using OR-Tools optimization."""
        session_id = input_data.get("session_id")
        user_id = input_data.get("user_id", "default")
        
        # Get state or use input data
        if session_id and session_id in self._conversation_states:
            state = self._conversation_states[session_id]
        else:
            state = {
                "curriculum_topics": input_data.get("topics", []),
                "availability": input_data.get("availability", {}),
                "target_date": input_data.get("target_date"),
                "session_duration": input_data.get("session_duration", 60),
                "exams": input_data.get("exams", []),
                "school_schedule": input_data.get("school_schedule")
            }
        
        # Build topics list
        topics = []
        for t in state.get("curriculum_topics", []) or input_data.get("topics", []):
            if isinstance(t, dict):
                topics.append(t)
            else:
                topics.append({
                    "name": str(t),
                    "subject": "General",
                    "hours": 2,
                    "difficulty": 3
                })
        
        if not topics:
            return {
                "success": False,
                "message": "No topics provided",
                "plan": None
            }
        
        # Get dates
        target_date = state.get("target_date") or input_data.get("target_date")
        if isinstance(target_date, str):
            try:
                target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
            except:
                target_date = date.today() + timedelta(days=30)
        elif not target_date:
            target_date = date.today() + timedelta(days=30)
        
        # Get availability
        availability = state.get("availability", {}) or input_data.get("availability", {})
        if not availability:
            availability = {
                "monday": ["18:00-21:00"],
                "tuesday": ["18:00-21:00"],
                "wednesday": ["18:00-21:00"],
                "thursday": ["18:00-21:00"],
                "friday": ["18:00-21:00"],
                "saturday": ["10:00-12:00", "14:00-18:00"],
                "sunday": ["14:00-18:00"]
            }
        
        # Handle "daily" availability
        if "daily" in availability:
            daily_slots = availability["daily"]
            availability = {
                "monday": daily_slots,
                "tuesday": daily_slots,
                "wednesday": daily_slots,
                "thursday": daily_slots,
                "friday": daily_slots,
                "saturday": daily_slots,
                "sunday": daily_slots
            }
        
        exams = state.get("exams", []) or input_data.get("exams", [])
        school_schedule = state.get("school_schedule") or input_data.get("school_schedule")
        session_duration = state.get("session_duration", 60)
        
        # Use OR-Tools if available
        if HAS_ORTOOLS:
            try:
                scheduled_sessions = create_schedule_from_input(
                    topics=topics,
                    availability=availability,
                    start_date=date.today(),
                    end_date=target_date,
                    session_duration=session_duration,
                    exams=exams,
                    school_schedule=school_schedule
                )
                
                sessions = []
                for s in scheduled_sessions:
                    sessions.append(StudySession(
                        session_id=s["id"],
                        title=f"{s['subject']}: {s['topic']}",
                        topic_name=s["topic"],
                        scheduled_date=datetime.strptime(s["date"], "%Y-%m-%d").date(),
                        start_time=s["start_time"],
                        end_time=s["end_time"],
                        duration_minutes=self._calc_duration(s["start_time"], s["end_time"]),
                        priority=PriorityLevel.MEDIUM,
                        objectives=[s.get("notes", "")],
                        color=s.get("color", "#4A90D9"),
                        session_type=s.get("type", "study")
                    ))
                
                plan = StudyPlan(
                    plan_id=str(uuid.uuid4())[:8],
                    user_id=user_id,
                    title="Personalized Study Plan",
                    description=f"Study plan for {len(topics)} topics",
                    sessions=sessions,
                    start_date=date.today(),
                    end_date=target_date
                )
                
                return {
                    "success": True,
                    "plan": plan.model_dump(),
                    "message": f"Generated {len(sessions)} study sessions",
                    "sessions_count": len(sessions)
                }
            except Exception as e:
                return {
                    "success": False,
                    "message": f"Error generating plan: {str(e)}",
                    "plan": None
                }
        else:
            return {
                "success": False,
                "message": "OR-Tools scheduler not available",
                "plan": None
            }
    
    def _calc_duration(self, start: str, end: str) -> int:
        """Calculate duration in minutes."""
        try:
            sh, sm = map(int, start.split(":"))
            eh, em = map(int, end.split(":"))
            return (eh * 60 + em) - (sh * 60 + sm)
        except:
            return 60
