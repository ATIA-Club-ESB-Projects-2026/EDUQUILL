"""
Activity Tracker Service.

Logs student interactions so the teacher dashboard can derive insights.
Call `track(...)` from any route that should be recorded.
"""

import logging
from typing import Optional

from sqlalchemy.orm import Session

from backend.models.database import StudentActivity, SessionLocal

logger = logging.getLogger(__name__)


def track(
    user_id: str,
    feature: str,
    action: str,
    topic: Optional[str] = None,
    detail: Optional[dict] = None,
    db: Optional[Session] = None,
):
    """
    Record a student activity event.

    Parameters
    ----------
    user_id : str   – the student's user id
    feature : str   – chat | voice | translation | study_plan | documents
    action  : str   – query | upload | generate_plan | mark_session | converse | translate
    topic   : str   – free-text subject / topic extracted from context (optional)
    detail  : dict  – arbitrary JSON payload (optional)
    db      : Session – if provided, reuse the caller's session; otherwise open a new one
    """
    own_session = db is None
    if own_session:
        db = SessionLocal()
    try:
        activity = StudentActivity(
            user_id=user_id,
            feature=feature,
            action=action,
            topic=topic,
            detail=detail,
        )
        db.add(activity)
        db.commit()
    except Exception:
        logger.exception("Failed to track activity")
        db.rollback()
    finally:
        if own_session:
            db.close()
