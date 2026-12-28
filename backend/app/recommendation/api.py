"""API-14 GET /api/recommendations (FR-5.1 to FR-5.4)."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.database.models import InvestorProfile, User
from app.database.session import get_db
from app.recommendation.service import compute_recommendations
from app.security.deps import require_role

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.get("/recommendations", summary="Ranked recommendations for the current investor")
def recommendations(page: int = Query(1, ge=1, le=1_000_000), size: int = Query(20, ge=1, le=100),
                    limit: int | None = Query(None, ge=1, le=100), offset: int | None = Query(None, ge=0, le=100_000_000),
                    include_dismissed: bool = Query(False),
                    q: str | None = Query(None, max_length=100),
                    sort: Literal["match", "trust_score", "revenue", "newest", "name"] = "match",
                    order: Literal["asc", "desc"] = "desc",
                    user: User = Depends(require_role("investor")), db: Session = Depends(get_db)):
    inv = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    if inv is None:
        raise AppError(409, "profile_required", "Complete your investor profile to receive recommendations")
    if limit is not None:  # SRS API-14 limit/offset form
        size = limit
        page = (offset or 0) // limit + 1
    return compute_recommendations(db, inv.id, page, size, include_dismissed, q, sort, order)
