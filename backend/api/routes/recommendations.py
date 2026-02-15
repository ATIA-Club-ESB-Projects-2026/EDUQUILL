"""
Recommendations API endpoints.

GET /recommendations/ — personalised recommendations for the logged-in student.
Works for unauthenticated users too (returns generic starter recs).
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.core.auth import get_optional_user
from backend.models.database import User
from backend.schemas.recommendations import RecommendationResponse
from backend.agents.recommendation_agent import generate_recommendations

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("/", response_model=RecommendationResponse)
async def get_recommendations(
    days: int = Query(90, ge=7, le=365, description="Look-back window in days"),
    model: Optional[str] = Query(None, description="LLM model override"),
    provider_type: Optional[str] = Query(None, description="LLM provider override"),
    api_key: Optional[str] = Query(None, description="LLM API key override"),
    user: Optional[User] = Depends(get_optional_user),
):
    """
    Return AI-generated resource recommendations.

    For authenticated students the recommendations are personalised based
    on their chat topics, voice queries, study plan, translations, and
    uploaded documents.

    For unauthenticated visitors a sensible set of starter resources is
    returned.
    """
    user_id = user.id if user else None

    if not user_id:
        # Return generic starter set (no activity to analyse)
        from backend.agents.recommendation_agent import _generic_recommendations
        from backend.schemas.recommendations import LearningProfile
        return _generic_recommendations(LearningProfile())

    try:
        result = await generate_recommendations(
            user_id=user_id,
            days=days,
            model=model,
            provider_type=provider_type,
            api_key=api_key,
        )
        return result
    except Exception:
        logger.exception("Failed to generate recommendations for user %s", user_id)
        raise HTTPException(status_code=500, detail="Failed to generate recommendations")
