"""Ranking endpoints: tier detail, leaderboard and recalculation (FR-6.x)."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.pagination import PageParams
from app.database.models import BusinessProfile, User
from app.database.session import get_db
from app.ranking import service
from app.security.deps import get_current_user, require_role

router = APIRouter(prefix="/api", tags=["ranking"])


def _visible_business(db: Session, business_id: int, user: User) -> BusinessProfile:
    b = db.get(BusinessProfile, business_id)
    if b is None:
        raise AppError(404, "not_found", "Business not found")
    if user.role == "business" and b.user_id != user.id:
        raise AppError(403, "forbidden", "You can only view your own business")
    return b


@router.get("/businesses/{business_id}/tier", summary="Tier, position, factor breakdown and history")
def tier(business_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = _visible_business(db, business_id, user)
    return service.detail(db, b, include_advice=user.role in ("business", "admin"))


@router.get("/rankings", summary="Ranked Verified businesses (investor, admin)")
def rankings(sector: str | None = Query(None, max_length=100), tier: Literal["tier_1", "tier_2", "tier_3"] | None = None,
             params: PageParams = Depends(), user: User = Depends(require_role("investor", "admin")),
             db: Session = Depends(get_db)):
    res = service.leaderboard(db, sector=sector, tier=tier, offset=params.offset, limit=params.size)
    return {**res, "page": params.page, "size": params.size}


@router.post("/businesses/{business_id}/tier/recompute", summary="Recompute tier (admin)")
def recompute(business_id: int, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if db.get(BusinessProfile, business_id) is None:
        raise AppError(404, "not_found", "Business not found")
    res = service.recompute_tier(db, business_id)
    from app.core.audit import audit
    audit(db, user.id, "tier.recomputed", "business", business_id, {"tier": res["tier"]})
    db.commit()
    return res
