"""M-12 Administration (FR-12.1 to FR-12.5, BR-12)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.businesses.service import business_out
from app.core import intelligence
from app.core.audit import audit
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams, paginate
from app.database.models import (AuditLog, BusinessProfile, Conversation, FraudAlert, Introduction, ModerationRecord, Recommendation,
                                 Review, TrustScoreRecord, User, VerificationDocument, VerificationResult, utcnow)
from app.database.session import get_db
from app.notifications.service import notify
from app.reviews.service import review_out
from app.security.deps import require_role
from app.storage import service as storage

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_only = require_role("admin")


class Reasoned(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)

    @field_validator("reason")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("A reason of at least 5 characters is required")
        return v


class OverrideIn(Reasoned):
    decision: Literal["approve", "reject"]


class ModerationIn(Reasoned):
    action: Literal["approve", "reject", "remove"]


class AlertUpdateIn(Reasoned):
    status: Literal["dismissed", "confirmed"]


class UserUpdateIn(Reasoned):
    is_active: bool


def _iso(d):
    return d.isoformat() if d else None


def user_admin_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "role": u.role, "is_active": u.is_active, "created_at": _iso(u.created_at),
            "last_login_at": _iso(u.last_login_at)}


@router.get("/users")
def list_users(role: Literal["business", "investor", "admin"] | None = None, q: str | None = Query(None, max_length=100),
               params: PageParams = Depends(), admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(User)
    if role:
        stmt = stmt.where(User.role == role)
    if q:
        stmt = stmt.where(func.lower(User.email).contains(q.lower()))
    return paginate(db, stmt.order_by(User.id.desc()), params, user_admin_out)


@router.patch("/users/{user_id}")
def update_user(user_id: int, body: UserUpdateIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise not_found("User")
    if u.id == admin.id:
        raise AppError(400, "self_action", "Administrators cannot deactivate themselves")
    u.is_active = body.is_active
    u.token_version += 1  # revoke sessions
    audit(db, admin.id, "admin.user_activated" if body.is_active else "admin.user_deactivated", "user", u.id, {"reason": body.reason})
    db.commit()
    return user_admin_out(u)


def _doc_out(d: VerificationDocument) -> dict:
    return {"id": d.id, "doc_type": d.doc_type, "original_filename": d.original_filename, "content_type": d.content_type,
            "size_bytes": d.size_bytes, "status": d.status, "status_message": d.status_message, "uploaded_at": _iso(d.uploaded_at),
            "processed_at": _iso(d.processed_at)}


@router.get("/verifications")
def verification_queue(badge: Literal["pending", "verified", "not_verified"] | None = "pending", params: PageParams = Depends(),
                       admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(BusinessProfile)
    if badge:
        stmt = stmt.where(BusinessProfile.badge == badge)
    return paginate(db, stmt.order_by(BusinessProfile.updated_at.desc()), params,
                    lambda bp: business_out(bp, full=False, include_financials=False))


@router.get("/verifications/{business_id}")
def verification_evidence(business_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    docs = db.scalars(select(VerificationDocument).where(VerificationDocument.business_id == bp.id).order_by(VerificationDocument.id)).all()
    results = db.scalars(select(VerificationResult).where(VerificationResult.business_id == bp.id).order_by(VerificationResult.id.desc())).all()
    history = db.scalars(select(TrustScoreRecord).where(TrustScoreRecord.business_id == bp.id).order_by(TrustScoreRecord.id.desc())).all()
    return {
        "business": business_out(bp, full=True),
        "documents": [_doc_out(d) for d in docs],
        "results": [{"id": r.id, "document_id": r.document_id, "ocr_engine": r.ocr_engine, "field_similarities": r.field_similarities,
                     "similarity": r.similarity, "rules_passed": r.rules_passed, "rules_total": r.rules_total,
                     "rule_details": r.rule_details, "created_at": _iso(r.created_at)} for r in results],
        "trust_history": [{"id": t.id, "score": t.score, "badge": t.badge, "source": t.source, "reason": t.reason, "actor_id": t.actor_id,
                           "created_at": _iso(t.created_at)} for t in history],
    }


@router.get("/documents/{document_id}/file")
def download_document(document_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    d = db.get(VerificationDocument, document_id)
    if not d:
        raise not_found("Document")
    data = storage.read_bytes(d.storage_key)
    audit(db, admin.id, "admin.document_accessed", "verification_document", d.id, {"business_id": d.business_id}, commit=True)  # SEC-6
    return Response(content=data, media_type=d.content_type, headers={
        "Content-Disposition": f'attachment; filename="document-{d.id}"', "Cache-Control": "no-store"})


@router.post("/verifications/{business_id}/override")
def override_verification(business_id: int, body: OverrideIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    before = {"badge": bp.badge, "trust_score": bp.trust_score}
    # The Trust Score itself is left as computed; the override sets the badge and is recorded with its reason.
    bp.badge = "verified" if body.decision == "approve" else "not_verified"
    db.add(TrustScoreRecord(business_id=bp.id, score=bp.trust_score, badge=bp.badge, source="override", reason=body.reason, actor_id=admin.id))
    audit(db, admin.id, "admin.verification_override", "business_profile", bp.id,
          {"decision": body.decision, "reason": body.reason, "before": before, "after": {"badge": bp.badge, "trust_score": bp.trust_score}})
    notify(db, bp.user_id, "verification", f"Verification {'approved' if body.decision == 'approve' else 'rejected'} by an administrator",
           body.reason, "/business/verification")
    db.commit()
    intelligence.recompute_tier(db, bp.id)
    db.refresh(bp)
    return {"business_id": bp.id, "badge": bp.badge, "trust_score": bp.trust_score, "tier": bp.tier}


def _alert_out(a: FraudAlert) -> dict:
    return {"id": a.id, "business_id": a.business_id, "financial_record_id": a.financial_record_id, "metric": a.metric, "value": a.value,
            "zscore": a.zscore, "severity": a.severity, "status": a.status, "details": a.details, "created_at": _iso(a.created_at),
            "resolved_by": a.resolved_by, "resolution_reason": a.resolution_reason, "resolved_at": _iso(a.resolved_at)}


@router.get("/alerts")
def list_alerts(status: Literal["open", "dismissed", "confirmed"] | None = None, params: PageParams = Depends(),
                admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(FraudAlert)
    if status:
        stmt = stmt.where(FraudAlert.status == status)
    return paginate(db, stmt.order_by(FraudAlert.created_at.desc(), FraudAlert.id.desc()), params, _alert_out)


@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: int, body: AlertUpdateIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    a = db.get(FraudAlert, alert_id)
    if not a:
        raise not_found("Alert")
    a.status, a.resolution_reason, a.resolved_by, a.resolved_at = body.status, body.reason, admin.id, utcnow()
    audit(db, admin.id, f"admin.alert_{body.status}", "fraud_alert", a.id, {"reason": body.reason})
    db.commit()
    return _alert_out(a)


@router.get("/moderation")
def moderation_queue(status: Literal["pending", "approved", "rejected", "removed"] = "pending", params: PageParams = Depends(),
                     admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(Review).where(Review.status == status).order_by(Review.created_at.asc())
    return paginate(db, stmt, params, lambda r: review_out(db, r, include_status=True))


@router.patch("/moderation/{review_id}")
def moderate(review_id: int, body: ModerationIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    r = db.get(Review, review_id)
    if not r:
        raise not_found("Review")
    new_status = {"approve": "approved", "reject": "rejected", "remove": "removed"}[body.action]
    r.status, r.moderated_by, r.moderated_at = new_status, admin.id, utcnow()
    db.add(ModerationRecord(target_type="review", target_id=r.id, action=body.action, reason=body.reason, actor_id=admin.id))
    audit(db, admin.id, f"admin.review_{new_status}", "review", r.id, {"reason": body.reason})
    from app.database.models import InvestorProfile
    ip = db.get(InvestorProfile, r.investor_id)
    if ip:
        notify(db, ip.user_id, "review", f"Your review was {new_status}", body.reason, None)
    db.commit()
    intelligence.recompute_tier(db, r.business_id)  # re-tier trigger after moderation (contract request)
    return review_out(db, r, include_status=True)


def _parse_dt(v: str | None, end: bool = False) -> datetime | None:
    if not v:
        return None
    try:
        if len(v) == 10:
            d = date.fromisoformat(v)
            dt = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
            return dt + timedelta(days=1) if end else dt
        dt = datetime.fromisoformat(v)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        raise AppError(422, "validation_error", "Invalid date", [{"field": "to" if end else "from", "message": "use ISO 8601"}])


@router.get("/audit-logs")
def audit_logs(from_: str | None = Query(None, alias="from"), to: str | None = None, actor: int | None = None,
               action: str | None = Query(None, max_length=64), params: PageParams = Depends(),
               admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(AuditLog)
    start, end = _parse_dt(from_), _parse_dt(to, end=True)
    if start:
        stmt = stmt.where(AuditLog.created_at >= start)
    if end:
        stmt = stmt.where(AuditLog.created_at < end)
    if actor:
        stmt = stmt.where(AuditLog.actor_id == actor)
    if action:
        stmt = stmt.where(AuditLog.action.startswith(action))
    return paginate(db, stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()), params, lambda a: {
        "id": a.id, "actor_id": a.actor_id, "action": a.action, "entity": a.entity, "entity_id": a.entity_id, "details": a.details,
        "created_at": _iso(a.created_at)})


@router.get("/analytics")
def platform_analytics(period: int = Query(30, ge=1, le=365, description="Period in days"), admin: User = Depends(admin_only),
                       db: Session = Depends(get_db)):
    """FR-12.5: all values are real database counts for the period."""
    since = utcnow() - timedelta(days=period)
    count = lambda stmt: db.scalar(stmt) or 0  # noqa: E731
    users_total = {r: count(select(func.count()).where(User.role == r)) for r in ("business", "investor", "admin")}
    users_new = {r: count(select(func.count()).where(User.role == r, User.created_at >= since)) for r in ("business", "investor", "admin")}
    matched_pairs = count(select(func.count()).select_from(Recommendation).where(Recommendation.score > 0))
    accepted_intros = count(select(func.count()).select_from(Introduction).where(Introduction.status == "accepted"))
    conversations = count(select(func.count()).select_from(Conversation))
    conv_period = count(select(func.count()).select_from(Conversation).where(Conversation.created_at >= since))
    match_base = matched_pairs + accepted_intros
    docs_uploaded = count(select(func.count()).select_from(VerificationDocument).where(VerificationDocument.uploaded_at >= since))
    docs_processed = count(select(func.count()).select_from(VerificationDocument).where(
        VerificationDocument.uploaded_at >= since, VerificationDocument.status.in_(("processed", "unreadable", "failed"))))
    badges = {b: count(select(func.count()).where(BusinessProfile.badge == b)) for b in ("verified", "pending", "not_verified")}
    verified_in_period = count(select(func.count(func.distinct(TrustScoreRecord.business_id))).where(
        TrustScoreRecord.badge == "verified", TrustScoreRecord.created_at >= since))
    return {
        "period_days": period,
        "user_growth": {"total": users_total, "new_in_period": users_new},
        "match_conversion": {"matched_pairs": match_base, "conversations_total": conversations, "conversations_in_period": conv_period,
                             "rate": round(conversations / match_base, 4) if match_base else None},
        "verification_throughput": {"documents_uploaded": docs_uploaded, "documents_processed": docs_processed,
                                    "businesses_verified_in_period": verified_in_period, "badges": badges},
        "moderation": {"pending_reviews": count(select(func.count()).where(Review.status == "pending")),
                       "open_alerts": count(select(func.count()).where(FraudAlert.status == "open"))},
    }
