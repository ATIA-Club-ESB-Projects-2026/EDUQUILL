"""
Study Plan Agent.

This module implements an AI agent for generating personalized
study plans and schedules with adaptive capabilities.

Features:
- Reads uploaded documents (PDF/TXT) to extract chapters & content
- Assigns specific chapter content to each study session
- Adaptive rescheduling: if a session is missed, redistributes content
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
    WeeklyAvailability, PriorityLevel, DifficultyLevel, SessionStatus,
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
You are a friendly study planning assistant. Your ONLY job is to collect 3 pieces of information.

=== INFORMATION ALREADY COLLECTED ===
{collected_info}
=== END ===

Student's message: {message}

=== STRICTLY REQUIRED INFO (only these 3) ===
1. curriculum_topics — What subjects/chapters to study. CHECK: if curriculum_topics already has items, this is DONE.
2. target_date — Exam date or deadline. CHECK: if target_date is set, this is DONE.
3. availability — When the student can study (days + hours). CHECK: if availability is set, this is DONE.

=== CRITICAL RULES ===
- NEVER ask for anything beyond these 3 items. Do NOT ask about:
  × study goals / target grades
  × study frequency / sessions per week
  × current progress / familiarity
  × difficulty level
  × preferred study methods
- If an item is already collected, do NOT ask about it again.
- If curriculum_topics are already filled from uploaded documents, acknowledge them and move on.
- If the student says "skip" for topics → tell them to upload a document or add topics in the sidebar.
- Ask about at most 1 missing item at a time.
- Be very concise (2-3 sentences max).
- If ALL 3 are collected → say: "✅ I have everything! Click **Generate Plan** to create your schedule."

Use emojis (📚, ✅, 📅, ⏰). NEVER output JSON.
"""


CHAPTER_EXTRACTION_PROMPT = """
You are an expert at analyzing educational documents.

IMPORTANT RULE: Each uploaded document represents ONE chapter (or one course unit). 
Your job is to extract the PARTS/SECTIONS inside that chapter — NOT treat them as separate chapters.

The chapter name should be inferred from the document title or main heading.
Each extracted item is a SECTION (partie) of that chapter.

For each section, provide:
- name: The section title as it appears (e.g. "Introduction", "Allocation statique", "Fonction malloc")
- parent_chapter: The name of the chapter (the document's main title/topic)
- subject: The subject area (e.g., Informatique, Mathématiques, Physique)
- estimated_minutes: Realistic study time IN MINUTES. Be VERY conservative and precise.
  The time should reflect HOW LONG a student needs to READ and UNDERSTAND the section content ONLY.
  DO NOT overestimate. Most sections in a course document are SHORT.
  Guidelines:
  * Introduction / overview / table of contents: 3-5 minutes
  * Simple definition (1-2 paragraphs): 5-10 minutes
  * Short section with a few definitions: 10-15 minutes
  * Section with theory + simple examples (1 page): 15-25 minutes
  * Section with theory + complex examples + exercises (2+ pages): 25-45 minutes
  * Very dense section requiring deep practice: 45-60 minutes
  NEVER assign more than 60 minutes to a single section unless it is exceptionally long.
- difficulty: Difficulty level 1-5:
  * 1 = Très facile (intro, rappels, définitions basiques)
  * 2 = Facile (concepts simples, peu de prérequis)
  * 3 = Moyen (théorie + application, quelques prérequis)
  * 4 = Difficile (concepts abstraits, beaucoup de prérequis)
  * 5 = Très difficile (avancé, nécessite maîtrise des bases)
- key_concepts: List of 2-4 key concepts covered in this section
- summary: A one-line summary

DOCUMENT CONTENT:
{document_text}

Return ONLY a JSON array, no other text:
[
    {{
        "name": "Introduction",
        "parent_chapter": "Gestion de la mémoire dynamique",
        "subject": "Informatique",
        "estimated_minutes": 10,
        "difficulty": 1,
        "key_concepts": ["définition mémoire", "types d'allocation"],
        "summary": "Présentation générale de la gestion mémoire"
    }},
    {{
        "name": "Fonction malloc",
        "parent_chapter": "Gestion de la mémoire dynamique",
        "subject": "Informatique",
        "estimated_minutes": 45,
        "difficulty": 3,
        "key_concepts": ["malloc", "allocation dynamique", "pointeurs"],
        "summary": "Utilisation de malloc pour allouer de la mémoire dynamiquement"
    }}
]
"""


SCHEDULE_EXTRACTION_PROMPT = """
You are an expert at analyzing school schedules and timetables.
The document below was extracted via OCR from a school schedule image/PDF — it may be a TABLE.
The text is tab-separated to preserve column alignment from the original table layout.

Your task: Parse the timetable and extract ALL class slots for each day of the week.

IMPORTANT:
- The text comes from a table with days as columns (separated by tabs) and time slots as rows.
- Days may be in French (Lundi, Mardi, Mercredi, Jeudi, Vendredi, Samedi, Dimanche) or English.
- Times may appear as "8h00", "8:00", "08h00-09h30", "8h-10h", "09:00 - 12:15", etc.
- Each cell in the table represents a class/course at a specific day and time.
- Rooms may appear as "G104", "En ligne", "A4", etc. — include them in subject names if present.
- Extract EVERY class slot you can find, even if the OCR text is slightly garbled.
- Use the tab separators to determine which column (day) each text belongs to.
- The first row usually contains the day names (Lundi, Mardi, etc.).

Analyze and extract:
- school_start: The earliest class start time across all days (e.g. "09:00")
- school_end: The latest class end time across all days (e.g. "16:45")
- available_times: When the student is free to study: ["morning", "evening", "weekend"] 
  (morning = before first class, evening = after last class, weekend = Saturday/Sunday if no classes)
- blocked_slots: ALL specific time slots where the student has classes
- Use lowercase English day names: "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"

DOCUMENT CONTENT (OCR extracted — may be from a table):
{document_text}

Return ONLY a JSON object, no other text:
{{
    "school_start": "HH:MM",
    "school_end": "HH:MM",
    "available_times": ["morning", "evening", "weekend"],
    "blocked_slots": [
        {{
            "day": "monday",
            "start_hour": 8,
            "start_minute": 0,
            "end_hour": 9,
            "end_minute": 30,
            "subject": "Math"
        }},
        {{
            "day": "monday",
            "start_hour": 9,
            "start_minute": 30,
            "end_hour": 11,
            "end_minute": 0,
            "subject": "Physics"
        }}
    ]
}}
"""


class StudyPlanAgent(BaseAgent):
    """Agent for generating personalized study plans with document reading and adaptive rescheduling."""
    
    _conversation_states: Dict[str, Dict] = {}
    _active_plans: Dict[str, Dict] = {}  # plan_id -> plan data for rescheduling
    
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
        elif action == "extract_chapters":
            return await self._extract_chapters_from_document(input_data)
        elif action == "extract_schedule":
            return await self._extract_schedule_from_document(input_data)
        elif action == "mark_session":
            return await self._mark_session_status(input_data)
        elif action == "reschedule":
            return await self._reschedule_plan(input_data)
        else:
            return {"error": f"Unknown action: {action}"}
    
    # ──────────────────────────────────────────────
    # DOCUMENT READING & CHAPTER EXTRACTION
    # ──────────────────────────────────────────────
    
    async def _extract_chapters_from_document(self, input_data: Dict) -> Dict:
        """
        Read an uploaded document and extract chapters/topics using LLM.
        
        Supports:
        - Reading from file path (PDF/TXT)
        - Reading from vector store by doc_id
        - Direct text input
        """
        doc_id = input_data.get("doc_id")
        file_path = input_data.get("file_path")
        text_content = input_data.get("text_content")
        model = input_data.get("model", DEFAULT_MODEL)
        provider_type = input_data.get("provider_type", DEFAULT_PROVIDER)
        api_key = input_data.get("api_key") or get_groq_api_key()
        
        document_text = ""
        ocr_used = False
        
        # Option 1: Read from file path
        if file_path and os.path.exists(file_path):
            from backend.services.document_processor import DocumentProcessor
            processor = DocumentProcessor()
            result = processor.process_document(file_path)
            document_text = result.get("text", "")
            ocr_used = result.get('metadata', {}).get('ocr_used', False)
        
        # Option 2: Retrieve from vector store by doc_id
        elif doc_id:
            try:
                from backend.services.vector_store import VectorStore
                store = VectorStore()
                results = store.similarity_search(
                    query="chapter topic content summary",
                    k=50,
                    filter={"doc_id": doc_id}
                )
                docs = results.get("documents", [[]])[0]
                document_text = "\n\n".join(docs)
            except Exception:
                document_text = ""
        
        # Option 3: Direct text
        elif text_content:
            document_text = text_content
        
        if not document_text:
            return {
                "success": False,
                "message": "No document content found",
                "chapters": [],
                "extracted_text": ""
            }
        
        # Keep original text for verification
        original_text = document_text
        
        # Truncate to fit LLM context window
        if len(document_text) > 6000:
            document_text = document_text[:6000] + "\n\n[... document truncated ...]"
        
        # Use LLM to extract structured chapters, fallback to heuristic extraction if unavailable
        chapters = []
        try:
            llm = get_llm(model=model, provider_type=provider_type, api_key=api_key)
            from langchain_core.messages import HumanMessage, SystemMessage
            loop = asyncio.get_event_loop()
            
            extraction_prompt = CHAPTER_EXTRACTION_PROMPT.format(document_text=document_text)
            messages = [
                SystemMessage(content="You are a JSON extraction assistant. Return ONLY valid JSON arrays."),
                HumanMessage(content=extraction_prompt)
            ]
            
            response = await loop.run_in_executor(None, lambda: llm.invoke(messages))
            response_text = response.content if hasattr(response, 'content') else str(response)
            
            try:
                json_start = response_text.find('[')
                json_end = response_text.rfind(']') + 1
                if json_start >= 0 and json_end > json_start:
                    chapters = json.loads(response_text[json_start:json_end])
            except json.JSONDecodeError:
                chapters = []
        except Exception:
            chapters = []
        
        if not chapters:
            from backend.api.routes.documents import extract_topics_from_text
            chapters = extract_topics_from_text(document_text)

        if not chapters and original_text.strip():
            snippet = re.sub(r"\s+", " ", original_text).strip()
            chapters = [{
                "name": (snippet[:77] + "...") if len(snippet) > 80 else snippet,
                "parent_chapter": "Uploaded Document",
                "subject": "General",
                "estimated_minutes": 30,
                "difficulty": 3,
                "key_concepts": [],
                "summary": "Fallback section extracted from raw document text",
            }]
        
        # Ensure each section has all required fields
        for ch in chapters:
            if "estimated_minutes" not in ch and isinstance(ch.get("hours"), (int, float)):
                ch["estimated_minutes"] = max(15, int(float(ch["hours"]) * 60))
            ch.setdefault("type", "section")
            ch.setdefault("parent_chapter", "Unknown")
            ch.setdefault("subject", "General")
            ch.setdefault("estimated_minutes", 30)
            ch.setdefault("difficulty", 3)
            ch.setdefault("key_concepts", [])
            ch.setdefault("summary", "")
            # Convert minutes to hours for compatibility
            ch.setdefault("hours", round(ch["estimated_minutes"] / 60, 2))
        
        return {
            "success": True,
            "message": f"Extracted {len(chapters)} sections from document",
            "chapters": chapters,
            "document_text_length": len(original_text),
            "extracted_text": original_text[:3000] if original_text else "",
            "ocr_used": ocr_used
        }
    
    async def _extract_schedule_from_document(self, input_data: Dict) -> Dict:
        """
        Extract school schedule information from an uploaded document using LLM.
        
        Supports:
        - Reading from file path (PDF/TXT)
        - Reading from vector store by doc_id
        - Direct text input
        """
        default_schedule = {
            "school_start": "08:00",
            "school_end": "16:00",
            "available_times": ["evening", "weekend"],
            "blocked_slots": None
        }

        doc_id = input_data.get("doc_id")
        file_path = input_data.get("file_path")
        text_content = input_data.get("text_content")
        model = input_data.get("model", DEFAULT_MODEL)
        provider_type = input_data.get("provider_type", DEFAULT_PROVIDER)
        api_key = input_data.get("api_key") or get_groq_api_key()
        
        document_text = ""
        ocr_used = False
        
        # Option 1: Read from file path (PDF, TXT, or IMAGE)
        if file_path and os.path.exists(file_path):
            from backend.services.document_processor import DocumentProcessor
            processor = DocumentProcessor()
            result = processor.process_document(file_path)
            document_text = result.get("text", "")
            ocr_used = result.get('metadata', {}).get('ocr_used', False)
        
        # Option 2: Direct text (preferred — full OCR text from upload)
        elif text_content:
            document_text = text_content
        
        # Option 3: Retrieve from vector store by doc_id (fallback)
        elif doc_id:
            try:
                from backend.services.vector_store import VectorStore
                store = VectorStore()
                results = store.similarity_search(
                    query="schedule timetable hours classes available time lundi mardi mercredi jeudi vendredi",
                    k=50,
                    filter={"doc_id": doc_id}
                )
                docs = results.get("documents", [[]])[0]
                document_text = "\n\n".join(docs)
            except Exception:
                document_text = ""
        
        if not document_text:
            return {
                "success": True,
                "message": "No readable schedule text found; using default schedule",
                "schedule": default_schedule,
                "is_default_fallback": True,
                "extracted_text": "",
                "ocr_used": ocr_used
            }
        
        # Keep original text for verification
        original_text = document_text
        
        # Truncate to fit LLM context window (schedules need more context)
        if len(document_text) > 8000:
            document_text = document_text[:8000] + "\n\n[... document truncated ...]"
        
        # Use LLM to extract structured schedule, fallback to defaults if unavailable
        schedule = {}
        try:
            llm = get_llm(model=model, provider_type=provider_type, api_key=api_key)
            from langchain_core.messages import HumanMessage, SystemMessage
            loop = asyncio.get_event_loop()
            
            extraction_prompt = SCHEDULE_EXTRACTION_PROMPT.format(document_text=document_text)
            messages = [
                SystemMessage(content="You are a JSON extraction assistant. Return ONLY valid JSON objects."),
                HumanMessage(content=extraction_prompt)
            ]
            
            response = await loop.run_in_executor(None, lambda: llm.invoke(messages))
            response_text = response.content if hasattr(response, 'content') else str(response)
            
            try:
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    schedule = json.loads(response_text[json_start:json_end])
            except json.JSONDecodeError:
                schedule = {}
        except Exception:
            schedule = {}
        
        fallback_used = False
        if not schedule:
            schedule = default_schedule
            fallback_used = True
        
        # Ensure required fields exist
        schedule.setdefault("school_start", "08:00")
        schedule.setdefault("school_end", "16:00")
        schedule.setdefault("available_times", ["evening", "weekend"])
        schedule.setdefault("blocked_slots", None)
        
        return {
            "success": True,
            "message": "Extracted schedule information from document" if not fallback_used else "Could not reliably parse timetable; using default schedule",
            "schedule": schedule,
            "is_default_fallback": fallback_used,
            "document_text_length": len(original_text),
            "extracted_text": original_text[:3000] if original_text else "",
            "ocr_used": ocr_used
        }
    
    def _get_relevant_content_for_chapter(self, chapter_name: str, doc_id: Optional[str] = None) -> str:
        """Retrieve relevant content from the vector store for a specific chapter."""
        try:
            from backend.services.vector_store import VectorStore
            store = VectorStore()
            search_filter = {"doc_id": doc_id} if doc_id else None
            results = store.similarity_search(
                query=chapter_name,
                k=3,
                filter=search_filter
            )
            docs = results.get("documents", [[]])[0]
            return "\n\n".join(docs) if docs else ""
        except Exception:
            return ""
    
    # ──────────────────────────────────────────────
    # CHAT HANDLER
    # ──────────────────────────────────────────────
    
    async def _handle_chat(self, input_data: Dict) -> Dict:
        """Handle chat interaction for gathering student info."""
        message = input_data.get("message", "")
        session_id = input_data.get("session_id") or str(uuid.uuid4())[:8]
        user_id = input_data.get("user_id", "default")
        model = input_data.get("model", DEFAULT_MODEL)
        provider_type = input_data.get("provider_type", DEFAULT_PROVIDER)
        api_key = input_data.get("api_key") or get_groq_api_key()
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
                "collected_info": {},
                "document_chapters": [],
                "doc_ids": [],
            }
        
        state = self._conversation_states[session_id]
        state["messages"].append({"role": "user", "content": message})
        
        # Apply uploaded resources
        if uploaded_resources:
            if uploaded_resources.get("chapters"):
                for ch in uploaded_resources["chapters"]:
                    if isinstance(ch, dict):
                        name = ch.get("name", "")
                        if name and name not in state["curriculum_topics"]:
                            state["curriculum_topics"].append(name)
                        if ch not in state["document_chapters"]:
                            state["document_chapters"].append(ch)
                    else:
                        name = str(ch)
                        if name and name not in state["curriculum_topics"]:
                            state["curriculum_topics"].append(name)
            
            if uploaded_resources.get("exams"):
                state["exams"] = uploaded_resources["exams"]
                # Always use the latest exam date as target_date
                if state["exams"]:
                    exam_dates = [ex.get("date") for ex in state["exams"] if ex.get("date")]
                    if exam_dates:
                        state["target_date"] = max(exam_dates)
            
            if uploaded_resources.get("doc_ids"):
                for did in uploaded_resources["doc_ids"]:
                    if did not in state["doc_ids"]:
                        state["doc_ids"].append(did)
        
        # AUTO-EXTRACT chapters from documents if we have doc_ids but no topics
        if state["doc_ids"] and not state["curriculum_topics"]:
            for did in state["doc_ids"]:
                try:
                    extract_result = await self._extract_chapters_from_document({
                        "doc_id": did,
                        "model": model,
                        "provider_type": provider_type,
                        "api_key": api_key,
                    })
                    if extract_result.get("success") and extract_result.get("chapters"):
                        for ch in extract_result["chapters"]:
                            name = ch.get("name", "")
                            if name and name not in state["curriculum_topics"]:
                                state["curriculum_topics"].append(name)
                            if ch not in state["document_chapters"]:
                                state["document_chapters"].append(ch)
                except Exception:
                    pass
        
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
                # Use the LATEST exam date as target_date
                if state["exams"]:
                    exam_dates = []
                    for ex in state["exams"]:
                        ex_date = ex.get("date")
                        if ex_date:
                            exam_dates.append(ex_date)
                    if exam_dates:
                        state["target_date"] = max(exam_dates)
        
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
            topics_display = ', '.join(state['curriculum_topics'])
            chapters_detail = ""
            if state["document_chapters"]:
                chapters_detail = "\n\n📖 **Chapter details from your documents:**\n"
                for ch in state["document_chapters"][:10]:
                    summary = ch.get("summary", "")
                    hours = ch.get("hours", ch.get("estimated_hours", 2))
                    diff = ch.get("difficulty", 3)
                    chapters_detail += f"  - **{ch.get('name', '?')}** ({hours}h, difficulty {diff}/5)"
                    if summary:
                        chapters_detail += f" — {summary}"
                    chapters_detail += "\n"
            
            response_text = f"""✅ **I have all the information!**

📚 **Topics:** {topics_display}
📅 **Target Date:** {state['target_date']}
⏰ **Availability:** {json.dumps(state['availability'])}
📝 **Session Duration:** {state['session_duration']} minutes
{chapters_detail}
Click **'Generate Plan'** to create your personalized study schedule! 🚀

Each session will have specific chapter content assigned. If you miss a session, the plan will automatically adjust to cover the missed material."""
        else:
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
    
    # ──────────────────────────────────────────────
    # PLAN GENERATION WITH CHAPTER ASSIGNMENT
    # ──────────────────────────────────────────────
    
    async def _generate_plan(self, input_data: Dict) -> Dict:
        """Generate a study plan with chapters assigned to each session."""
        session_id = input_data.get("session_id")
        user_id = input_data.get("user_id", "default")
        model = input_data.get("model", DEFAULT_MODEL)
        provider_type = input_data.get("provider_type", DEFAULT_PROVIDER)
        api_key = input_data.get("api_key") or get_groq_api_key()
        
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
                "school_schedule": input_data.get("school_schedule"),
                "document_chapters": [],
                "doc_ids": [],
            }
        
        # Build topics list with chapter details
        topics = []
        chapter_details = {}
        
        # First try document_chapters (rich info from LLM extraction)
        doc_chapters = state.get("document_chapters", [])
        if doc_chapters:
            for ch in doc_chapters:
                name = ch.get("name", "")
                if name:
                    topic = {
                        "name": name,
                        "subject": ch.get("subject", "General"),
                        "hours": ch.get("hours", ch.get("estimated_hours", 2.0)),
                        "difficulty": ch.get("difficulty", 3)
                    }
                    topics.append(topic)
                    chapter_details[name] = {
                        "key_concepts": ch.get("key_concepts", []),
                        "summary": ch.get("summary", ""),
                    }
        
        # Fallback to curriculum_topics or input topics
        if not topics:
            for t in state.get("curriculum_topics", []) or input_data.get("topics", []):
                if isinstance(t, dict):
                    topics.append(t)
                    name = t.get("name", "")
                    chapter_details[name] = {
                        "key_concepts": t.get("key_concepts", []),
                        "summary": t.get("summary", ""),
                    }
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
        
        # Ensure all topics are valid dicts with required fields
        sanitized_topics = []
        for t in topics:
            if isinstance(t, dict) and t.get("name"):
                t.setdefault("subject", "General")
                t.setdefault("hours", 2.0)
                t.setdefault("difficulty", 3)
                sanitized_topics.append(t)
            elif isinstance(t, str) and t.strip():
                sanitized_topics.append({"name": t.strip(), "subject": "General", "hours": 2.0, "difficulty": 3})
        topics = sanitized_topics if sanitized_topics else topics
        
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
            if isinstance(daily_slots, str):
                daily_slots = [daily_slots]
            availability = {d: daily_slots for d in
                          ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]}
        
        # Normalize availability: keep only valid day-name keys and ensure list values
        valid_days = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
        normalized_availability = {}
        for k, v in availability.items():
            k_lower = k.lower()
            if k_lower in valid_days:
                if v is None:
                    continue
                if isinstance(v, str):
                    v = [v]
                if isinstance(v, (list, tuple)):
                    normalized_availability[k_lower] = list(v)
        availability = normalized_availability if normalized_availability else {
            "monday": ["18:00-21:00"],
            "tuesday": ["18:00-21:00"],
            "wednesday": ["18:00-21:00"],
            "thursday": ["18:00-21:00"],
            "friday": ["18:00-21:00"],
            "saturday": ["10:00-12:00", "14:00-18:00"],
            "sunday": ["14:00-18:00"]
        }
        
        exams = state.get("exams", []) or input_data.get("exams", [])
        school_schedule = state.get("school_schedule") or input_data.get("school_schedule")
        session_duration = state.get("session_duration", 60)
        
        # Use OR-Tools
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
                
                # Guard: ensure scheduled_sessions is iterable
                if scheduled_sessions is None:
                    scheduled_sessions = []
                
                # Retrieve document content for each chapter to enrich sessions
                doc_ids = state.get("doc_ids", []) or []
                primary_doc_id = doc_ids[0] if doc_ids else None
                
                sessions = []
                for s in scheduled_sessions:
                    topic_name = s["topic"]
                    ch_info = chapter_details.get(topic_name, {})
                    
                    # Build objectives from chapter details
                    objectives = []
                    key_concepts = ch_info.get("key_concepts") or []
                    summary = ch_info.get("summary") or ""
                    
                    if key_concepts and isinstance(key_concepts, (list, tuple)):
                        objectives.append(f"Key concepts: {', '.join(str(c) for c in key_concepts)}")
                    if summary:
                        objectives.append(f"Focus: {summary}")
                    if s.get("notes"):
                        objectives.append(s["notes"])
                    if not objectives:
                        objectives.append(f"Study {topic_name}")
                    
                    # Try to get relevant content from vector store
                    relevant_content = ""
                    if primary_doc_id and s.get("type", "study") == "study":
                        relevant_content = self._get_relevant_content_for_chapter(
                            topic_name, doc_id=primary_doc_id
                        )
                    
                    # Build notes with chapter content
                    notes = ""
                    if relevant_content:
                        content_preview = relevant_content[:500]
                        if len(relevant_content) > 500:
                            content_preview += "..."
                        notes = f"📖 **Chapter Content:**\n{content_preview}"
                    elif summary:
                        notes = f"📖 {summary}"
                    
                    sessions.append(StudySession(
                        session_id=s["id"],
                        title=f"{s['subject']}: {s['topic']}",
                        topic_name=s["topic"],
                        scheduled_date=datetime.strptime(s["date"], "%Y-%m-%d").date(),
                        start_time=s["start_time"],
                        end_time=s["end_time"],
                        duration_minutes=self._calc_duration(s["start_time"], s["end_time"]),
                        priority=PriorityLevel.MEDIUM,
                        status=SessionStatus.SCHEDULED,
                        objectives=objectives,
                        notes=notes,
                        color=s.get("color", "#4A90D9"),
                        session_type=s.get("type", "study")
                    ))
                
                plan_id = str(uuid.uuid4())[:8]
                study_count = len([s for s in sessions if s.session_type == "study"])
                plan = StudyPlan(
                    plan_id=plan_id,
                    user_id=user_id,
                    title="Personalized Study Plan",
                    description=f"Study plan for {len(topics)} topics with chapter content assigned",
                    sessions=sessions,
                    start_date=date.today(),
                    end_date=target_date,
                    discipline_metrics=DisciplineMetrics(total_sessions=study_count)
                )
                
                # Store plan for future rescheduling
                plan_dict = plan.model_dump()
                plan_dict["_topics"] = topics
                plan_dict["_availability"] = availability
                plan_dict["_chapter_details"] = chapter_details
                plan_dict["_exams"] = exams
                plan_dict["_school_schedule"] = school_schedule
                plan_dict["_session_duration"] = session_duration
                plan_dict["_doc_ids"] = doc_ids
                self._active_plans[plan_id] = plan_dict
                
                plan_data = plan.model_dump()
                return {
                    "success": True,
                    "plan": plan_data,
                    "sessions": plan_data.get("sessions", []),
                    "title": plan_data.get("title", "Personalized Study Plan"),
                    "message": f"Generated {len(sessions)} study sessions with chapter content assigned",
                    "sessions_count": len(sessions),
                    "plan_id": plan_id
                }
            except Exception as e:
                import traceback
                traceback.print_exc()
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
    
    # ──────────────────────────────────────────────
    # SESSION STATUS & ADAPTIVE RESCHEDULING
    # ──────────────────────────────────────────────
    
    async def _mark_session_status(self, input_data: Dict) -> Dict:
        """
        Mark a session as completed or missed.
        If missed, triggers automatic rescheduling to compensate.
        """
        plan_id = input_data.get("plan_id")
        session_id = input_data.get("session_id")
        status = input_data.get("status", "completed")  # "completed" or "missed"
        
        if not plan_id or plan_id not in self._active_plans:
            return {"success": False, "message": "Plan not found"}
        
        plan_data = self._active_plans[plan_id]
        sessions = plan_data.get("sessions", [])
        
        # Find and update the session
        target_session = None
        for s in sessions:
            if s["session_id"] == session_id:
                s["status"] = status
                target_session = s
                break
        
        if not target_session:
            return {"success": False, "message": f"Session {session_id} not found"}
        
        # Update metrics
        metrics = plan_data.get("discipline_metrics", {})
        study_sessions = [s for s in sessions if s.get("session_type") == "study"]
        completed = [s for s in study_sessions if s.get("status") == "completed"]
        missed = [s for s in study_sessions if s.get("status") == "missed"]
        
        metrics["completed_sessions"] = len(completed)
        metrics["missed_sessions"] = len(missed)
        total = metrics.get("total_sessions", len(study_sessions))
        metrics["completion_rate"] = round(len(completed) / total * 100, 1) if total > 0 else 0
        
        # Calculate streak
        sorted_study = sorted(study_sessions, key=lambda s: s.get("scheduled_date", ""))
        streak = 0
        for s in reversed(sorted_study):
            if s.get("status") == "completed":
                streak += 1
            elif s.get("status") in ("missed", "scheduled"):
                break
        metrics["current_streak"] = streak
        plan_data["discipline_metrics"] = metrics
        
        result = {
            "success": True,
            "message": f"Session marked as {status}",
            "session_id": session_id,
            "status": status,
            "metrics": metrics,
            "rescheduled": False,
        }
        
        # If missed → trigger full reschedule with OR-Tools
        if status == "missed":
            reschedule_result = await self._reschedule_plan({
                "plan_id": plan_id,
                "missed_session_ids": [session_id],
            })
            result["rescheduled"] = reschedule_result.get("success", False)
            result["new_sessions"] = reschedule_result.get("new_sessions", [])
            result["plan"] = reschedule_result.get("plan")
            result["message"] = (
                f"Session marked as missed. "
                f"{reschedule_result.get('message', 'Rescheduling failed.')}"
            )
        
        return result
    
    async def _reschedule_plan(self, input_data: Dict) -> Dict:
        """
        Reschedule missed sessions by redistributing their content
        into remaining available time slots using OR-Tools.
        
        Strategy:
        1. Identify missed session topics and their remaining hours
        2. Collect ALL future non-missed study sessions (to avoid overlap)
        3. Build a new combined schedule with OR-Tools that includes
           both existing future sessions and makeup sessions
        4. Replace future sessions entirely with the optimised schedule
        """
        plan_id = input_data.get("plan_id")
        missed_session_ids = input_data.get("missed_session_ids", [])
        
        if not plan_id or plan_id not in self._active_plans:
            return {"success": False, "message": "Plan not found"}
        
        plan_data = self._active_plans[plan_id]
        sessions = plan_data.get("sessions", [])
        today = date.today()
        
        # ── 1.  Collect missed topics ──────────────────────────
        missed_topics = []
        for s in sessions:
            if s["session_id"] in missed_session_ids and s.get("session_type") == "study":
                duration_mins = s.get("duration_minutes", 60)
                missed_topics.append({
                    "name": s.get("topic_name", s.get("title", "Unknown")),
                    "subject": s.get("title", "").split(":")[0].strip() if ":" in s.get("title", "") else "General",
                    "hours": duration_mins / 60,
                    "difficulty": 3,
                    "objectives": s.get("objectives", []),
                    "notes": s.get("notes", ""),
                    "color": s.get("color", "#FF6B6B"),
                })
        
        if not missed_topics:
            return {"success": False, "message": "No study sessions to reschedule"}
        
        # ── 2.  Collect remaining future topics (not yet done) ─
        future_topics = []
        past_or_done_sessions = []
        
        for s in sessions:
            s_date_str = s.get("scheduled_date", s.get("date", ""))
            try:
                s_date = datetime.strptime(str(s_date_str), "%Y-%m-%d").date() if isinstance(s_date_str, str) else s_date_str
            except:
                s_date = today
            
            status = s.get("status", "scheduled")
            is_future = s_date > today
            is_study = s.get("session_type") == "study"
            is_missed = s["session_id"] in missed_session_ids
            
            if is_future and is_study and status == "scheduled" and not is_missed:
                # This session needs to be re-planned too (to avoid overlap)
                duration_mins = s.get("duration_minutes", 60)
                future_topics.append({
                    "name": s.get("topic_name", s.get("title", "Unknown")),
                    "subject": s.get("title", "").split(":")[0].strip() if ":" in s.get("title", "") else "General",
                    "hours": duration_mins / 60,
                    "difficulty": 3,
                    "objectives": s.get("objectives", []),
                    "notes": s.get("notes", ""),
                    "color": s.get("color", "#4A90D9"),
                })
            elif not (is_future and is_study and status == "scheduled"):
                # Keep completed, missed (already recorded), breaks, past sessions
                past_or_done_sessions.append(s)
        
        # ── 3.  Combine future + makeup topics ────────────────
        all_topics = []
        
        # Add makeup topics first (higher priority)
        for t in missed_topics:
            all_topics.append({
                "name": f"🔄 {t['name']}",
                "subject": t.get("subject", "General"),
                "hours": t["hours"],
                "difficulty": max(t.get("difficulty", 3), 4),  # boost difficulty → priority
            })
        
        # Add existing future topics
        for t in future_topics:
            all_topics.append({
                "name": t["name"],
                "subject": t.get("subject", "General"),
                "hours": t["hours"],
                "difficulty": t.get("difficulty", 3),
            })
        
        if not all_topics:
            return {"success": False, "message": "Nothing to reschedule"}
        
        # ── 4.  Get plan parameters ───────────────────────────
        end_date_str = plan_data.get("end_date")
        if isinstance(end_date_str, str):
            try:
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except:
                end_date = today + timedelta(days=14)
        else:
            end_date = today + timedelta(days=14)
        
        availability = plan_data.get("_availability", {}) or {}
        session_duration = plan_data.get("_session_duration", 60)
        exams = plan_data.get("_exams", []) or []
        school_schedule = plan_data.get("_school_schedule")
        
        if not availability:
            availability = {d: ["18:00-21:00"] for d in
                          ["monday", "tuesday", "wednesday", "thursday", "friday"]}
            availability["saturday"] = ["10:00-12:00", "14:00-18:00"]
            availability["sunday"] = ["14:00-18:00"]
        
        if "daily" in availability:
            daily_slots = availability["daily"]
            if isinstance(daily_slots, str):
                daily_slots = [daily_slots]
            availability = {d: daily_slots for d in
                          ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]}
        
        # Normalize: keep only valid day keys with list values
        valid_days = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
        availability = {k: (v if isinstance(v, list) else [v] if isinstance(v, str) else [])
                       for k, v in availability.items() if k.lower() in valid_days and v is not None}
        
        # ── 5.  Rebuild schedule with OR-Tools ─────────────────
        if HAS_ORTOOLS:
            try:
                new_scheduled = create_schedule_from_input(
                    topics=all_topics,
                    availability=availability,
                    start_date=today + timedelta(days=1),
                    end_date=end_date,
                    session_duration=session_duration,
                    exams=exams,
                    school_schedule=school_schedule,
                )
                
                # Build new session objects
                max_id = 0
                for s in sessions:
                    try:
                        sid_num = int(s["session_id"].replace("makeup_", "").replace("session_", "").replace("break_", "").replace("review_", ""))
                        max_id = max(max_id, sid_num)
                    except (ValueError, IndexError):
                        pass
                max_id += 100
                
                chapter_details = plan_data.get("_chapter_details", {})
                new_sessions = []
                makeup_count = 0
                
                for i, ns in enumerate(new_scheduled):
                    if ns.get("type", "study") != "study":
                        continue
                    
                    topic_name = ns["topic"]
                    is_makeup = topic_name.startswith("🔄 ")
                    clean_name = topic_name.replace("🔄 ", "")
                    
                    # Find original topic info
                    original = None
                    source = missed_topics if is_makeup else future_topics
                    for t in source:
                        if t["name"] == clean_name:
                            original = t
                            break
                    
                    ch_info = chapter_details.get(clean_name, {})
                    objectives = []
                    if original and original.get("objectives"):
                        objectives = original["objectives"]
                    elif ch_info.get("key_concepts"):
                        objectives.append(f"Key concepts: {', '.join(ch_info['key_concepts'])}")
                    if not objectives:
                        objectives = [f"Study {clean_name}"]
                    
                    notes = ""
                    if is_makeup:
                        notes = f"🔄 **Session de rattrapage** — redistribuée après session manquée.\n"
                        if original and original.get("notes"):
                            notes += original["notes"]
                        makeup_count += 1
                    elif original and original.get("notes"):
                        notes = original["notes"]
                    
                    new_session = {
                        "session_id": f"{'makeup' if is_makeup else 'session'}_{max_id + i}",
                        "title": f"{'🔄 ' if is_makeup else ''}{ns['subject']}: {clean_name}",
                        "topic_name": clean_name,
                        "scheduled_date": ns["date"],
                        "date": ns["date"],
                        "start_time": ns["start_time"],
                        "end_time": ns["end_time"],
                        "duration_minutes": self._calc_duration(ns["start_time"], ns["end_time"]),
                        "priority": "high" if is_makeup else "medium",
                        "status": "scheduled",
                        "objectives": objectives,
                        "notes": notes,
                        "is_review_session": False,
                        "is_makeup_session": is_makeup,
                        "color": "#FF6B6B" if is_makeup else ns.get("color", "#4A90D9"),
                        "session_type": "study",
                    }
                    new_sessions.append(new_session)
                
                # ── 6.  Rebuild full session list ──────────────────
                # Keep past/done sessions, replace future with new schedule
                rebuilt_sessions = past_or_done_sessions + new_sessions
                rebuilt_sessions.sort(key=lambda s: (
                    str(s.get("scheduled_date", s.get("date", ""))),
                    s.get("start_time", "")
                ))
                plan_data["sessions"] = rebuilt_sessions
                
                # Record adaptation
                adaptations = plan_data.get("adaptations", [])
                adaptations.append({
                    "adaptation_id": str(uuid.uuid4())[:8],
                    "timestamp": datetime.now().isoformat(),
                    "adaptation_type": "reschedule_missed",
                    "reason": f"Missed {len(missed_session_ids)} session(s) — full reschedule",
                    "details": {
                        "missed_sessions": missed_session_ids,
                        "makeup_sessions_created": makeup_count,
                        "total_future_sessions_replanned": len(new_sessions),
                    }
                })
                plan_data["adaptations"] = adaptations
                
                # Update metrics
                metrics = plan_data.get("discipline_metrics", {})
                all_study = [s for s in rebuilt_sessions if s.get("session_type") == "study"]
                metrics["total_sessions"] = len(all_study)
                plan_data["discipline_metrics"] = metrics
                
                return {
                    "success": True,
                    "message": f"🔄 Emploi du temps réorganisé : {makeup_count} session(s) de rattrapage + {len(new_sessions) - makeup_count} session(s) futures repositionnées",
                    "new_sessions": new_sessions,
                    "total_sessions": len(rebuilt_sessions),
                    "plan": {
                        "sessions": rebuilt_sessions,
                        "discipline_metrics": metrics,
                    }
                }
            except Exception as e:
                import traceback
                traceback.print_exc()
                return {"success": False, "message": f"Rescheduling error: {str(e)}"}
        else:
            return {"success": False, "message": "OR-Tools not available for rescheduling"}
    
    def _calc_duration(self, start: str, end: str) -> int:
        """Calculate duration in minutes."""
        try:
            sh, sm = map(int, start.split(":"))
            eh, em = map(int, end.split(":"))
            return (eh * 60 + em) - (sh * 60 + sm)
        except:
            return 60
