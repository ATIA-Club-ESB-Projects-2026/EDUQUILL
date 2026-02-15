"""
Recommendation Agent.

Analyses a student's learning activity (chat topics, voice queries,
study-plan subjects, translations, uploaded documents) and uses the
Groq LLM to generate personalised, real-world resource recommendations.
"""

import json
import logging
import os
from collections import Counter
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.models.database import StudentActivity, User, SessionLocal
from backend.core.llm_manager import get_llm, get_groq_api_key, DEFAULT_MODEL, DEFAULT_PROVIDER
from backend.schemas.recommendations import (
    LearningProfile,
    RecommendationCategory,
    RecommendationItem,
    RecommendationResponse,
)

logger = logging.getLogger(__name__)

# ────────────────────────────────────────────────────────────────────
# 1.  Build the learner profile from activity data
# ────────────────────────────────────────────────────────────────────

def _build_learning_profile(
    user_id: str,
    days: int = 90,
    db: Optional[Session] = None,
) -> LearningProfile:
    """
    Aggregate StudentActivity rows into a compact learning profile that
    the LLM can reason about.
    """
    own_session = db is None
    if own_session:
        db = SessionLocal()

    try:
        since = datetime.utcnow() - timedelta(days=days)

        rows = (
            db.query(StudentActivity)
            .filter(
                StudentActivity.user_id == user_id,
                StudentActivity.created_at >= since,
            )
            .order_by(StudentActivity.created_at.desc())
            .all()
        )

        topics: list[str] = []
        features: Counter = Counter()
        languages: set[str] = set()
        study_subjects: set[str] = set()
        doc_names: set[str] = set()
        doc_subjects: set[str] = set()
        dates: set[str] = set()
        queries: list[str] = []
        exams: list[str] = []

        for row in rows:
            features[row.feature] += 1
            dates.add(row.created_at.strftime("%Y-%m-%d") if row.created_at else "")

            if row.topic:
                topics.append(row.topic)

            detail = row.detail or {}

            # chat / voice queries
            if row.feature in ("chat", "voice"):
                q = detail.get("query") or detail.get("user_text") or ""
                if q:
                    queries.append(q)

            # translation languages
            if row.feature == "translation":
                for key in ("source_lang", "target_lang", "user_lang"):
                    lang = detail.get(key)
                    if lang:
                        languages.add(lang)

            # study plan subjects + exams
            if row.feature == "study_plan":
                subj = detail.get("subject") or detail.get("topic") or ""
                if subj:
                    study_subjects.add(subj)
                # From generate action — topics list
                for t in (detail.get("topics") or []):
                    if isinstance(t, str) and t.strip():
                        study_subjects.add(t.strip())
                # From generate action — exams list
                for e in (detail.get("exams") or []):
                    if isinstance(e, str) and e.strip():
                        exams.append(e.strip())

            # documents
            if row.feature == "documents":
                fname = detail.get("filename") or ""
                if fname:
                    doc_names.add(fname)
                # Topics extracted from uploaded docs
                for t in (detail.get("topics") or []):
                    if isinstance(t, str) and t.strip():
                        doc_subjects.add(t.strip())

        # Determine top topics via frequency
        topic_counts = Counter(t.lower().strip() for t in topics if t.strip())
        top_topics = [t for t, _ in topic_counts.most_common(10)]

        # Heuristic weak / strong areas
        # Topics asked about many times ⇒ student struggles ⇒ weak area
        weak = [t for t, c in topic_counts.most_common(5) if c >= 3]
        strong: list[str] = []

        # De-dup exams
        unique_exams = list(dict.fromkeys(exams))

        return LearningProfile(
            top_topics=top_topics,
            total_interactions=len(rows),
            features_used=list(features.keys()),
            weak_areas=weak,
            strong_areas=strong,
            study_plan_subjects=list(study_subjects),
            languages_used=list(languages),
            documents_uploaded=list(doc_names),
            activity_days=len(dates),
            recent_queries=queries[:20],      # last 20 questions
            upcoming_exams=unique_exams[:10],  # up to 10 exams
            document_subjects=list(doc_subjects),
        )

    finally:
        if own_session:
            db.close()


# ────────────────────────────────────────────────────────────────────
# 2.  LLM-powered recommendation generation
# ────────────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """\
You are an expert educational advisor AI. Based on the student's learning profile
below, generate specific, real-world resource recommendations that can help them
improve. You must output ONLY valid JSON — no markdown, no explanation.

Output format (strict JSON):
{
  "categories": [
    {
      "category": "Category Name",
      "emoji": "📖",
      "items": [
        {
          "title": "Resource Title",
          "description": "1–2 sentence description of the resource",
          "source": "Platform or Publisher Name",
          "url": "https://real-url-or-null",
          "type": "course|video|book|paper|tutorial|exercise|certification",
          "relevance": 85,
          "reason": "Why this is helpful for this student",
          "difficulty": "beginner|intermediate|advanced",
          "estimated_time": "e.g. 4 hours, 6 weeks"
        }
      ]
    }
  ]
}

Rules:
1. Generate 4–5 categories with 2–4 items each.
2. Categories should cover: courses/MOOCs, video resources, reading materials,
   practice/projects, and optionally certifications.
3. Recommend REAL resources that actually exist (Coursera, Khan Academy, MIT
   OpenCourseWare, YouTube channels like 3Blue1Brown, freeCodeCamp, Kaggle,
   arXiv papers, O'Reilly books, etc.).
4. Relevance scores should reflect how well the resource matches the student's
   actual topics and weak areas.
5. Give diverse difficulty levels and time commitments.
6. If the student has weak areas, prioritise resources that address those.
7. If the student has upcoming exams, prioritise exam-prep resources for those
   specific subjects (practice tests, crash courses, review materials).
8. If the student has uploaded course materials about specific subjects, recommend
   complementary resources in those exact subject areas.
9. Analyse the student's recent questions to identify knowledge gaps — recommend
   resources that fill those specific gaps.
10. URLs should be realistic (real domain, realistic path) or null if unsure.
11. Output ONLY the JSON object. No markdown fences, no commentary.
"""


def _user_prompt(profile: LearningProfile) -> str:
    parts = ["## Student Learning Profile\n"]
    if profile.top_topics:
        parts.append(f"**Top topics studied:** {', '.join(profile.top_topics)}")
    if profile.weak_areas:
        parts.append(f"**Weak areas (repeatedly asked):** {', '.join(profile.weak_areas)}")
    if profile.strong_areas:
        parts.append(f"**Strong areas:** {', '.join(profile.strong_areas)}")
    if profile.upcoming_exams:
        parts.append(f"**Upcoming exams / assessments:** {', '.join(profile.upcoming_exams)}")
    if profile.study_plan_subjects:
        parts.append(f"**Study plan subjects:** {', '.join(profile.study_plan_subjects)}")
    if profile.documents_uploaded:
        parts.append(f"**Documents uploaded:** {', '.join(profile.documents_uploaded)}")
    if profile.document_subjects:
        parts.append(f"**Subjects from uploaded course materials:** {', '.join(profile.document_subjects)}")
    if profile.features_used:
        parts.append(f"**Features used:** {', '.join(profile.features_used)}")
    if profile.languages_used:
        parts.append(f"**Languages used:** {', '.join(profile.languages_used)}")
    parts.append(f"**Total interactions:** {profile.total_interactions}")
    parts.append(f"**Days active:** {profile.activity_days}")

    # Include a sample of recent queries so the LLM can see actual questions
    if profile.recent_queries:
        sample = profile.recent_queries[:10]
        parts.append("\n**Recent questions asked by the student:**")
        for i, q in enumerate(sample, 1):
            parts.append(f"  {i}. {q}")

    parts.append(
        "\nGenerate personalised resource recommendations for this student. "
        "Pay special attention to their weak areas, upcoming exams, and the "
        "subjects from their uploaded course materials."
    )
    return "\n".join(parts)


async def generate_recommendations(
    user_id: str,
    days: int = 90,
    model: str | None = None,
    provider_type: str | None = None,
    api_key: str | None = None,
    db: Optional[Session] = None,
) -> RecommendationResponse:
    """
    Build a learning profile from the student's activity data and ask the
    LLM to generate personalised recommendations.
    """
    from langchain_core.messages import SystemMessage, HumanMessage

    profile = _build_learning_profile(user_id, days=days, db=db)

    # If the student has no activity at all, return generic starter recs
    if profile.total_interactions == 0 and not profile.top_topics:
        return _generic_recommendations(profile)

    llm = get_llm(
        model=model or DEFAULT_MODEL,
        provider_type=provider_type or DEFAULT_PROVIDER,
        api_key=api_key or get_groq_api_key(),
        temperature=0.7,
    )

    user_msg = _user_prompt(profile)
    logger.info("Generating recommendations for user %s", user_id)

    response = await llm.ainvoke([
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=user_msg),
    ])

    raw = response.content.strip()
    # Strip any markdown code fences the LLM might add
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("LLM returned invalid JSON for recommendations: %s", raw[:500])
        return _generic_recommendations(profile)

    categories: list[RecommendationCategory] = []
    for cat in data.get("categories", []):
        items: list[RecommendationItem] = []
        for itm in cat.get("items", []):
            try:
                items.append(RecommendationItem(
                    title=itm.get("title", "Untitled"),
                    description=itm.get("description", ""),
                    source=itm.get("source", ""),
                    url=itm.get("url"),
                    type=itm.get("type", "course"),
                    relevance=max(0, min(100, int(itm.get("relevance", 70)))),
                    reason=itm.get("reason", ""),
                    difficulty=itm.get("difficulty", "intermediate"),
                    estimated_time=itm.get("estimated_time"),
                ))
            except Exception:
                continue
        if items:
            categories.append(RecommendationCategory(
                category=cat.get("category", "Resources"),
                emoji=cat.get("emoji", "📚"),
                items=items,
            ))

    if not categories:
        return _generic_recommendations(profile)

    return RecommendationResponse(
        categories=categories,
        learning_profile=profile,
        generated_at=datetime.utcnow().isoformat(),
    )


# ────────────────────────────────────────────────────────────────────
# 3.  Fallback: generic starter recommendations (no activity yet)
# ────────────────────────────────────────────────────────────────────

def _generic_recommendations(profile: LearningProfile) -> RecommendationResponse:
    """Return a sensible set of beginner-friendly recommendations."""
    return RecommendationResponse(
        categories=[
            RecommendationCategory(
                category="Getting Started",
                emoji="🚀",
                items=[
                    RecommendationItem(
                        title="Learning How to Learn",
                        description="Science-backed techniques for mastering tough subjects — the most popular MOOC ever.",
                        source="Coursera",
                        url="https://www.coursera.org/learn/learning-how-to-learn",
                        type="course",
                        relevance=95,
                        reason="Foundational course to improve how you study any subject.",
                        difficulty="beginner",
                        estimated_time="4 weeks",
                    ),
                    RecommendationItem(
                        title="Study With Me — Pomodoro Technique",
                        description="Guided study sessions using the Pomodoro technique to build focus.",
                        source="YouTube",
                        url="https://www.youtube.com/results?search_query=pomodoro+study+with+me",
                        type="video",
                        relevance=88,
                        reason="Build productive study habits from day one.",
                        difficulty="beginner",
                        estimated_time="25 minutes per session",
                    ),
                ],
            ),
            RecommendationCategory(
                category="Explore Subjects",
                emoji="🔍",
                items=[
                    RecommendationItem(
                        title="Khan Academy",
                        description="Free courses across math, science, computing, and humanities with adaptive exercises.",
                        source="Khan Academy",
                        url="https://www.khanacademy.org",
                        type="course",
                        relevance=90,
                        reason="Covers nearly every subject and adapts to your level.",
                        difficulty="beginner",
                        estimated_time="Self-paced",
                    ),
                    RecommendationItem(
                        title="MIT OpenCourseWare",
                        description="Free lecture notes, exams, and videos from MIT courses.",
                        source="MIT OCW",
                        url="https://ocw.mit.edu",
                        type="course",
                        relevance=82,
                        reason="University-level material to deepen understanding.",
                        difficulty="intermediate",
                        estimated_time="Self-paced",
                    ),
                ],
            ),
            RecommendationCategory(
                category="Tips & Tools",
                emoji="💡",
                items=[
                    RecommendationItem(
                        title="Use the EduQuill Chat",
                        description="Ask questions about your course materials and get instant AI-powered answers.",
                        source="EduQuill",
                        url="/chat",
                        type="tutorial",
                        relevance=98,
                        reason="Start by uploading documents and chatting — the more you use it, the better your recommendations become!",
                        difficulty="beginner",
                        estimated_time="5 minutes",
                    ),
                    RecommendationItem(
                        title="Create a Study Plan",
                        description="Let EduQuill build an optimised study schedule around your availability.",
                        source="EduQuill",
                        url="/study-plan",
                        type="tutorial",
                        relevance=96,
                        reason="Structured study sessions improve retention by 40%.",
                        difficulty="beginner",
                        estimated_time="10 minutes",
                    ),
                ],
            ),
        ],
        learning_profile=profile,
        generated_at=datetime.utcnow().isoformat(),
    )
