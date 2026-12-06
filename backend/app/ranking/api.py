"""Ranking endpoints: tier detail and history (FR-6.4, FR-6.5)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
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


@router.get("/businesses/{business_id}/tier", summary="Current tier with reasons and history")
def tier(business_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = _visible_business(db, business_id, user)
    hist = service.history(db, b.id)
    return {"business_id": b.id, "tier": b.tier, "badge": b.badge, "current": hist[0] if hist else None, "history": hist}


@router.post("/businesses/{business_id}/tier/recompute", summary="Recompute tier (admin)")
def recompute(business_id: int, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if db.get(BusinessProfile, business_id) is None:
        raise AppError(404, "not_found", "Business not found")
    res = service.recompute_tier(db, business_id)
    from app.core.audit import audit
    audit(db, user.id, "tier.recomputed", "business", business_id, {"tier": res["tier"]})
    db.commit()
    return res
