"""
Database Models & Engine.

SQLite-backed models for user management and activity tracking.
"""

import os
import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    JSON,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

# ---------------------------------------------------------------------------
# Engine & session
# ---------------------------------------------------------------------------

_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "eduquill.db")
_DB_URL = f"sqlite:///{os.path.abspath(_DB_PATH)}"

engine = create_engine(_DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency – yields a DB session then closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _gen_id() -> str:
    return uuid.uuid4().hex


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class User(Base):
    """Platform user – student or teacher."""

    __tablename__ = "users"

    id = Column(String, primary_key=True, default=_gen_id)
    email = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, default="student")  # "student" | "teacher"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relationships
    activities = relationship(
        "StudentActivity", back_populates="user", cascade="all, delete-orphan"
    )


class StudentActivity(Base):
    """
    Tracks every meaningful student interaction so that teachers can
    derive insights.  Each row is one *event*.

    feature: chat | voice | translation | study_plan | documents
    action:  query | upload | generate_plan | mark_session | converse | translate
    topic:   free-text extracted from the query / context (nullable)
    detail:  JSON blob with extra info (e.g. missed sessions, languages used)
    """

    __tablename__ = "student_activities"

    id = Column(String, primary_key=True, default=_gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    feature = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False)
    topic = Column(String, nullable=True)
    detail = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="activities")


# ---------------------------------------------------------------------------
# Create tables
# ---------------------------------------------------------------------------


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)
