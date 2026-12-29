"""M-12 Administration (FR-12.1 to FR-12.5, BR-12)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.businesses.service import business_out, mask_cnic, version_out
from app.core import intelligence
from app.core.audit import audit
from app.core.errors import AppError, not_found
from app.core.pagination import PageParams, paginate
from app.database.models import (AuditLog, BusinessProfile, BusinessProfileVersion, Conversation, FraudAlert, Introduction, ModerationRecord, Recommendation,
                                 Review, TrustScoreRecord, User, VerificationDecision, VerificationDocument, VerificationResult, utcnow)
from app.database.session import get_db
from app.notifications.service import notify
from app.reviews.service import review_out
from app.admin.schemas import ProfileReportOut, ProfileReportPage, TimeSeriesOut, errors
from app.reviews.api import report_out
from app.reviews.models import ProfileReport
from app.database.models import InvestorProfile
from app.security.deps import require_role
from app.storage import service as storage
from app.trust import service as trust
from app.verification import engine, explain, redact, review
from app.verification import service as verification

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
    reason_code: str = Field(max_length=40)
    internal_note: str | None = Field(default=None, max_length=2000)  # never shown to the business
    document_set: str | None = Field(default=None, max_length=64)  # what the reviewer was looking at
    seen_decision: int | None = Field(default=None, ge=0)  # newest decision on screen; refuses a silent overwrite


class DocumentReviewIn(Reasoned):
    decision: Literal["approve", "reject", "resubmission"]
    reason_code: str = Field(max_length=40)
    internal_note: str | None = Field(default=None, max_length=2000)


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
    u = _apply_user_update(db, admin, user_id, body.is_active, body.reason)
    db.commit()
    return user_admin_out(u)


def _apply_user_update(db: Session, admin: User, user_id: int, is_active: bool, reason: str, batch: str | None = None) -> User:
    u = db.get(User, user_id)
    if not u:
        raise not_found("User")
    if u.id == admin.id:
        raise AppError(400, "self_action", "Administrators cannot deactivate themselves")
    if u.role == "admin":
        raise AppError(403, "forbidden", "Administrator accounts cannot be changed from the console")
    u.is_active = is_active
    u.token_version += 1  # revoke sessions
    audit(db, admin.id, "admin.user_activated" if is_active else "admin.user_deactivated", "user", u.id, _details(reason, batch))
    return u


def _details(reason: str, batch: str | None, **extra) -> dict:
    d = {"reason": reason, **extra}
    if batch:
        d["batch_id"] = batch
    return d


def _doc_out(d: VerificationDocument) -> dict:  # filenames are user text and may hold identifiers
    return {"review_status": d.review_status, "review_reason": d.review_reason, "removed_at": _iso(d.removed_at),
            "id": d.id, "doc_type": d.doc_type, "original_filename": redact.mask_numbers(d.original_filename), "content_type": d.content_type,
            "size_bytes": d.size_bytes, "status": d.status, "status_message": d.status_message, "uploaded_at": _iso(d.uploaded_at),
            "processed_at": _iso(d.processed_at)}


@router.get("/businesses/{business_id}/versions", summary="Read-only profile version history")
def business_versions(business_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    rows = db.scalars(select(BusinessProfileVersion).where(BusinessProfileVersion.business_id == bp.id)
                      .order_by(BusinessProfileVersion.version_number.desc())).all()
    items = []
    for v in rows:
        out = version_out(v, include_snapshot=True)
        if out.get("snapshot", {}).get("owner_cnic"):
            out["snapshot"]["owner_cnic"] = mask_cnic(out["snapshot"]["owner_cnic"])
        items.append(out)
    audit(db, admin.id, "admin.versions_viewed", "business_profile", bp.id, {}, commit=True)
    return {"items": items}


def _awaiting_review(db: Session) -> dict[int, list]:
    """Business id -> its current documents that wait for a reviewer, whatever the badge says."""
    ids = db.scalars(select(VerificationDocument.business_id).where(
        VerificationDocument.removed_at.is_(None), VerificationDocument.review_status.is_(None)).distinct()).all()
    out = {}
    for business_id in ids:
        docs = verification.latest_documents(db, business_id)
        results = verification.latest_results(db, [d.id for d in docs.values()])
        waiting = [d for d in docs.values() if explain.needs_admin(d, results.get(d.id))]
        if waiting:
            out[business_id] = waiting
    return out


def _utc(at: datetime) -> datetime:
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)  # SQLite drops the zone


def _waiting_for(db: Session, waiting: dict[int, list], reason: str) -> list[int]:
    """Businesses with at least one undecided document held up for this reason."""
    results = verification.latest_results(db, [d.id for docs in waiting.values() for d in docs])

    def holds(d) -> bool:
        state = explain.document_state(d, results.get(d.id))
        if reason == "unreadable":
            return state["stage"] in ("unreadable", "failed")
        return state["waiting_on"] == ("admin" if reason == "admin_review" else "owner")

    return [business_id for business_id, docs in waiting.items() if any(holds(d) for d in docs)]


@router.get("/verifications")
def verification_queue(badge: Literal["awaiting", "escalated", "pending", "verified", "not_verified"] | None = "pending",
                       sort: Literal["updated", "waiting"] = "updated",
                       reason: Literal["admin_review", "owner_action", "unreadable"] | None = None,
                       waiting_days: int | None = Query(None, ge=0, le=3650),
                       params: PageParams = Depends(), admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """``awaiting`` lists every business with an undecided submission, including already Verified ones.
    ``reason``, ``waiting_days`` and ``sort=waiting`` look at those undecided documents."""
    waiting = _awaiting_review(db)
    since = {business_id: min(_utc(d.uploaded_at) for d in docs) for business_id, docs in waiting.items()}
    stmt = select(BusinessProfile)
    if badge == "awaiting":
        stmt = stmt.where(BusinessProfile.id.in_(list(waiting) or [-1]))
    elif badge == "escalated":
        newest = select(func.max(VerificationDecision.id)).group_by(VerificationDecision.business_id)
        stmt = stmt.where(BusinessProfile.id.in_(select(VerificationDecision.business_id).where(
            VerificationDecision.id.in_(newest), VerificationDecision.decision == "escalate")))
    elif badge:
        stmt = stmt.where(BusinessProfile.badge == badge)
    if reason:
        stmt = stmt.where(BusinessProfile.id.in_(_waiting_for(db, waiting, reason) or [-1]))
    if waiting_days is not None:
        oldest = datetime.now(timezone.utc) - timedelta(days=waiting_days)
        stmt = stmt.where(BusinessProfile.id.in_([b for b, at in since.items() if at <= oldest] or [-1]))
    ordering = [BusinessProfile.updated_at.desc()]
    if sort == "waiting" and since:
        rank = {business_id: i for i, business_id in enumerate(sorted(since, key=since.get))}
        ordering.insert(0, case(rank, value=BusinessProfile.id, else_=len(rank)))

    def row(bp: BusinessProfile) -> dict:
        docs = waiting.get(bp.id, [])
        return {**business_out(bp, full=False, include_financials=False), "documents_awaiting": len(docs),
                "submitted_at": _iso(max((d.uploaded_at for d in docs), default=None)),
                "waiting_since": _iso(since.get(bp.id))}

    return paginate(db, stmt.order_by(*ordering), params, row)


def _decision_revision(db: Session, business_id: int) -> int:
    """Id of the newest recorded decision on this business, 0 when there is none."""
    return db.scalar(select(func.max(VerificationDecision.id)).where(VerificationDecision.business_id == business_id)) or 0


@router.get("/verifications/{business_id}")
def verification_evidence(business_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    docs = db.scalars(select(VerificationDocument).where(VerificationDocument.business_id == bp.id).order_by(VerificationDocument.id)).all()
    results = db.scalars(select(VerificationResult).where(VerificationResult.business_id == bp.id).order_by(VerificationResult.id.desc())).all()
    history = db.scalars(select(TrustScoreRecord).where(TrustScoreRecord.business_id == bp.id).order_by(TrustScoreRecord.id.desc())).all()
    audit(db, admin.id, "admin.verification_viewed", "business_profile", bp.id, {}, commit=True)
    current = verification.latest_documents(db, bp.id)
    by_document = {}
    for r in results:  # newest first
        by_document.setdefault(r.document_id, r)
    profile = verification.profile_dict(bp)
    return {
        "business": {**business_out(bp, full=True), "owner_cnic": mask_cnic(bp.owner_cnic)},
        "document_set": verification.review_key(db, bp),
        "decision_revision": _decision_revision(db, bp.id),
        "current": [{"document_id": d.id, **explain.document_state(d, by_document.get(d.id)),
                     "comparison": explain.comparison(d, by_document.get(d.id), profile)} for d in current.values()],
        "income_tax_exception": bp.income_tax_exception,
        "fraud_indicators": verification.latest_computed_details(db, bp.id).get("fraud_indicators", []),
        "documents": [_doc_out(d) for d in docs],
        "results": [{"id": r.id, "document_id": r.document_id, "ocr_engine": r.ocr_engine, "field_similarities": r.field_similarities,
                     "similarity": r.similarity, "rules_passed": r.rules_passed, "rules_total": r.rules_total,
                     "rule_details": r.rule_details, "extracted": r.extracted or {},
                     "findings": (r.findings or {}).get("items", []), "category": (r.findings or {}).get("category"),
                     "codes": (r.findings or {}).get("codes"), "created_at": _iso(r.created_at)} for r in results],
        "trust_history": [{"id": t.id, "score": t.score, "badge": t.badge, "source": t.source, "reason": t.reason, "actor_id": t.actor_id,
                           "created_at": _iso(t.created_at)} for t in history],
    }


@router.get("/documents/{document_id}/file")
def download_document(document_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """A redacted image of the document. The stored file is never sent to an administrator."""
    d = db.get(VerificationDocument, document_id)
    if not d:
        raise not_found("Document")
    try:
        data = redact.redacted_png(storage.read_bytes(d.storage_key), d.content_type, d.doc_type)
    except redact.RedactionUnavailable as exc:
        audit(db, admin.id, "admin.document_withheld", "verification_document", d.id,
              {"business_id": d.business_id, "outcome": "withheld", "cause": str(exc)}, commit=True)
        raise AppError(409, "redaction_unavailable",
                       f"{exc}. Use the fields read from the document, or ask for a clearer copy.") from exc
    # SEC-6: written before the file leaves; if this fails, nothing is disclosed.
    audit(db, admin.id, "admin.document_accessed", "verification_document", d.id,
          {"business_id": d.business_id, "rendition": "redacted", "outcome": "shown"}, commit=True)
    return Response(content=data, media_type="image/png", headers={
        "Content-Disposition": f'inline; filename="document-{d.id}-redacted.png"', "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff"})


@router.post("/verifications/{business_id}/override")
def override_verification(business_id: int, body: OverrideIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    if body.seen_decision is not None and body.seen_decision != _decision_revision(db, business_id):
        raise AppError(409, "stale_decision", "Another decision was recorded while you were reviewing. Refresh and check again.")
    if body.document_set and db.get(BusinessProfile, business_id) is not None:
        if body.document_set != verification.review_key(db, db.get(BusinessProfile, business_id)):
            raise AppError(409, "stale_document", "The submission changed while you were reviewing it. Refresh and check again.")
    bp = _apply_override(db, admin, business_id, body.decision, body.reason, code=body.reason_code, internal=body.internal_note)
    db.commit()
    intelligence.recompute_tier(db, bp.id)
    trust.schedule(db, bp.id)
    db.refresh(bp)
    return {"business_id": bp.id, "badge": bp.badge, "trust_score": bp.trust_score, "tier": bp.tier}


def _apply_override(db: Session, admin: User, business_id: int, decision: str, reason: str, batch: str | None = None,
                    *, code: str, internal: str | None = None) -> BusinessProfile:
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    if decision == "approve":
        review.require_no_open_flags(db, bp.id)
    review.add_decision(db, bp.id, decision, code, reason, admin.id, internal)
    before = {"badge": bp.badge, "trust_score": bp.trust_score}
    # The Trust Score itself is left as computed; the override sets the badge and is recorded with its reason.
    bp.badge = "verified" if decision == "approve" else "not_verified"
    for d in verification.latest_documents(db, bp.id).values():
        _mark_reviewed(db, admin, d, "approved" if decision == "approve" else "rejected", reason)
    db.flush()
    document_set = verification.review_key(db, bp)
    db.add(TrustScoreRecord(business_id=bp.id, score=bp.trust_score, badge=bp.badge, source="override", reason=reason, actor_id=admin.id,
                            details={"document_set": document_set}))
    audit(db, admin.id, "admin.verification_override", "business_profile", bp.id,
          _details(reason, batch, decision=decision, before=before, after={"badge": bp.badge, "trust_score": bp.trust_score}))
    notify(db, bp.user_id, "verification", f"Verification {'approved' if decision == 'approve' else 'rejected'} by an administrator",
           reason, "/dashboard/verification")
    return bp


class EscalateIn(Reasoned):
    reason_code: str = Field(max_length=40)
    internal_note: str | None = Field(default=None, max_length=2000)


@router.post("/verifications/{business_id}/escalate", responses=errors(401, 403, 404, 409, 422))
def escalate_verification(business_id: int, body: EscalateIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Set a case aside for another look. The badge and score stay as they are; the business sees nothing."""
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    review.add_decision(db, bp.id, "escalate", body.reason_code, body.reason, admin.id, body.internal_note)
    audit(db, admin.id, "admin.verification_escalated", "business_profile", bp.id, {"reason": body.reason})
    db.commit()
    return {"business_id": bp.id, "badge": bp.badge}


class ReuploadIn(Reasoned):
    reason_code: str = Field(max_length=40)
    internal_note: str | None = Field(default=None, max_length=2000)


@router.post("/verifications/{business_id}/documents/{document_id}/request-reupload", responses=errors(401, 403, 404, 409, 422))
def request_reupload(business_id: int, document_id: int, body: ReuploadIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """UC-4 alternative flow 3a: the badge is set to Pending and the business user is asked for a new document."""
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    d = db.get(VerificationDocument, document_id)
    if not d or d.business_id != bp.id:
        raise not_found("Document")
    _require_current(db, d)
    if d.review_status == "resubmission_required":
        raise AppError(409, "already_decided", "A new copy has already been requested")
    review.add_decision(db, bp.id, "resubmission", body.reason_code, body.reason, admin.id, body.internal_note, d.id)
    before = {"badge": bp.badge, "trust_score": bp.trust_score}
    bp.badge = "pending"
    d.status_message = f"Re-upload requested by an administrator: {body.reason}"[:500]
    _mark_reviewed(db, admin, d, "resubmission_required", body.reason)
    db.add(TrustScoreRecord(business_id=bp.id, score=bp.trust_score, badge="pending", source="reupload", reason=body.reason,
                            actor_id=admin.id, details={"document_id": d.id, "doc_type": d.doc_type}))
    audit(db, admin.id, "admin.reupload_requested", "verification_document", d.id,
          {"reason": body.reason, "business_id": bp.id, "doc_type": d.doc_type, "before": before, "after": {"badge": bp.badge}})
    notify(db, bp.user_id, "verification", f"Please re-upload your {d.doc_type} document", body.reason, "/dashboard/verification")
    db.commit()
    intelligence.recompute_tier(db, bp.id)
    trust.schedule(db, bp.id)
    db.refresh(bp)
    return {"business_id": bp.id, "document_id": d.id, "badge": bp.badge, "status_message": d.status_message}


def _require_current(db: Session, d: VerificationDocument) -> None:
    latest = verification.latest_documents(db, d.business_id).get(d.doc_type)
    if latest is None or latest.id != d.id:
        raise AppError(409, "stale_document", "A newer version was submitted. Refresh and review that one.")


def _mark_reviewed(db: Session, admin: User, d: VerificationDocument, decision: str, reason: str) -> None:
    d.review_status, d.review_reason, d.reviewed_by = decision, reason, admin.id
    d.reviewed_at = datetime.now(timezone.utc)
    verification.add_event(db, d, decision, reason, admin.id)


@router.post("/documents/{document_id}/review", responses=errors(401, 403, 404, 409, 422))
def review_document(document_id: int, body: DocumentReviewIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Approve, reject or ask again for one document. The business badge is decided separately (override)."""
    d = db.get(VerificationDocument, document_id)
    if not d or d.removed_at is not None:
        raise not_found("Document")
    bp = db.get(BusinessProfile, d.business_id)
    decision = {"approve": "approved", "reject": "rejected", "resubmission": "resubmission_required"}[body.decision]
    _require_current(db, d)
    if d.review_status == decision:
        raise AppError(409, "already_decided", "This decision is already recorded")
    review.add_decision(db, bp.id, body.decision, body.reason_code, body.reason, admin.id, body.internal_note, d.id)
    _mark_reviewed(db, admin, d, decision, body.reason)
    badge_change = decision != "approved" and d.doc_type in engine.DOC_TYPES
    if badge_change:  # a refused scored document cannot keep the business Verified
        bp.badge = "pending"
        db.add(TrustScoreRecord(business_id=bp.id, score=bp.trust_score, badge="pending", source="reupload",
                                reason=body.reason, actor_id=admin.id, details={"document_id": d.id, "doc_type": d.doc_type}))
    audit(db, admin.id, "admin.document_reviewed", "verification_document", d.id,
          {"reason": body.reason, "business_id": bp.id, "doc_type": d.doc_type, "decision": decision})
    title = {"approved": "approved", "rejected": "rejected", "resubmission_required": "needs to be submitted again"}[decision]
    notify(db, bp.user_id, "verification", f"Your {d.doc_type.replace('_', ' ')} document {title}", body.reason,
           "/dashboard/verification")
    db.commit()
    if badge_change:
        intelligence.recompute_tier(db, bp.id)
    trust.schedule(db, bp.id)
    return {"document_id": d.id, "review_status": d.review_status, "badge": bp.badge}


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
    a = _apply_alert(db, admin, alert_id, body.status, body.reason)
    db.commit()
    trust.schedule(db, a.business_id)
    return _alert_out(a)


def _apply_alert(db: Session, admin: User, alert_id: int, status: str, reason: str, batch: str | None = None) -> FraudAlert:
    a = db.get(FraudAlert, alert_id)
    if not a:
        raise not_found("Alert")
    a.status, a.resolution_reason, a.resolved_by, a.resolved_at = status, reason, admin.id, utcnow()
    audit(db, admin.id, f"admin.alert_{status}", "fraud_alert", a.id, _details(reason, batch))
    return a


@router.get("/moderation")
def moderation_queue(status: Literal["pending", "approved", "rejected", "removed"] = "pending", params: PageParams = Depends(),
                     admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(Review).where(Review.status == status).order_by(Review.created_at.asc())
    return paginate(db, stmt, params, lambda r: review_out(db, r, include_status=True))


@router.patch("/moderation/{review_id}")
def moderate(review_id: int, body: ModerationIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    r = _apply_moderation(db, admin, review_id, body.action, body.reason)
    db.commit()
    intelligence.recompute_tier(db, r.business_id)  # re-tier trigger after moderation (contract request)
    trust.schedule(db, r.business_id)
    return review_out(db, r, include_status=True)


def _apply_moderation(db: Session, admin: User, review_id: int, action: str, reason: str, batch: str | None = None) -> Review:
    r = db.get(Review, review_id)
    if not r:
        raise not_found("Review")
    new_status = {"approve": "approved", "reject": "rejected", "remove": "removed"}[action]
    r.status, r.moderated_by, r.moderated_at = new_status, admin.id, utcnow()
    db.add(ModerationRecord(target_type="review", target_id=r.id, action=action, reason=reason, actor_id=admin.id))
    audit(db, admin.id, f"admin.review_{new_status}", "review", r.id, _details(reason, batch))
    ip = db.get(InvestorProfile, r.investor_id)
    if ip:
        notify(db, ip.user_id, "review", f"Your review was {new_status}", reason, None)
    return r


# ---------------------------------------------------------------- batch actions (each item applied and audited individually)

class BatchBase(Reasoned):
    ids: list[int] = Field(min_length=1, max_length=100)

    @field_validator("ids")
    @classmethod
    def _unique(cls, v: list[int]) -> list[int]:
        return list(dict.fromkeys(v))


class BatchOverrideIn(BatchBase):
    decision: Literal["approve", "reject"]
    reason_code: str = Field(max_length=40)


class BatchUserIn(BatchBase):
    is_active: bool


class BatchAlertIn(BatchBase):
    status: Literal["dismissed", "confirmed"]


class BatchModerationIn(BatchBase):
    action: Literal["approve", "reject", "remove"]


def _run_batch(db: Session, admin: User, kind: str, ids: list[int], reason: str, apply, extra: dict) -> tuple[dict, list[int]]:
    """Apply `apply(id, batch_id)` to every id in its own savepoint so one failure does not undo the others.
    A summary entry is audited in addition to the per-item entries (SEC-11: bulk overrides are traceable)."""
    import uuid
    batch_id = uuid.uuid4().hex
    succeeded, failed = [], []
    for item_id in ids:
        sp = db.begin_nested()
        try:
            apply(item_id, batch_id)
            sp.commit()
            succeeded.append(item_id)
        except AppError as exc:
            sp.rollback()
            failed.append({"id": item_id, "code": exc.code, "message": exc.message})
    audit(db, admin.id, f"admin.batch_{kind}", "batch", batch_id,
          {"reason": reason, "requested": ids, "succeeded": succeeded, "failed": [f["id"] for f in failed], **extra})
    db.commit()
    if succeeded:
        trust.schedule(db, None)
    return {"batch_id": batch_id, "succeeded": succeeded, "failed": failed}, succeeded


@router.post("/verifications/batch-override", responses=errors(401, 403, 422))
def batch_override(body: BatchOverrideIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    review.require_reason_code(body.decision, body.reason_code)  # refuse the whole batch, not item by item
    out, done = _run_batch(db, admin, "verification_override", body.ids, body.reason,
                           lambda i, b: _apply_override(db, admin, i, body.decision, body.reason, b, code=body.reason_code),
                           {"decision": body.decision, "reason_code": body.reason_code})
    for bid in done:
        intelligence.recompute_tier(db, bid)
    return out


@router.post("/users/batch", responses=errors(401, 403, 422))
def batch_users(body: BatchUserIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    out, _ = _run_batch(db, admin, "user_update", body.ids, body.reason,
                        lambda i, b: _apply_user_update(db, admin, i, body.is_active, body.reason, b), {"is_active": body.is_active})
    return out


@router.post("/alerts/batch", responses=errors(401, 403, 422))
def batch_alerts(body: BatchAlertIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    out, _ = _run_batch(db, admin, "alert_update", body.ids, body.reason,
                        lambda i, b: _apply_alert(db, admin, i, body.status, body.reason, b), {"status": body.status})
    return out


@router.post("/moderation/batch", responses=errors(401, 403, 422))
def batch_moderation(body: BatchModerationIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    out, done = _run_batch(db, admin, "moderation", body.ids, body.reason,
                           lambda i, b: _apply_moderation(db, admin, i, body.action, body.reason, b), {"action": body.action})
    business_ids = {db.get(Review, i).business_id for i in done}
    for bid in business_ids:
        intelligence.recompute_tier(db, bid)
    return out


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
def audit_logs(from_: str | None = Query(None, alias="from"), to: str | None = None, actor: int | None = Query(None, ge=1, le=2**63 - 1),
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


@router.get("/analytics", responses=errors(401, 403, 422))
def platform_analytics(period: int = Query(30, ge=1, le=365, description="Period in days"), admin: User = Depends(admin_only),
                       db: Session = Depends(get_db)):
    return _platform_analytics(period, db)


def _platform_analytics(period: int, db: Session) -> dict:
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


class ReportActionIn(Reasoned):
    action: Literal["uphold", "dismiss"]


@router.get("/reports", response_model=ProfileReportPage, responses=errors(401, 403))
def list_reports(status: Literal["open", "upheld", "dismissed"] | None = "open", params: PageParams = Depends(),
                 admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """FR-12.4: profile reports awaiting action."""
    stmt = select(ProfileReport)
    if status:
        stmt = stmt.where(ProfileReport.status == status)
    return paginate(db, stmt.order_by(ProfileReport.created_at.asc(), ProfileReport.id.asc()), params, report_out)


@router.patch("/reports/{report_id}", response_model=ProfileReportOut, responses=errors(401, 403, 404, 409, 422))
def resolve_report(report_id: int, body: ReportActionIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """FR-12.4 / BR-12: resolve a profile report; a reason is mandatory and the action is audited."""
    r = db.get(ProfileReport, report_id)
    if not r:
        raise not_found("Report")
    if r.status != "open":
        raise AppError(409, "already_resolved", "This report has already been resolved")
    r.status = "upheld" if body.action == "uphold" else "dismissed"
    r.resolved_by, r.resolution_reason, r.resolved_at = admin.id, body.reason, utcnow()
    db.add(ModerationRecord(target_type="profile_report", target_id=r.id, action=body.action, reason=body.reason, actor_id=admin.id))
    audit(db, admin.id, f"admin.report_{r.status}", "profile_report", r.id,
          {"reason": body.reason, "target_type": r.target_type, "target_id": r.target_id})
    if r.reporter_id:
        notify(db, r.reporter_id, "report", f"Your profile report was {r.status}", body.reason, None)
    db.commit()
    return report_out(r)


def _aware(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _bucket_start(d: datetime, bucket: str) -> date:
    day = _aware(d).astimezone(timezone.utc).date()
    return day - timedelta(days=day.weekday()) if bucket == "week" else day


@router.get("/analytics/timeseries", response_model=TimeSeriesOut, responses=errors(401, 403, 422))
def analytics_timeseries(period: int = Query(30, ge=1, le=365, description="Period in days"),
                         bucket: Literal["day", "week"] = "day", admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """FR-12.5: per-day / per-week counts computed from stored records only. Empty buckets are reported as 0."""
    end = utcnow()
    start_day = (end - timedelta(days=period - 1)).date()
    start = datetime(start_day.year, start_day.month, start_day.day, tzinfo=timezone.utc)
    sources = {
        "registrations": select(User.created_at).where(User.created_at >= start),
        "business_registrations": select(User.created_at).where(User.created_at >= start, User.role == "business"),
        "investor_registrations": select(User.created_at).where(User.created_at >= start, User.role == "investor"),
        "verifications": select(TrustScoreRecord.created_at).where(TrustScoreRecord.created_at >= start, TrustScoreRecord.badge == "verified"),
        "documents_uploaded": select(VerificationDocument.uploaded_at).where(VerificationDocument.uploaded_at >= start),
        "reviews": select(Review.created_at).where(Review.created_at >= start),
        "profile_reports": select(ProfileReport.created_at).where(ProfileReport.created_at >= start),
    }
    keys: list[date] = []
    k = _bucket_start(start, bucket)
    while k <= end.date():
        keys.append(k)
        k += timedelta(days=7 if bucket == "week" else 1)
    series, totals = {}, {}
    for name, stmt in sources.items():
        counts = {key: 0 for key in keys}
        for (ts,) in db.execute(stmt).all():
            if ts is None:
                continue
            b = _bucket_start(ts, bucket)
            if b in counts:
                counts[b] += 1
        series[name] = [{"period_start": key.isoformat(), "count": c} for key, c in counts.items()]
        totals[name] = sum(counts.values())
    return {"period_days": period, "bucket": bucket, "start": start.isoformat(), "end": end.isoformat(), "series": series, "totals": totals,
            "source": "database records (users, trust_score_records badge=verified, verification_documents, reviews, profile_reports)"}
