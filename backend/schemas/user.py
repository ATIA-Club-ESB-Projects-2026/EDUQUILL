"""
User Schemas – Pydantic models for auth and user data.
"""

from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    """Payload for POST /auth/register."""

    email: str = Field(..., min_length=3)
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=1)
    role: Literal["student", "teacher"] = "student"


class UserLogin(BaseModel):
    """Payload for POST /auth/login."""

    email: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"


class TokenData(BaseModel):
    user_id: Optional[str] = None
    email: Optional[str] = None


# ---------------------------------------------------------------------------
# User responses
# ---------------------------------------------------------------------------


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool = True
    created_at: datetime

    class Config:
        from_attributes = True


# Allow forward-ref resolution for Token.user
Token.model_rebuild()
