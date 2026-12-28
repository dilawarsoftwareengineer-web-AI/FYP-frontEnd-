"""Investor engagement features:

* interested investors for a business (FR-8 / BR-7 visibility rules),
* saved businesses and saved / dismissed recommendations (FR-5),
* notification preferences (FR-8.5),
* review reporting and its admin resolution (FR-12.4, BR-12),
* server-generated comparison PDF (FR-10 compare: revenue, tier, Trust Score, match score).
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from pydantic import ConfigDict, BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.admin.schemas import errors
from app.analytics.api import visible_business
from app.core.audit import audit
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams, paginate
from app.database.models import (BusinessProfile, Conversation, FinancialRecord, Introduction, InvestorProfile, ModerationRecord,
                                 Rating, Recommendation, Review, User, utcnow)
from app.database.session import get_db
from app.engagement import report
from app.engagement.models import NotificationPreference, RecommendationFeedback, ReviewReport, SavedBusiness
from app.notifications.service import CONFIGURABLE_TYPES, MANDATORY_TYPES, notify
from app.security.deps import get_current_user, require_role

router = APIRouter(prefix="/api", tags=["engagement"])
investor_only = require_role("investor")
business_only = require_role("business")
admin_only = require_role("admin")

DEFAULT_INTEREST_THRESHOLD = 0.6  # recommendation score (0..1) at or above which a recommended investor counts as interested


def _iso(d: datetime | None) -> str | None:
    return d.isoformat() if d else None


def _own_investor(db: Session, user: User) -> InvestorProfile:
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    if not ip:
        raise AppError(409, "profile_missing", "Create your investor profile first")
    return ip


def _business(db: Session, business_id: int) -> BusinessProfile:
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    return bp


# ---------------------------------------------------------------- interested investors

@router.get("/businesses/me/interested-investors", responses=errors(401, 403, 404, 422))
def interested_investors(min_score: float = Query(DEFAULT_INTEREST_THRESHOLD, ge=0, le=1), user: User = Depends(business_only),
                         db: Session = Depends(get_db)):
    """Investors who requested an introduction, started a conversation, rated or saved this business, or whose stored
    recommendation score for it is at least `min_score`.

    Direct contacts (introductions, conversations) are always listed because the business already sees them in its inbox.
    Passive signals (rating, saved, recommendation) are listed only when BR-7 allows the business to see the investor:
    the business is Verified and the investor's visibility is not "hidden".
    """
    bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if not bp:
        raise AppError(404, "profile_missing", "Create your business profile first")
    signals: dict[int, dict] = {}

    def sig(inv_id: int) -> dict:
        return signals.setdefault(inv_id, {"direct": False, "last": None, "signals": {}})

    def touch(s: dict, when: datetime | None) -> None:
        if when and (s["last"] is None or when > s["last"]):
            s["last"] = when

    for i in db.scalars(select(Introduction).where(Introduction.business_id == bp.id)):
        s = sig(i.investor_id)
        s["direct"] = True
        s["signals"]["introduction"] = i.status
        touch(s, i.responded_at or i.created_at)
    for c in db.scalars(select(Conversation).where(Conversation.business_id == bp.id)):
        s = sig(c.investor_id)
        s["direct"] = True
        s["signals"]["conversation_id"] = c.id
        touch(s, c.last_message_at or c.created_at)
    for r in db.scalars(select(Rating).where(Rating.business_id == bp.id)):
        s = sig(r.investor_id)
        s["signals"]["rating"] = r.stars
        touch(s, r.updated_at)
    for sv in db.scalars(select(SavedBusiness).where(SavedBusiness.business_id == bp.id)):
        s = sig(sv.investor_id)
        s["signals"]["saved"] = True
        touch(s, sv.created_at)
    for rec in db.scalars(select(Recommendation).where(Recommendation.business_id == bp.id, Recommendation.score >= min_score)):
        s = sig(rec.investor_id)
        s["signals"]["recommendation_score"] = round(rec.score, 4)
        touch(s, rec.computed_at)

    items = []
    for inv_id, s in signals.items():
        ip = db.get(InvestorProfile, inv_id)
        if not ip:
            continue
        if not s["direct"] and (bp.badge != "verified" or ip.visibility == "hidden"):
            continue
        items.append({"investor_id": ip.id, "display_name": ip.display_name, "organization": ip.organization,
                      "sectors": ip.sector_list, "stages": ip.stages, "signals": s["signals"], "last_activity_at": _iso(s["last"])})
    items.sort(key=lambda x: x["last_activity_at"] or "", reverse=True)
    return {"items": items, "total": len(items), "min_score": min_score,
            "criteria": ["introduction", "conversation", "rating", "saved", "recommendation_score>=min_score"]}


# ---------------------------------------------------------------- saved businesses / recommendation feedback

def _saved_out(db: Session, sv: SavedBusiness) -> dict:
    bp = db.get(BusinessProfile, sv.business_id)
    return {"business_id": sv.business_id, "name": bp.name if bp else None, "sector": bp.sector if bp else None,
            "tier": bp.tier if bp else None, "badge": bp.badge if bp else None, "trust_score": bp.trust_score if bp else None,
            "city": bp.city if bp else None, "funding_sought": float(bp.funding_sought) if bp else None, "saved_at": _iso(sv.created_at),
            "average_rating": bp.average_rating if bp else None, "rating_count": bp.rating_count if bp else 0}


def _save(db: Session, ip: InvestorProfile, business_id: int) -> SavedBusiness:
    sv = db.scalar(select(SavedBusiness).where(SavedBusiness.investor_id == ip.id, SavedBusiness.business_id == business_id))
    if not sv:
        sv = SavedBusiness(investor_id=ip.id, business_id=business_id)
        db.add(sv)
        db.flush()
    return sv


@router.get("/investors/me/saved-businesses", responses=errors(401, 403, 409))
def list_saved(params: PageParams = Depends(), user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = _own_investor(db, user)
    stmt = select(SavedBusiness).where(SavedBusiness.investor_id == ip.id).order_by(SavedBusiness.created_at.desc(), SavedBusiness.id.desc())
    return paginate(db, stmt, params, lambda sv: _saved_out(db, sv))


@router.put("/investors/me/saved-businesses/{business_id}", responses=errors(401, 403, 404, 409))
def save_business(business_id: int, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = _own_investor(db, user)
    _business(db, business_id)
    sv = _save(db, ip, business_id)
    db.commit()
    return _saved_out(db, sv)


@router.delete("/investors/me/saved-businesses/{business_id}", status_code=204, responses=errors(401, 403, 409))
def unsave_business(business_id: int, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = _own_investor(db, user)
    db.execute(delete(SavedBusiness).where(SavedBusiness.investor_id == ip.id, SavedBusiness.business_id == business_id))
    db.execute(delete(RecommendationFeedback).where(RecommendationFeedback.investor_id == ip.id,
                                                    RecommendationFeedback.business_id == business_id,
                                                    RecommendationFeedback.status == "saved"))
    db.commit()
    return Response(status_code=204)


class FeedbackIn(BaseModel):
    status: Literal["saved", "dismissed"]


def _feedback_out(f: RecommendationFeedback) -> dict:
    return {"business_id": f.business_id, "status": f.status, "updated_at": _iso(f.updated_at)}


@router.get("/recommendations/feedback", responses=errors(401, 403, 409))
def list_feedback(status: Literal["saved", "dismissed"] | None = None, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = _own_investor(db, user)
    stmt = select(RecommendationFeedback).where(RecommendationFeedback.investor_id == ip.id)
    if status:
        stmt = stmt.where(RecommendationFeedback.status == status)
    rows = db.scalars(stmt.order_by(RecommendationFeedback.updated_at.desc())).all()
    return {"items": [_feedback_out(f) for f in rows], "total": len(rows)}


@router.put("/recommendations/{business_id}/feedback", responses=errors(401, 403, 404, 409, 422))
def set_feedback(business_id: int, body: FeedbackIn, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    """Save or dismiss a recommendation. Dismissed businesses are left out of GET /api/recommendations by default."""
    ip = _own_investor(db, user)
    _business(db, business_id)
    f = db.scalar(select(RecommendationFeedback).where(RecommendationFeedback.investor_id == ip.id,
                                                       RecommendationFeedback.business_id == business_id))
    if f:
        f.status = body.status
        f.updated_at = utcnow()
    else:
        f = RecommendationFeedback(investor_id=ip.id, business_id=business_id, status=body.status)
        db.add(f)
    if body.status == "saved":
        _save(db, ip, business_id)
    else:
        db.execute(delete(SavedBusiness).where(SavedBusiness.investor_id == ip.id, SavedBusiness.business_id == business_id))
    db.commit()
    return _feedback_out(f)


@router.delete("/recommendations/{business_id}/feedback", status_code=204, responses=errors(401, 403, 409))
def clear_feedback(business_id: int, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = _own_investor(db, user)
    db.execute(delete(RecommendationFeedback).where(RecommendationFeedback.investor_id == ip.id,
                                                    RecommendationFeedback.business_id == business_id))
    db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------- notification preferences

class PreferencesIn(BaseModel):
    disabled_types: list[Literal["introduction", "message", "review", "report"]] = Field(default_factory=list, max_length=10)


def _prefs_out(disabled: set[str]) -> dict:
    return {"types": [{"type": t, "enabled": t not in disabled, "configurable": True} for t in CONFIGURABLE_TYPES]
            + [{"type": t, "enabled": True, "configurable": False} for t in MANDATORY_TYPES],
            "disabled_types": sorted(disabled)}


@router.get("/notifications/preferences", responses=errors(401))
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user.id))
    return _prefs_out(set(pref.disabled_types) if pref else set())


@router.put("/notifications/preferences", responses=errors(401, 422))
def put_preferences(body: PreferencesIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user.id))
    disabled = sorted(set(body.disabled_types))
    if pref:
        pref.disabled_types = disabled
    else:
        db.add(NotificationPreference(user_id=user.id, disabled_types=disabled))
    audit(db, user.id, "notification.preferences_updated", "user", user.id, {"disabled_types": disabled})
    db.commit()
    return _prefs_out(set(disabled))


# ---------------------------------------------------------------- review reports

class ReviewReportIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str = Field(min_length=10, max_length=2000)

    @field_validator("reason")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("A reason of at least 10 characters is required")
        return v


def review_report_out(db: Session, r: ReviewReport) -> dict:
    rev = db.get(Review, r.review_id)
    return {"id": r.id, "review_id": r.review_id, "reporter_id": r.reporter_id, "reason": r.reason, "status": r.status,
            "created_at": _iso(r.created_at), "resolved_by": r.resolved_by, "resolution_reason": r.resolution_reason,
            "resolved_at": _iso(r.resolved_at),
            "review": ({"id": rev.id, "business_id": rev.business_id, "stars": rev.stars, "text": rev.text, "status": rev.status}
                       if rev else None)}


@router.post("/reviews/{review_id}/report", status_code=201, responses=errors(400, 401, 403, 404, 409, 422))
def report_review(review_id: int, body: ReviewReportIn, user: User = Depends(require_role("business", "investor")),
                  db: Session = Depends(get_db)):
    """Report a published review for administrator moderation. Only approved (visible) reviews can be reported."""
    rev = db.get(Review, review_id)
    if not rev or rev.status != "approved":
        raise not_found("Review")
    if user.role == "business":
        bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
        if not bp or bp.id != rev.business_id:  # businesses only see reviews of their own profile
            raise not_found("Review")
    else:
        ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
        if ip and ip.id == rev.investor_id:
            raise AppError(400, "self_report", "You cannot report your own review")
    dup = db.scalar(select(ReviewReport).where(ReviewReport.review_id == rev.id, ReviewReport.reporter_id == user.id,
                                               ReviewReport.status == "open"))
    if dup:
        raise AppError(409, "duplicate_report", "You already have an open report for this review")
    r = ReviewReport(review_id=rev.id, reporter_id=user.id, reason=body.reason, status="open")
    db.add(r)
    db.flush()
    audit(db, user.id, "review_report.created", "review_report", r.id, {"review_id": rev.id})
    db.commit()
    return review_report_out(db, r)


class ReviewReportActionIn(BaseModel):
    action: Literal["uphold", "dismiss"]
    reason: str = Field(min_length=5, max_length=2000)

    @field_validator("reason")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("A reason of at least 5 characters is required")
        return v


@router.get("/admin/review-reports", responses=errors(401, 403))
def list_review_reports(status: Literal["open", "upheld", "dismissed"] | None = "open", params: PageParams = Depends(),
                        admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(ReviewReport)
    if status:
        stmt = stmt.where(ReviewReport.status == status)
    return paginate(db, stmt.order_by(ReviewReport.created_at.asc(), ReviewReport.id.asc()), params, lambda r: review_report_out(db, r))


@router.patch("/admin/review-reports/{report_id}", responses=errors(401, 403, 404, 409, 422))
def resolve_review_report(report_id: int, body: ReviewReportActionIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Uphold (the review is removed) or dismiss a review report. Reason mandatory, audited (BR-12)."""
    r = db.get(ReviewReport, report_id)
    if not r:
        raise not_found("Report")
    if r.status != "open":
        raise AppError(409, "already_resolved", "This report has already been resolved")
    r.status = "upheld" if body.action == "uphold" else "dismissed"
    r.resolved_by, r.resolution_reason, r.resolved_at = admin.id, body.reason, utcnow()
    db.add(ModerationRecord(target_type="review_report", target_id=r.id, action=body.action, reason=body.reason, actor_id=admin.id))
    rev = db.get(Review, r.review_id)
    removed = False
    if r.status == "upheld" and rev and rev.status != "removed":
        rev.status, rev.moderated_by, rev.moderated_at = "removed", admin.id, utcnow()
        db.add(ModerationRecord(target_type="review", target_id=rev.id, action="remove", reason=body.reason, actor_id=admin.id))
        removed = True
    audit(db, admin.id, f"admin.review_report_{r.status}", "review_report", r.id,
          {"reason": body.reason, "review_id": r.review_id, "review_removed": removed})
    if r.reporter_id:
        notify(db, r.reporter_id, "report", f"Your review report was {r.status}", body.reason, None)
    db.commit()
    if removed and rev:
        from app.core import intelligence
        intelligence.recompute_tier(db, rev.business_id)
    return review_report_out(db, r)


# ---------------------------------------------------------------- comparison PDF

@router.get("/compare/report", response_class=Response, responses={200: {"content": {"application/pdf": {}}}, **errors(401, 403, 404, 422)})
def compare_report(ids: list[int] = Query(..., min_length=2, max_length=5), user: User = Depends(investor_only),
                   db: Session = Depends(get_db)):
    """Server-generated PDF comparing 2-5 businesses on revenue, tier, Trust Score and match score (stored values only)."""
    unique = list(dict.fromkeys(ids))
    if len(unique) < 2:
        raise AppError(422, "validation_error", "Select two to five different businesses",
                       [{"field": "ids", "message": "two to five distinct ids"}])
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    rows = []
    for bid in unique:
        b = visible_business(db, bid, user)
        latest = db.scalar(select(FinancialRecord).where(FinancialRecord.business_id == b.id).order_by(FinancialRecord.year.desc()).limit(1))
        rec = db.scalar(select(Recommendation).where(Recommendation.investor_id == ip.id, Recommendation.business_id == b.id)) if ip else None
        rows.append({"business": b, "latest": latest, "match_score": rec.score if rec else None})
    pdf = report.build_compare_pdf(rows)
    audit(db, user.id, "compare.report_generated", "business_profile", None, {"business_ids": unique}, commit=True)
    return Response(pdf, media_type="application/pdf", headers={
        "Content-Disposition": 'attachment; filename="venturebridge-comparison.pdf"', "Cache-Control": "no-store"})

