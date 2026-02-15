"""
Teacher Dashboard API.

Provides aggregated analytics about student usage patterns so teachers
can identify struggling students, popular topics, study-plan adherence,
and get AI-powered teaching recommendations.
"""

import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.models.database import get_db, User, StudentActivity
from backend.core.auth import require_role
from backend.core.llm_manager import get_llm, get_groq_api_key, DEFAULT_MODEL, DEFAULT_PROVIDER

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/teacher", tags=["teacher"])


def _serialize_dt(dt: datetime) -> str:
    return dt.isoformat() if dt else None


def _relative_time(dt: datetime) -> str:
    """Human-friendly relative time."""
    now = datetime.utcnow()
    diff = now - dt
    seconds = int(diff.total_seconds())
    if seconds < 60:
        return "Just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} min ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days == 1:
        return "Yesterday"
    if days < 7:
        return f"{days} days ago"
    weeks = days // 7
    if weeks < 5:
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    return dt.strftime("%b %d")


def _build_activity_desc(feature: str, action: str, detail: dict) -> str:
    """Build a short description for an activity event."""
    if feature == "chat" and action == "query":
        q = detail.get("query", "")
        return f"Asked: \"{q[:60]}{'…' if len(q) > 60 else ''}\"" if q else "Asked a question"
    if feature == "voice":
        q = detail.get("user_text") or detail.get("query", "")
        return f"Voice: \"{q[:60]}{'…' if len(q) > 60 else ''}\"" if q else "Voice session"
    if feature == "translation":
        src = detail.get("source_lang", "")
        tgt = detail.get("target_lang", "")
        return f"Translated ({src} → {tgt})" if src and tgt else "Translated content"
    if feature == "study_plan" and action == "generate":
        topics = detail.get("topics", [])
        return f"Created study plan: {', '.join(topics[:3])}" if topics else "Created a study plan"
    if feature == "study_plan" and action == "mark_session":
        return f"Marked session as {detail.get('status', 'completed')}"
    if feature == "documents" and action == "upload":
        fname = detail.get("filename", "")
        return f"Uploaded \"{fname}\"" if fname else "Uploaded a document"
    return f"{feature}: {action}"


@router.get("/dashboard")
async def dashboard(
    days: int = 30,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    """
    Return a rich analytics payload for the teacher dashboard.

    Includes: KPIs, per-student cards, difficulty insights,
    engagement metrics, at-risk detection, activity trends,
    and class-wide aggregated insights.
    """
    since = datetime.utcnow() - timedelta(days=days)
    now = datetime.utcnow()

    # ── Fetch all student activities in the window ──
    activities = (
        db.query(StudentActivity)
        .filter(StudentActivity.created_at >= since)
        .order_by(StudentActivity.created_at.desc())
        .all()
    )

    # ── Fetch all students ──
    students = db.query(User).filter(User.role == "student").all()
    student_map = {s.id: s for s in students}

    # ── Per-student aggregation ──
    per_student: dict = defaultdict(lambda: {
        "total_interactions": 0,
        "features": Counter(),
        "topics": Counter(),
        "recent_queries": [],
        "study_plan_completed": 0,
        "study_plan_missed": 0,
        "study_plans_generated": 0,
        "languages_used": set(),
        "days_active": set(),
        "doc_uploads": 0,
        "translations": 0,
        "exams": [],
        "study_subjects": set(),
        "first_activity": None,
        "last_activity": None,
    })

    # Global counters
    global_features = Counter()
    global_topics = Counter()
    global_daily = Counter()
    global_hourly = Counter()
    topic_questions: dict = defaultdict(list)
    all_queries: list = []

    for act in activities:
        uid = act.user_id
        if uid not in student_map:
            continue

        bucket = per_student[uid]
        bucket["total_interactions"] += 1
        bucket["features"][act.feature] += 1
        bucket["days_active"].add(act.created_at.strftime("%Y-%m-%d"))

        if bucket["first_activity"] is None or act.created_at < bucket["first_activity"]:
            bucket["first_activity"] = act.created_at
        if bucket["last_activity"] is None or act.created_at > bucket["last_activity"]:
            bucket["last_activity"] = act.created_at

        if act.topic:
            bucket["topics"][act.topic] += 1
            global_topics[act.topic] += 1

        global_features[act.feature] += 1
        global_daily[act.created_at.strftime("%Y-%m-%d")] += 1
        global_hourly[act.created_at.hour] += 1

        detail = act.detail or {}

        if act.feature in ("chat", "voice") and act.action == "query":
            query_text = detail.get("query") or detail.get("user_text") or ""
            if query_text:
                bucket["recent_queries"].append(
                    {"query": query_text, "topic": act.topic, "date": _serialize_dt(act.created_at)}
                )
                all_queries.append(query_text)
                if act.topic:
                    topic_questions[act.topic].append(query_text)

        if act.feature == "study_plan":
            if act.action == "mark_session":
                status = detail.get("status")
                if status == "completed":
                    bucket["study_plan_completed"] += 1
                elif status == "missed":
                    bucket["study_plan_missed"] += 1
            elif act.action == "generate":
                bucket["study_plans_generated"] += 1
                for t in detail.get("topics", []):
                    if isinstance(t, str):
                        bucket["study_subjects"].add(t)
                for e in detail.get("exams", []):
                    if isinstance(e, str):
                        bucket["exams"].append(e)

        if act.feature == "translation":
            bucket["translations"] += 1
            lang = detail.get("user_lang") or detail.get("target_lang")
            if lang:
                bucket["languages_used"].add(lang)

        if act.feature == "documents" and act.action == "upload":
            bucket["doc_uploads"] += 1

    # ── Build student cards ──
    student_cards = []
    for sid, data in per_student.items():
        s = student_map.get(sid)
        if not s:
            continue
        total_plan = data["study_plan_completed"] + data["study_plan_missed"]
        adherence = (
            round(data["study_plan_completed"] / total_plan * 100)
            if total_plan > 0
            else None
        )
        top_topics = data["topics"].most_common(5)

        # Engagement score (0-100)
        days_active_count = len(data["days_active"])
        features_diversity = len(data["features"])
        recency_score = 0
        if data["last_activity"]:
            days_since = (now - data["last_activity"]).days
            recency_score = max(0, 100 - (days_since * 10))

        engagement = min(100, round(
            (min(data["total_interactions"], 50) / 50 * 30) +
            (min(days_active_count, days) / max(days, 1) * 30) +
            (min(features_diversity, 5) / 5 * 20) +
            (recency_score / 100 * 20)
        ))

        # Risk level
        days_since_last = (now - data["last_activity"]).days if data["last_activity"] else days
        if days_since_last > 14 or (data["total_interactions"] < 3 and days_active_count <= 1):
            risk_level = "high"
        elif days_since_last > 7 or engagement < 30:
            risk_level = "medium"
        else:
            risk_level = "low"

        student_cards.append({
            "id": sid,
            "name": s.full_name,
            "username": s.username,
            "email": s.email,
            "total_interactions": data["total_interactions"],
            "features_used": dict(data["features"]),
            "top_topics": [{"topic": t, "count": c} for t, c in top_topics],
            "recent_queries": data["recent_queries"][:10],
            "study_plan_adherence": adherence,
            "study_plan_completed": data["study_plan_completed"],
            "study_plan_missed": data["study_plan_missed"],
            "study_plans_generated": data["study_plans_generated"],
            "languages_used": list(data["languages_used"]),
            "days_active": days_active_count,
            "doc_uploads": data["doc_uploads"],
            "translations": data["translations"],
            "engagement_score": engagement,
            "risk_level": risk_level,
            "study_subjects": list(data["study_subjects"]),
            "exams": list(dict.fromkeys(data["exams"]))[:5],
            "last_active": _relative_time(data["last_activity"]) if data["last_activity"] else "Never",
            "last_active_date": _serialize_dt(data["last_activity"]),
        })

    student_cards.sort(key=lambda c: c["total_interactions"], reverse=True)

    # ── Difficulty insights ──
    difficulty_insights = []
    for topic, queries in topic_questions.items():
        if len(queries) >= 2:
            students_asking = set()
            for act in activities:
                if act.topic == topic and act.feature in ("chat", "voice"):
                    students_asking.add(act.user_id)
            difficulty_insights.append({
                "topic": topic,
                "question_count": len(queries),
                "student_count": len(students_asking),
                "sample_questions": queries[:5],
            })
    difficulty_insights.sort(key=lambda x: x["question_count"], reverse=True)

    # ── Daily activity trend (last N days, backfilled) ──
    daily_trend = []
    for d in range(min(30, days), 0, -1):
        day_dt = now - timedelta(days=d - 1)
        day_key = day_dt.strftime("%Y-%m-%d")
        daily_trend.append({"date": day_key, "count": global_daily.get(day_key, 0)})

    # ── Weekly trend ──
    weekly_counts: Counter = Counter()
    for act in activities:
        if act.user_id in student_map:
            week_key = act.created_at.strftime("%Y-W%W")
            weekly_counts[week_key] += 1

    weekly_trend = []
    for w in range(min(12, max(len(weekly_counts), 4)), 0, -1):
        week_dt = now - timedelta(weeks=w - 1)
        week_key = week_dt.strftime("%Y-W%W")
        week_label = f"Week {week_dt.strftime('%W')}"
        weekly_trend.append({
            "week": week_key,
            "label": week_label,
            "count": weekly_counts.get(week_key, 0),
        })

    # ── Hour-of-day distribution ──
    peak_hours = []
    for h in range(24):
        peak_hours.append({"hour": h, "count": global_hourly.get(h, 0)})

    # ── Engagement overview ──
    total_active = len(per_student)
    total_students_count = len(students)
    inactive_students = []
    for s in students:
        if s.id not in per_student:
            inactive_students.append({
                "id": s.id,
                "name": s.full_name,
                "email": s.email,
                "joined": _serialize_dt(s.created_at),
            })

    high_risk = [c for c in student_cards if c["risk_level"] == "high"]
    medium_risk = [c for c in student_cards if c["risk_level"] == "medium"]
    low_risk = [c for c in student_cards if c["risk_level"] == "low"]

    # ── Class-wide averages ──
    avg_interactions = (
        round(sum(c["total_interactions"] for c in student_cards) / total_active, 1)
        if total_active > 0 else 0
    )
    avg_engagement = (
        round(sum(c["engagement_score"] for c in student_cards) / total_active, 1)
        if total_active > 0 else 0
    )
    avg_days_active = (
        round(sum(c["days_active"] for c in student_cards) / total_active, 1)
        if total_active > 0 else 0
    )

    # ── Study plan class stats ──
    total_plans_generated = sum(c["study_plans_generated"] for c in student_cards)
    students_with_plans = sum(1 for c in student_cards if c["study_plans_generated"] > 0)
    adherence_values = [c["study_plan_adherence"] for c in student_cards if c["study_plan_adherence"] is not None]
    avg_adherence = round(sum(adherence_values) / len(adherence_values)) if adherence_values else None

    class_subjects: Counter = Counter()
    class_exams: list = []
    for c in student_cards:
        for subj in c["study_subjects"]:
            class_subjects[subj] += 1
        for ex in c["exams"]:
            class_exams.append(ex)
    unique_exams = list(dict.fromkeys(class_exams))

    # ── Recent class activity feed (last 30) ──
    recent_activity = []
    for act in activities[:30]:
        if act.user_id not in student_map:
            continue
        s = student_map[act.user_id]
        detail = act.detail or {}
        desc = _build_activity_desc(act.feature, act.action, detail)
        recent_activity.append({
            "student_name": s.full_name,
            "feature": act.feature,
            "action": act.action,
            "description": desc,
            "topic": act.topic,
            "time_ago": _relative_time(act.created_at),
            "created_at": _serialize_dt(act.created_at),
        })

    # ── Languages used across class ──
    class_languages: Counter = Counter()
    for c in student_cards:
        for lang in c["languages_used"]:
            class_languages[lang] += 1

    total_interactions = sum(c["total_interactions"] for c in student_cards)

    return {
        "period_days": days,
        "generated_at": _serialize_dt(now),

        # Core KPIs
        "total_students": total_students_count,
        "active_students": total_active,
        "inactive_students_count": len(inactive_students),
        "total_interactions": total_interactions,

        # Engagement metrics
        "engagement": {
            "avg_interactions_per_student": avg_interactions,
            "avg_engagement_score": avg_engagement,
            "avg_days_active": avg_days_active,
            "engagement_rate": round(total_active / total_students_count * 100) if total_students_count > 0 else 0,
            "risk_breakdown": {
                "high": len(high_risk),
                "medium": len(medium_risk),
                "low": len(low_risk),
            },
        },

        # Feature usage
        "feature_breakdown": dict(global_features),

        # Topics & difficulty
        "top_topics": [{"topic": t, "count": c} for t, c in global_topics.most_common(10)],
        "difficulty_insights": difficulty_insights[:10],

        # Study plans
        "study_plan_stats": {
            "total_plans_generated": total_plans_generated,
            "students_with_plans": students_with_plans,
            "avg_adherence": avg_adherence,
            "class_subjects": [{"subject": s, "student_count": c} for s, c in class_subjects.most_common(10)],
            "upcoming_exams": unique_exams[:10],
        },

        # Activity trends
        "daily_trend": daily_trend,
        "weekly_trend": weekly_trend,
        "peak_hours": peak_hours,

        # Class-level
        "class_languages": [{"language": l, "count": c} for l, c in class_languages.most_common(10)],
        "recent_activity": recent_activity,
        "inactive_students": inactive_students,

        # Per-student breakdown
        "students": student_cards,
    }


# ────────────────────────────────────────────────────────────────────
# LLM-powered Teaching Recommendations
# ────────────────────────────────────────────────────────────────────

_TEACHER_SYSTEM_PROMPT = """\
You are an expert educational consultant AI helping a teacher improve their class outcomes.
Based on the class-wide analytics below, generate specific, actionable teaching recommendations.
You must output ONLY valid JSON — no markdown, no explanation.

Output format (strict JSON):
{
  "insights": [
    {
      "title": "Short insight title",
      "description": "2-3 sentences explaining the insight and what action to take",
      "category": "engagement|content|struggling|planning|methodology",
      "priority": "high|medium|low",
      "emoji": "relevant emoji"
    }
  ]
}

Rules:
1. Generate 4-6 actionable insights.
2. Base insights on REAL data — reference specific topics, numbers, and student patterns.
3. If students struggle with specific topics, suggest teaching strategies for those topics.
4. If engagement is low, suggest specific interventions.
5. If there are upcoming exams, suggest prep strategies.
6. Be specific and data-driven — avoid generic advice.
7. Prioritise the most impactful recommendations.
8. Output ONLY the JSON object. No markdown fences, no commentary.
"""


@router.get("/recommendations")
async def teacher_recommendations(
    days: int = 30,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    """
    Generate AI-powered teaching recommendations based on class-wide analytics.
    """
    from langchain_core.messages import SystemMessage, HumanMessage

    since = datetime.utcnow() - timedelta(days=days)

    activities = (
        db.query(StudentActivity)
        .filter(StudentActivity.created_at >= since)
        .order_by(StudentActivity.created_at.desc())
        .all()
    )

    students = db.query(User).filter(User.role == "student").all()
    student_map = {s.id: s for s in students}
    total_students = len(students)
    active_ids = set()

    topics: Counter = Counter()
    features: Counter = Counter()
    queries: list = []
    exams: list = []
    study_subjects: set = set()
    per_student_counts: dict = defaultdict(int)

    for act in activities:
        if act.user_id not in student_map:
            continue
        active_ids.add(act.user_id)
        per_student_counts[act.user_id] += 1
        features[act.feature] += 1
        if act.topic:
            topics[act.topic] += 1

        detail = act.detail or {}
        if act.feature in ("chat", "voice"):
            q = detail.get("query") or detail.get("user_text") or ""
            if q:
                queries.append(q)
        if act.feature == "study_plan" and act.action == "generate":
            for t in detail.get("topics", []):
                if isinstance(t, str):
                    study_subjects.add(t)
            for e in detail.get("exams", []):
                if isinstance(e, str):
                    exams.append(e)

    unique_exams = list(dict.fromkeys(exams))
    active_count = len(active_ids)
    inactive_count = total_students - active_count
    engagement_rate = round(active_count / total_students * 100) if total_students > 0 else 0

    parts = ["## Class Analytics Summary\n"]
    parts.append(f"**Period:** last {days} days")
    parts.append(f"**Total students:** {total_students}")
    parts.append(f"**Active students:** {active_count} ({engagement_rate}% engagement rate)")
    parts.append(f"**Inactive students:** {inactive_count}")
    parts.append(f"**Total interactions:** {sum(per_student_counts.values())}")

    if per_student_counts:
        counts = list(per_student_counts.values())
        avg = round(sum(counts) / len(counts), 1)
        parts.append(f"**Avg interactions per active student:** {avg}")
        parts.append(f"**Most active student:** {max(counts)} interactions")
        parts.append(f"**Least active student:** {min(counts)} interactions")

    if topics:
        top5 = topics.most_common(5)
        parts.append(f"\n**Most asked topics:** {', '.join(f'{t} ({c} questions)' for t, c in top5)}")

    difficulty = [(t, c) for t, c in topics.most_common(10) if c >= 2]
    if difficulty:
        parts.append(f"**Potential difficulty areas:** {', '.join(f'{t} ({c}x)' for t, c in difficulty)}")

    if features:
        parts.append(f"\n**Feature usage:** {', '.join(f'{f}: {c}' for f, c in features.most_common())}")

    if unique_exams:
        parts.append(f"\n**Upcoming student exams:** {', '.join(unique_exams[:10])}")

    if study_subjects:
        parts.append(f"**Study plan subjects:** {', '.join(study_subjects)}")

    if queries:
        parts.append(f"\n**Sample student questions (last 10):**")
        for i, q in enumerate(queries[:10], 1):
            parts.append(f"  {i}. {q}")

    user_msg = "\n".join(parts)
    user_msg += "\n\nGenerate actionable teaching recommendations based on this data."

    try:
        llm = get_llm(
            model=DEFAULT_MODEL,
            provider_type=DEFAULT_PROVIDER,
            api_key=get_groq_api_key(),
            temperature=0.7,
        )

        response = await llm.ainvoke([
            SystemMessage(content=_TEACHER_SYSTEM_PROMPT),
            HumanMessage(content=user_msg),
        ])

        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        data = json.loads(raw)
        insights = data.get("insights", [])

        valid_insights = []
        for ins in insights:
            if isinstance(ins, dict) and "title" in ins and "description" in ins:
                valid_insights.append({
                    "title": ins.get("title", ""),
                    "description": ins.get("description", ""),
                    "category": ins.get("category", "content"),
                    "priority": ins.get("priority", "medium"),
                    "emoji": ins.get("emoji", "💡"),
                })

        return {
            "insights": valid_insights,
            "generated_at": _serialize_dt(datetime.utcnow()),
            "based_on": {
                "period_days": days,
                "total_students": total_students,
                "active_students": active_count,
                "total_interactions": sum(per_student_counts.values()),
            },
        }

    except Exception as e:
        logger.error("Failed to generate teacher recommendations: %s", str(e))
        return {
            "insights": _fallback_insights(
                total_students, active_count, topics, difficulty, features, unique_exams
            ),
            "generated_at": _serialize_dt(datetime.utcnow()),
            "based_on": {
                "period_days": days,
                "total_students": total_students,
                "active_students": active_count,
                "total_interactions": sum(per_student_counts.values()),
            },
        }


def _fallback_insights(
    total_students: int,
    active_students: int,
    topics: Counter,
    difficulty: list,
    features: Counter,
    exams: list,
) -> list:
    """Rule-based fallback insights when LLM is unavailable."""
    insights = []

    engagement_rate = round(active_students / total_students * 100) if total_students > 0 else 0
    if engagement_rate < 50:
        insights.append({
            "title": f"Low Engagement Rate ({engagement_rate}%)",
            "description": f"Only {active_students} out of {total_students} students are actively using the platform. Consider sending reminders or introducing incentives to encourage participation.",
            "category": "engagement",
            "priority": "high",
            "emoji": "⚠️",
        })
    elif engagement_rate < 80:
        insights.append({
            "title": f"Moderate Engagement ({engagement_rate}%)",
            "description": f"{active_students} of {total_students} students are active. Reach out to inactive students individually to understand barriers to adoption.",
            "category": "engagement",
            "priority": "medium",
            "emoji": "📊",
        })
    else:
        insights.append({
            "title": f"Strong Engagement ({engagement_rate}%)",
            "description": f"Great news! {active_students} of {total_students} students are actively using the platform. Keep up the momentum.",
            "category": "engagement",
            "priority": "low",
            "emoji": "🎉",
        })

    if difficulty:
        top_diff = difficulty[0]
        insights.append({
            "title": f"Students Struggle with \"{top_diff[0]}\"",
            "description": f"This topic has been asked about {top_diff[1]} times. Consider providing additional materials, a review session, or practice exercises on this subject.",
            "category": "struggling",
            "priority": "high",
            "emoji": "🔴",
        })

    if exams:
        insights.append({
            "title": f"Upcoming Exams: {', '.join(exams[:3])}",
            "description": f"Students have {len(exams)} exam(s) on their study plans. Consider offering review sessions or practice tests in the lead-up period.",
            "category": "planning",
            "priority": "high",
            "emoji": "📝",
        })

    if len(features) <= 2:
        unused = {"chat", "voice", "translation", "study_plan", "documents"} - set(features.keys())
        if unused:
            insights.append({
                "title": "Low Feature Adoption",
                "description": f"Students are only using {len(features)} feature(s). Encourage them to try: {', '.join(unused)}. Each feature reinforces learning differently.",
                "category": "methodology",
                "priority": "medium",
                "emoji": "🔧",
            })

    if not insights:
        insights.append({
            "title": "Getting Started",
            "description": "Not enough data yet to generate insights. As students interact with the platform, actionable recommendations will appear here.",
            "category": "content",
            "priority": "low",
            "emoji": "🚀",
        })

    return insights


# ────────────────────────────────────────────────────────────────────
# Student list & individual activity
# ────────────────────────────────────────────────────────────────────

@router.get("/students")
async def list_students(
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    """Return all registered students (name, email, join date)."""
    students = db.query(User).filter(User.role == "student").all()
    return {
        "students": [
            {
                "id": s.id,
                "username": s.username,
                "full_name": s.full_name,
                "email": s.email,
                "created_at": _serialize_dt(s.created_at),
            }
            for s in students
        ]
    }


@router.get("/student/{student_id}/activity")
async def student_activity(
    student_id: str,
    days: int = 30,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    """Return detailed activity log for a single student."""
    since = datetime.utcnow() - timedelta(days=days)
    acts = (
        db.query(StudentActivity)
        .filter(StudentActivity.user_id == student_id, StudentActivity.created_at >= since)
        .order_by(StudentActivity.created_at.desc())
        .limit(200)
        .all()
    )
    return {
        "student_id": student_id,
        "activities": [
            {
                "id": a.id,
                "feature": a.feature,
                "action": a.action,
                "topic": a.topic,
                "detail": a.detail,
                "created_at": _serialize_dt(a.created_at),
            }
            for a in acts
        ],
    }
