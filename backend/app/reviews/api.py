"""M-11 Ratings and reviews (FR-11.1 to FR-11.4, BR-9, BR-10)."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import ConfigDict, BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.trust import service as trust
from app.core import intelligence
from app.core.audit import audit
from app.core.errors import AppError, forbidden, not_found
from app.core.pagination import PageParams, paginate
from app.database.models import BusinessProfile, InvestorProfile, Rating, Review, User
from app.database.session import get_db
from app.notifications.service import notify
from app.admin.schemas import ProfileReportOut, errors
from app.reviews.models import ProfileReport
from app.reviews.service import refresh_rating_aggregate, review_out
from app.security.deps import get_current_user, require_role

router = APIRouter(tags=["reviews"])


class ReviewIn(BaseModel):
    stars: int = Field(ge=1, le=5, strict=True)  # true must not count as 1 star
    text: str | None = Field(default=None, max_length=2000)


@router.post("/api/businesses/{business_id}/reviews", status_code=201, responses=errors(403, 404, 409, 422))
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
    trust.schedule(db, bp.id)
    return {"rating_id": rating.id, "stars": rating.stars, "replaced": replaced, "review_id": review.id if review else None,
            "status": "pending" if review else None, "average_rating": bp.average_rating, "rating_count": bp.rating_count}


@router.get("/api/businesses/{business_id}/reviews", responses=errors(403, 404))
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


@router.get("/api/investors/me/reviews", responses=errors(401, 403))
def my_reviews(params: PageParams = Depends(), user: User = Depends(require_role("investor")), db: Session = Depends(get_db)):
    """Investor's own ratings with the moderation status of any written review (FR-11.1, FR-11.2, BR-9)."""
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    if not ip:
        return {"items": [], "total": 0, "page": params.page, "size": params.size}

    def out(r: Rating) -> dict:
        bp = db.get(BusinessProfile, r.business_id)
        rev = db.scalar(select(Review).where(Review.rating_id == r.id).order_by(Review.id.desc()).limit(1))
        return {"rating_id": r.id, "business_id": r.business_id, "business_name": bp.name if bp else None, "stars": r.stars,
                "review": ({"id": rev.id, "text": rev.text, "status": rev.status, "created_at": rev.created_at.isoformat(),
                            "moderated_at": rev.moderated_at.isoformat() if rev.moderated_at else None} if rev else None)}

    return paginate(db, select(Rating).where(Rating.investor_id == ip.id).order_by(Rating.id.desc()), params, out)


class ReportIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    target_type: Literal["business", "investor"]
    target_id: int = Field(ge=1)
    reason: str = Field(min_length=10, max_length=2000)


def report_out(r: ProfileReport) -> dict:
    iso = lambda d: d.isoformat() if d else None  # noqa: E731
    return {"id": r.id, "reporter_id": r.reporter_id, "target_type": r.target_type, "target_id": r.target_id, "reason": r.reason,
            "status": r.status, "created_at": iso(r.created_at), "resolved_by": r.resolved_by,
            "resolution_reason": r.resolution_reason, "resolved_at": iso(r.resolved_at)}


@router.post("/api/reports", status_code=201, response_model=ProfileReportOut, responses=errors(400, 401, 404, 409, 422))
def report_profile(body: ReportIn, user: User = Depends(require_role("business", "investor")), db: Session = Depends(get_db)):
    """Report a business or investor profile for administrator moderation (FR-12.4)."""
    model = BusinessProfile if body.target_type == "business" else InvestorProfile
    target = db.get(model, body.target_id)
    if not target:
        raise not_found("Profile")
    if target.user_id == user.id:
        raise AppError(400, "self_report", "You cannot report your own profile")
    dup = db.scalar(select(ProfileReport).where(ProfileReport.reporter_id == user.id, ProfileReport.target_type == body.target_type,
                                               ProfileReport.target_id == body.target_id, ProfileReport.status == "open"))
    if dup:
        raise AppError(409, "duplicate_report", "You already have an open report for this profile")
    r = ProfileReport(reporter_id=user.id, target_type=body.target_type, target_id=body.target_id, reason=body.reason.strip(), status="open")
    db.add(r)
    db.flush()
    audit(db, user.id, "report.created", "profile_report", r.id, {"target_type": r.target_type, "target_id": r.target_id})
    db.commit()
    return report_out(r)
