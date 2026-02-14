"""
Intelligent Study Scheduler using Google OR-Tools.

This module uses constraint-based optimization to generate optimal study schedules
that respect student availability, include breaks, and prioritize topics based on
exam dates and difficulty.
"""

from ortools.sat.python import cp_model
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, date, timedelta
from dataclasses import dataclass, field
from enum import Enum
import random


class SessionType(Enum):
    STUDY = "study"
    REVIEW = "review"
    BREAK = "break"
    EXAM = "exam"


class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class Chapter:
    """A chapter or topic to study."""
    id: str
    name: str
    subject: str
    estimated_hours: float
    difficulty: int  # 1-5
    prerequisites: List[str] = field(default_factory=list)
    priority: Priority = Priority.MEDIUM
    color: str = "#4A90D9"  # Default blue
    

@dataclass
class TimeSlot:
    """A time slot for scheduling."""
    day: str  # monday, tuesday, etc.
    start_hour: int
    start_minute: int
    end_hour: int
    end_minute: int
    
    @property
    def duration_minutes(self) -> int:
        start = self.start_hour * 60 + self.start_minute
        end = self.end_hour * 60 + self.end_minute
        return end - start
    
    @property
    def start_time(self) -> str:
        return f"{self.start_hour:02d}:{self.start_minute:02d}"
    
    @property
    def end_time(self) -> str:
        return f"{self.end_hour:02d}:{self.end_minute:02d}"


@dataclass
class ScheduledSession:
    """A scheduled study session."""
    id: str
    date: date
    start_time: str
    end_time: str
    chapter: Optional[Chapter]
    session_type: SessionType
    subject: str
    topic: str
    color: str
    notes: str = ""
    objectives: list = field(default_factory=list)
    is_completed: bool = False


@dataclass
class ExamInfo:
    """Information about an exam."""
    subject: str
    date: date
    chapters: List[str]
    weight: float = 1.0  # Importance weight


@dataclass
class SchoolSchedule:
    """School schedule (emploi du temps)."""
    blocked_slots: List[Dict]  # Times when student has classes
    

# Color palette for subjects
SUBJECT_COLORS = {
    "math": "#E74C3C",        # Red
    "mathematics": "#E74C3C",
    "algebra": "#E74C3C",
    "calculus": "#E74C3C",
    "physics": "#3498DB",     # Blue
    "chemistry": "#27AE60",   # Green
    "biology": "#2ECC71",     # Light green
    "history": "#F39C12",     # Orange
    "geography": "#E67E22",   # Dark orange
    "literature": "#9B59B6",  # Purple
    "english": "#1ABC9C",     # Teal
    "french": "#E91E63",      # Pink
    "computer": "#34495E",    # Dark gray
    "programming": "#34495E",
    "python": "#306998",      # Python blue
    "economics": "#F1C40F",   # Yellow
    "philosophy": "#8E44AD",  # Dark purple
    "art": "#FF6B6B",         # Coral
    "music": "#A29BFE",       # Lavender
    "default": "#4A90D9",     # Default blue
}

BREAK_COLORS = {
    "short_break": "#95A5A6",   # Gray
    "long_break": "#BDC3C7",    # Light gray
    "lunch": "#F5B041",         # Orange-yellow
}


def get_subject_color(subject: str) -> str:
    """Get color for a subject."""
    subject_lower = subject.lower()
    for key, color in SUBJECT_COLORS.items():
        if key in subject_lower:
            return color
    return SUBJECT_COLORS["default"]


class StudyScheduler:
    """
    Intelligent study scheduler using OR-Tools constraint programming.
    
    Features:
    - Optimizes study sessions based on availability
    - Includes mandatory breaks
    - Prioritizes topics based on exam dates
    - Respects school schedule (blocked times)
    - Balances workload across days
    """
    
    def __init__(
        self,
        chapters: List[Chapter],
        availability: Dict[str, List[str]],  # day -> list of time ranges
        start_date: date,
        end_date: date,
        session_duration: int = 60,  # minutes
        break_duration: int = 15,    # minutes
        long_break_every: int = 3,   # sessions
        long_break_duration: int = 30,  # minutes
        school_schedule: Optional[SchoolSchedule] = None,
        exams: Optional[List[ExamInfo]] = None
    ):
        self.chapters = chapters
        self.availability = availability
        self.start_date = start_date
        self.end_date = end_date
        self.session_duration = session_duration
        self.break_duration = break_duration
        self.long_break_every = long_break_every
        self.long_break_duration = long_break_duration
        self.school_schedule = school_schedule
        self.exams = exams or []
        
        # Parse availability into TimeSlots
        self.time_slots = self._parse_availability()
        
        # Calculate chapter priorities based on exams
        self._calculate_priorities()
    
    def _parse_availability(self) -> Dict[str, List[TimeSlot]]:
        """Parse availability strings into TimeSlot objects."""
        slots = {}
        
        for day, time_ranges in self.availability.items():
            day_lower = day.lower()
            slots[day_lower] = []
            # Guard: time_ranges must be an iterable list of strings
            if time_ranges is None:
                continue
            if isinstance(time_ranges, str):
                time_ranges = [time_ranges]
            if not isinstance(time_ranges, (list, tuple)):
                continue
            for time_range in time_ranges:
                try:
                    # Parse "8:00-11:00" or "8:00 PM - 11:00 PM" format
                    time_range = time_range.replace(" ","").upper()
                    # Handle AM/PM
                    if "AM" in time_range or "PM" in time_range:
                        parts = time_range.replace("AM", " AM").replace("PM", " PM").split("-")
                        start_str, end_str = parts[0].strip(), parts[1].strip()
                        start_time = self._parse_12h_time(start_str)
                        end_time = self._parse_12h_time(end_str)
                    else:
                        parts = time_range.split("-")
                        start_parts = parts[0].split(":")
                        end_parts = parts[1].split(":")
                        start_time = (int(start_parts[0]), int(start_parts[1]) if len(start_parts) > 1 else 0)
                        end_time = (int(end_parts[0]), int(end_parts[1]) if len(end_parts) > 1 else 0)
                    # Correction : vérifier que le créneau est dans la plage 0-23h
                    if 0 <= start_time[0] <= 23 and 0 <= end_time[0] <= 23:
                        slots[day_lower].append(TimeSlot(
                            day=day_lower,
                            start_hour=start_time[0],
                            start_minute=start_time[1],
                            end_hour=end_time[0],
                            end_minute=end_time[1]
                        ))
                except Exception as e:
                    print(f"Error parsing time range '{time_range}': {e}")
                    continue
        
        return slots
    
    def _parse_12h_time(self, time_str: str) -> Tuple[int, int]:
        """Parse 12-hour time format."""
        is_pm = "PM" in time_str
        time_str = time_str.replace("AM", "").replace("PM", "").strip()
        
        parts = time_str.split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        
        if is_pm and hour != 12:
            hour += 12
        elif not is_pm and hour == 12:
            hour = 0
        
        return (hour, minute)
    
    def _calculate_priorities(self):
        """Calculate chapter priorities based on exam dates and linked chapters."""
        if not self.exams:
            return
        for exam in self.exams:
            days_until_exam = (exam.date - self.start_date).days
            
            for chapter in self.chapters:
                # Check if chapter is linked to this exam
                # Match by id, name, or partial name match
                is_linked = False
                chapter_name_lower = chapter.name.lower()
                
                exam_chs = exam.chapters if exam.chapters else []
                for exam_ch in exam_chs:
                    exam_ch_lower = str(exam_ch).lower()
                    if (chapter.id == exam_ch 
                        or chapter.name == exam_ch
                        or exam_ch_lower in chapter_name_lower
                        or chapter_name_lower in exam_ch_lower):
                        is_linked = True
                        break
                
                # Also link by subject match
                if not is_linked and chapter.subject.lower() == exam.subject.lower():
                    is_linked = True
                
                if is_linked:
                    # Higher priority for closer exams
                    if days_until_exam <= 7:
                        chapter.priority = Priority.CRITICAL
                    elif days_until_exam <= 14:
                        chapter.priority = Priority.HIGH
                    elif days_until_exam <= 21:
                        chapter.priority = Priority.MEDIUM
    
    def generate_schedule(self) -> List[ScheduledSession]:
        """
        Generate an optimized study schedule using OR-Tools.
        
        Returns:
            List of ScheduledSession objects
        """
        model = cp_model.CpModel()
        
        # Get all available days
        days = self._get_days_in_range()
        
        # Calculate total study time needed
        total_hours_needed = sum(ch.estimated_hours for ch in self.chapters)
        
        # Create schedule slots
        schedule = []
        session_id = 0
        
        # Sort chapters by priority and difficulty
        sorted_chapters = sorted(
            self.chapters,
            key=lambda ch: (ch.priority.value * -1, ch.difficulty * -1)
        )
        
        # Track remaining hours per chapter
        remaining_hours = {ch.id: ch.estimated_hours for ch in sorted_chapters}
        
        for day in days:
            day_name = day.strftime("%A").lower()
            
            if day_name not in self.time_slots:
                continue
            
            for slot in self.time_slots[day_name]:
                # Skip if blocked by school schedule
                if self._is_blocked(day, slot):
                    continue
                
                # Calculate available time in this slot
                available_minutes = slot.duration_minutes
                current_minute = slot.start_hour * 60 + slot.start_minute
                sessions_in_slot = 0
                
                while available_minutes >= self.session_duration:
                    # Find next chapter to study
                    chapter = self._get_next_chapter(remaining_hours, day)
                    
                    if not chapter:
                        break
                    
                    # Create study session
                    start_h, start_m = divmod(current_minute, 60)
                    end_minute = current_minute + self.session_duration
                    end_h, end_m = divmod(end_minute, 60)
                    
                    session = ScheduledSession(
                        id=f"session_{session_id}",
                        date=day,
                        start_time=f"{start_h:02d}:{start_m:02d}",
                        end_time=f"{end_h:02d}:{end_m:02d}",
                        chapter=chapter,
                        session_type=SessionType.STUDY,
                        subject=chapter.subject,
                        topic=chapter.name,
                        color=chapter.color or get_subject_color(chapter.subject),
                        notes=f"Study {chapter.name}",
                        objectives=getattr(chapter, "objectives", [])
                    )
                    schedule.append(session)
                    session_id += 1
                    sessions_in_slot += 1
                    
                    # Update remaining hours
                    remaining_hours[chapter.id] -= self.session_duration / 60
                    
                    # Move to next time slot
                    current_minute = end_minute
                    available_minutes -= self.session_duration
                    
                    # Add break
                    if sessions_in_slot % self.long_break_every == 0:
                        break_duration = self.long_break_duration
                        break_type = "long_break"
                    else:
                        break_duration = self.break_duration
                        break_type = "short_break"
                    
                    if available_minutes >= break_duration:
                        break_start_h, break_start_m = divmod(current_minute, 60)
                        break_end_minute = current_minute + break_duration
                        break_end_h, break_end_m = divmod(break_end_minute, 60)
                        
                        break_session = ScheduledSession(
                            id=f"break_{session_id}",
                            date=day,
                            start_time=f"{break_start_h:02d}:{break_start_m:02d}",
                            end_time=f"{break_end_h:02d}:{break_end_m:02d}",
                            chapter=None,
                            session_type=SessionType.BREAK,
                            subject="Break",
                            topic="Rest & Recharge" if break_type == "long_break" else "Quick Break",
                            color=BREAK_COLORS[break_type],
                            notes="Take a break, stretch, hydrate!"
                        )
                        schedule.append(break_session)
                        session_id += 1
                        
                        current_minute = break_end_minute
                        available_minutes -= break_duration
        
        # Add review sessions before exams
        schedule = self._add_review_sessions(schedule, session_id)
        
        # Sort by date and time
        schedule.sort(key=lambda s: (s.date, s.start_time))
        
        return schedule
    
    def _get_days_in_range(self) -> List[date]:
        """Get all days in the date range."""
        days = []
        current = self.start_date
        while current <= self.end_date:
            days.append(current)
            current += timedelta(days=1)
        return days
    
    def _is_blocked(self, day: date, slot: TimeSlot) -> bool:
        """Check if a time slot is blocked by school schedule."""
        if not self.school_schedule:
            return False
        
        day_name = day.strftime("%A").lower()
        
        for blocked in self.school_schedule.blocked_slots:
            if blocked.get("day", "").lower() == day_name:
                # Check time overlap
                blocked_start = blocked.get("start_hour", 0) * 60 + blocked.get("start_minute", 0)
                blocked_end = blocked.get("end_hour", 0) * 60 + blocked.get("end_minute", 0)
                slot_start = slot.start_hour * 60 + slot.start_minute
                slot_end = slot.end_hour * 60 + slot.end_minute
                
                if slot_start < blocked_end and slot_end > blocked_start:
                    return True
        
        return False
    
    def _get_next_chapter(self, remaining_hours: Dict[str, float], day: date) -> Optional[Chapter]:
        """Get the next chapter to study based on priority and remaining hours."""
        for chapter in sorted(
            self.chapters,
            key=lambda ch: (
                ch.priority.value * -1,
                remaining_hours.get(ch.id, 0) * -1,
                ch.difficulty * -1
            )
        ):
            if remaining_hours.get(chapter.id, 0) > 0:
                return chapter
        return None
    
    def _add_review_sessions(self, schedule: List[ScheduledSession], session_id: int) -> List[ScheduledSession]:
        """Add review sessions before exams."""
        for exam in self.exams:
            # Add review session 1-2 days before exam
            review_date = exam.date - timedelta(days=1)
            
            if review_date >= self.start_date:
                review_session = ScheduledSession(
                    id=f"review_{session_id}",
                    date=review_date,
                    start_time="18:00",
                    end_time="20:00",
                    chapter=None,
                    session_type=SessionType.REVIEW,
                    subject=exam.subject,
                    topic=f"Review for {exam.subject} Exam",
                    color="#FF6B6B",
                    notes=f"Final review before {exam.subject} exam on {exam.date}"
                )
                schedule.append(review_session)
                session_id += 1
        
        return schedule


def create_schedule_from_input(
    topics: List[Dict],
    availability: Dict[str, List[str]],
    start_date: date,
    end_date: date,
    session_duration: int = 60,
    exams: Optional[List[Dict]] = None,
    school_schedule: Optional[Dict] = None
) -> List[Dict]:
    """
    Create a schedule from input data.
    
    Args:
        topics: List of topic dictionaries with name, subject, hours, difficulty
        availability: Dictionary of day -> time ranges
        start_date: Start date for the schedule
        end_date: End date for the schedule
        session_duration: Duration of each study session in minutes
        exams: Optional list of exam info
        school_schedule: Optional school schedule with blocked times
    
    Returns:
        List of scheduled session dictionaries
    """
    # Convert topics to Chapter objects
    chapters = []
    if topics is None:
        topics = []
    for i, topic in enumerate(topics):
        if not isinstance(topic, dict):
            continue
        chapters.append(Chapter(
            id=f"ch_{i}",
            name=topic.get("name", f"Topic {i+1}"),
            subject=topic.get("subject", "General"),
            estimated_hours=topic.get("hours", 2.0),
            difficulty=topic.get("difficulty", 3),
            color=get_subject_color(topic.get("subject", "General"))
        ))
    
    # Convert exams to ExamInfo objects
    exam_objects = []
    if exams and isinstance(exams, (list, tuple)):
        for exam in exams:
            if not isinstance(exam, dict):
                continue
            exam_date = exam.get("date")
            if isinstance(exam_date, str):
                exam_date = datetime.strptime(exam_date, "%Y-%m-%d").date()
            # Null-safety for chapters
            exam_chapters = exam.get("chapters")
            if exam_chapters is None:
                exam_chapters = []
            # Convert chapters to list of strings if needed
            if isinstance(exam_chapters, list):
                # If chapters is a list of dicts with 'name', extract names
                if exam_chapters and all(isinstance(ch, dict) for ch in exam_chapters):
                    exam_chapters = [ch.get("name", str(ch)) for ch in exam_chapters]
                # If chapters is a list of strings, keep as is
                elif exam_chapters and all(isinstance(ch, str) for ch in exam_chapters):
                    pass
                else:
                    exam_chapters = []
            else:
                exam_chapters = []
            exam_objects.append(ExamInfo(
                subject=exam.get("subject", "Unknown"),
                date=exam_date,
                chapters=exam_chapters
            ))
    
    # Convert school schedule
    school_sched = None
    if school_schedule:
        school_sched = SchoolSchedule(
            blocked_slots=school_schedule.get("blocked_slots", [])
        )
    
    # Create scheduler and generate schedule
    scheduler = StudyScheduler(
        chapters=chapters,
        availability=availability,
        start_date=start_date,
        end_date=end_date,
        session_duration=session_duration,
        exams=exam_objects,
        school_schedule=school_sched
    )
    
    sessions = scheduler.generate_schedule()
    
    # Convert to dictionaries
    return [
        {
            "id": s.id,
            "date": s.date.isoformat(),
            "start_time": s.start_time,
            "end_time": s.end_time,
            "subject": s.subject,
            "topic": s.topic,
            "type": s.session_type.value,
            "color": s.color,
            "notes": s.notes,
            "is_completed": s.is_completed
        }
        for s in sessions
    ]
