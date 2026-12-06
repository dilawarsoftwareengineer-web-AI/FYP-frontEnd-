from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import BusinessProfile, InvestorProfile, Rating, Review


def refresh_rating_aggregate(db: Session, bp: BusinessProfile) -> None:
    """FR-11.3: displayed average equals the mean of all stored ratings."""
    avg, cnt = db.execute(select(func.avg(Rating.stars), func.count(Rating.id)).where(Rating.business_id == bp.id)).one()
    bp.average_rating = round(float(avg), 2) if avg is not None else None
    bp.rating_count = int(cnt or 0)


def review_out(db: Session, r: Review, include_status: bool = False) -> dict:
    ip = db.get(InvestorProfile, r.investor_id)
    out = {"id": r.id, "business_id": r.business_id, "investor_id": r.investor_id, "investor_name": ip.display_name if ip else None,
           "stars": r.stars, "text": r.text, "created_at": r.created_at.isoformat()}
    if include_status:
        out.update({"status": r.status, "moderated_at": r.moderated_at.isoformat() if r.moderated_at else None})
    return out
