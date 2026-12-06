"""M-11 Ratings and reviews (FR-11.1 to FR-11.4, BR-9, BR-10)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import intelligence
from app.core.audit import audit
from app.core.errors import AppError, forbidden, not_found
from app.core.pagination import PageParams, paginate
from app.database.models import BusinessProfile, InvestorProfile, Rating, Review, User
from app.database.session import get_db
from app.notifications.service import notify
from app.reviews.service import refresh_rating_aggregate, review_out
from app.security.deps import get_current_user, require_role

router = APIRouter(prefix="/api/businesses", tags=["reviews"])


class ReviewIn(BaseModel):
    stars: int = Field(ge=1, le=5)
    text: str | None = Field(default=None, max_length=2000)


@router.post("/{business_id}/reviews", status_code=201)
def rate_business(business_id: int, body: ReviewIn, user: User = Depends(require_role("investor")), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    if not ip:
        raise AppError(409, "profile_missing", "Create your investor profile first")
    rating = db.scalar(select(Rating).where(Rating.business_id == bp.id, Rating.investor_id == ip.id))
    replaced = rating is not None
    if rating:
        rating.stars = body.stars  # FR-11.1: second rating replaces the first
    else:
        rating = Rating(business_id=bp.id, investor_id=ip.id, stars=body.stars)
        db.add(rating)
    db.flush()
    review = None
    text = (body.text or "").strip()
    if text:
        review = Review(business_id=bp.id, investor_id=ip.id, rating_id=rating.id, stars=body.stars, text=text, status="pending")
        db.add(review)
        db.flush()
    refresh_rating_aggregate(db, bp)
    audit(db, user.id, "review.rating_replaced" if replaced else "review.rated", "business_profile", bp.id,
          {"stars": body.stars, "review_id": review.id if review else None})
    db.commit()
    intelligence.recompute_tier(db, bp.id)  # BR-10
    return {"rating_id": rating.id, "stars": rating.stars, "replaced": replaced, "review_id": review.id if review else None,
            "status": "pending" if review else None, "average_rating": bp.average_rating, "rating_count": bp.rating_count}


@router.get("/{business_id}/reviews")
def list_reviews(business_id: int, params: PageParams = Depends(), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    if user.role == "business" and bp.user_id != user.id:
        raise forbidden()
    stmt = select(Review).where(Review.business_id == bp.id, Review.status == "approved").order_by(Review.created_at.desc())
    out = paginate(db, stmt, params, lambda r: review_out(db, r))
    out.update({"average": bp.average_rating, "rating_count": bp.rating_count})
    if user.role == "investor":
        ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
        mine = db.scalar(select(Rating).where(Rating.business_id == bp.id, Rating.investor_id == ip.id)) if ip else None
        out["my_rating"] = mine.stars if mine else None
    return out
