"""
Student Dashboard API.

Provides personalised analytics for the logged-in student based on
their tracked activity.
"""

from collections import Counter, defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.models.database import get_db, User, StudentActivity
from backend.core.auth import get_current_user

router = APIRouter(prefix="/student", tags=["student"])


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


# Feature → human-readable labels & emoji
_FEATURE_META = {
    "chat": {"label": "Chat", "emoji": "💬", "verb": "asked a question"},
    "voice": {"label": "Voice", "emoji": "🎤", "verb": "had a voice session"},
    "translation": {"label": "Translation", "emoji": "🌐", "verb": "translated content"},
    "study_plan": {"label": "Study Plan", "emoji": "📅", "verb": "used study planner"},
    "documents": {"label": "Documents", "emoji": "📄", "verb": "uploaded a document"},
}

# Action → verb override
_ACTION_VERBS = {
    ("chat", "query"): "asked",
    ("voice", "query"): "asked via voice",
    ("voice", "converse"): "had a voice conversation",
    ("translation", "translate"): "translated content",
    ("study_plan", "generate"): "generated a study plan",
    ("study_plan", "mark_session"): "marked a study session",
    ("documents", "upload"): "uploaded a document",
}


def _activity_description(act: StudentActivity) -> str:
    """Build a short human-readable description for an activity event."""
    detail = act.detail or {}
    feature = act.feature
    action = act.action

    if feature == "chat" and action == "query":
        q = detail.get("query", "")
        return f"Asked: \"{q[:80]}{'…' if len(q) > 80 else ''}\"" if q else "Asked a question in chat"

    if feature == "voice" and action in ("query", "converse"):
        q = detail.get("user_text") or detail.get("query", "")
        return f"Voice: \"{q[:80]}{'…' if len(q) > 80 else ''}\"" if q else "Had a voice conversation"

    if feature == "translation" and action == "translate":
        langs = []
        for k in ("source_lang", "target_lang"):
            if detail.get(k):
                langs.append(detail[k])
        return f"Translated content ({' → '.join(langs)})" if langs else "Translated content"

    if feature == "study_plan" and action == "generate":
        topics = detail.get("topics", [])
        if topics:
            return f"Generated study plan for {', '.join(topics[:3])}"
        return "Generated a study plan"

    if feature == "study_plan" and action == "mark_session":
        status = detail.get("status", "completed")
        return f"Marked study session as {status}"

    if feature == "documents" and action == "upload":
        fname = detail.get("filename", "")
        return f"Uploaded \"{fname}\"" if fname else "Uploaded a document"

    verb = _ACTION_VERBS.get((feature, action), _FEATURE_META.get(feature, {}).get("verb", action))
    return str(verb).capitalize()


def _relative_time(dt: datetime) -> str:
    """Human-friendly relative time string."""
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


@router.get("/dashboard")
async def student_dashboard(
    days: int = 90,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Return comprehensive analytics for the logged-in student.
    """
    since = datetime.utcnow() - timedelta(days=days)

    activities = (
        db.query(StudentActivity)
        .filter(
            StudentActivity.user_id == user.id,
            StudentActivity.created_at >= since,
        )
        .order_by(StudentActivity.created_at.desc())
        .all()
    )

    # ── Aggregate counters ──
    feature_counts: Counter = Counter()
    action_counts: Counter = Counter()
    topic_counts: Counter = Counter()
    daily_counts: Counter = Counter()
    weekly_counts: Counter = Counter()
    days_active: set = set()

    # Feature-specific
    chat_queries: list = []
    voice_queries: list = []
    translations: int = 0
    study_plan_completed: int = 0
    study_plan_missed: int = 0
    study_plan_generated: int = 0
    doc_uploads: int = 0
    doc_topics: list = []
    exams: list = []
    study_subjects: set = set()
    languages_used: set = set()

    for act in activities:
        feature_counts[act.feature] += 1
        action_counts[f"{act.feature}:{act.action}"] += 1
        day_str = act.created_at.strftime("%Y-%m-%d")
        days_active.add(day_str)
        daily_counts[day_str] += 1

        # Week number (ISO)
        week_str = act.created_at.strftime("%Y-W%W")
        weekly_counts[week_str] += 1

        if act.topic:
            topic_counts[act.topic.lower().strip()] += 1

        detail = act.detail or {}

        if act.feature == "chat":
            q = detail.get("query", "")
            if q:
                chat_queries.append(q)

        if act.feature == "voice":
            q = detail.get("user_text") or detail.get("query", "")
            if q:
                voice_queries.append(q)

        if act.feature == "translation":
            translations += 1
            for k in ("source_lang", "target_lang", "user_lang"):
                if detail.get(k):
                    languages_used.add(detail[k])

        if act.feature == "study_plan":
            if act.action == "mark_session":
                status = detail.get("status", "")
                if status == "completed":
                    study_plan_completed += 1
                elif status == "missed":
                    study_plan_missed += 1
            elif act.action == "generate":
                study_plan_generated += 1
                for t in detail.get("topics", []):
                    if isinstance(t, str):
                        study_subjects.add(t)
                for e in detail.get("exams", []):
                    if isinstance(e, str):
                        exams.append(e)

        if act.feature == "documents":
            if act.action == "upload":
                doc_uploads += 1
                for t in detail.get("topics", []):
                    if isinstance(t, str):
                        doc_topics.append(t)

    # ── Metrics ──
    total_interactions = len(activities)
    total_chat = feature_counts.get("chat", 0)
    total_voice = feature_counts.get("voice", 0)
    total_questions = total_chat + total_voice

    # ── Weekly activity trend (for the chart) ──
    # Build last N weeks
    now = datetime.utcnow()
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

    # ── Daily activity trend (last 30 days) ──
    daily_trend = []
    for d in range(min(30, days), 0, -1):
        day_dt = now - timedelta(days=d - 1)
        day_key = day_dt.strftime("%Y-%m-%d")
        daily_trend.append({
            "date": day_key,
            "count": daily_counts.get(day_key, 0),
        })

    # ── Top topics ──
    top_topics = [
        {"topic": t, "count": c}
        for t, c in topic_counts.most_common(10)
    ]

    # ── Weak areas (asked ≥ 3 times) ──
    weak_areas = [t for t, c in topic_counts.most_common(5) if c >= 3]

    # ── Feature breakdown ──
    feature_breakdown = {
        k: {
            "count": v,
            "label": _FEATURE_META.get(k, {}).get("label", k),
            "emoji": _FEATURE_META.get(k, {}).get("emoji", "📌"),
        }
        for k, v in feature_counts.items()
    }

    # ── Recent activity feed (last 20) ──
    recent_activity = []
    for act in activities[:20]:
        meta = _FEATURE_META.get(act.feature, {})
        recent_activity.append({
            "id": act.id,
            "feature": act.feature,
            "action": act.action,
            "emoji": meta.get("emoji", "📌"),
            "description": _activity_description(act),
            "topic": act.topic,
            "time_ago": _relative_time(act.created_at),
            "created_at": _iso(act.created_at),
        })

    # ── Study plan adherence ──
    total_plan_sessions = study_plan_completed + study_plan_missed
    plan_adherence = (
        round(study_plan_completed / total_plan_sessions * 100)
        if total_plan_sessions > 0
        else None
    )

    # ── Streak ──
    streak = 0
    check_date = now.date()
    while True:
        if check_date.strftime("%Y-%m-%d") in days_active:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break

    # ── Response ──
    return {
        "period_days": days,
        "total_interactions": total_interactions,
        "metrics": {
            "documents_indexed": doc_uploads,
            "chat_sessions": total_chat,
            "voice_sessions": total_voice,
            "total_questions": total_questions,
            "translations": translations,
            "study_plans_generated": study_plan_generated,
            "study_sessions_completed": study_plan_completed,
            "study_sessions_missed": study_plan_missed,
            "plan_adherence": plan_adherence,
            "days_active": len(days_active),
            "streak": streak,
        },
        "feature_breakdown": feature_breakdown,
        "top_topics": top_topics,
        "weak_areas": weak_areas,
        "study_subjects": list(study_subjects),
        "upcoming_exams": list(dict.fromkeys(exams))[:10],
        "document_topics": list(dict.fromkeys(doc_topics))[:20],
        "languages_used": list(languages_used),
        "weekly_trend": weekly_trend,
        "daily_trend": daily_trend,
        "recent_activity": recent_activity,
    }
