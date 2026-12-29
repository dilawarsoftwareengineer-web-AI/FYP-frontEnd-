"""Verification endpoints: API-12 POST /api/documents, API-13 GET /api/verification/status."""
from __future__ import annotations

import hashlib
import logging
from datetime import date
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile
from pydantic import ConfigDict, BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.trust import service as trust
from app.core.audit import audit
from app.core.config import settings
from app.core.errors import AppError
from app.database.models import BusinessProfile, DocumentEvent, User, VerificationDocument, WarningEntry
from app.database.session import SessionLocal, get_db
from app.notifications.service import notify
from app.security.deps import get_current_user, require_role
from app.storage import service as storage
from app.verification import checks, documents, engine, review, service
from app.verification.files import save_bytes

logger = logging.getLogger("venturebridge.verification")
router = APIRouter(prefix="/api", tags=["verification"])
session_factory = SessionLocal  # overridable in tests


def own_business(db: Session, user: User) -> BusinessProfile:
    b = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if b is None:
        raise AppError(409, "profile_required", "Create your business profile before uploading verification documents")
    return b


def _run_background(business_id: int, actor_id: int) -> None:
    db = session_factory()
    try:
        service.process_verification(db, business_id, actor_id)
    except Exception:  # noqa: BLE001
        logger.exception("background verification failed for business %s", business_id)
        db.rollback()
    finally:
        db.close()


@router.post("/documents", status_code=202, summary="Upload a verification document (API-12, FR-4.1)")
async def upload_document(background: BackgroundTasks, doc_type: str = Form(...), file: UploadFile = File(...),
                          user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    business = own_business(db, user)
    max_bytes = int(getattr(settings, "max_upload_mb", 10)) * 1024 * 1024
    data = await file.read(max_bytes + 1)
    try:
        mime = engine.validate_upload(data, file.content_type, doc_type, max_bytes)
    except engine.UploadRejected as exc:
        raise AppError(exc.status, exc.code, exc.message) from exc
    doc = VerificationDocument(
        business_id=business.id, doc_type=doc_type, original_filename=(file.filename or "document")[:255],
        storage_key=save_bytes(data, "doc"), content_type=mime, size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(), status="uploaded")
    db.add(doc)
    db.flush()
    service.add_event(db, doc, "uploaded", None, user.id)
    if business.badge != "verified":
        business.badge = "pending"  # FR-4.6: awaiting results
    audit(db, user.id, "verification.document_uploaded", "verification_document", None, {"doc_type": doc_type, "size": len(data)})
    # Saved with the document, so an accepted upload always has its alert and a retried job cannot repeat it.
    for admin_id in db.scalars(select(User.id).where(User.role == "admin", User.is_active.is_(True))):
        notify(db, admin_id, "verification", "A document is waiting for review",
               f"{business.name} submitted: {documents.LABELS[doc_type]}.",
               f"/dashboard/admin/verification?business={business.id}")
    db.commit()
    from app.verification.dispatch import dispatch
    queued = dispatch("verification", db, business.id, user.id,
                      fallback=lambda: background.add_task(_run_background, business.id, user.id))
    logger.info("verification for business %s dispatched (%s)", business.id, queued["mode"])
    return {"document_id": doc.id, "doc_type": doc_type, "status": doc.status, "processing": queued["mode"],
            "job_id": queued.get("job_id")}


@router.get("/verification/status", summary="Trust Score, badge and document status (API-13)")
def verification_status(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    b = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if b is None:
        return {"trust_score": None, "badge": "not_verified", "tier": None, "documents": [], "missing": list(engine.DOC_TYPES),
                "sections": [], "ocr_engines": engine.ocr_engines()}
    return service.status(db, b)


@router.post("/verification/recompute", summary="Re-run verification on the latest documents")
def recompute(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    b = own_business(db, user)
    return service.process_verification(db, b.id, user.id)


class VerificationDetailsIn(BaseModel):
    ntn_number: str | None = Field(default=None, max_length=16)
    business_address: str | None = Field(default=None, max_length=300)
    income_tax_exception: str | None = Field(default=None, max_length=500)

    @field_validator("ntn_number", "business_address", "income_tax_exception")
    @classmethod
    def _blank_is_none(cls, v):
        return (v or "").strip() or None

    @field_validator("ntn_number")
    @classmethod
    def _ntn(cls, v):
        if v and not engine.rule_ok("ntn", v):
            raise ValueError("NTN must be 7 digits, optionally followed by a check digit (1234567-8)")
        return v


@router.put("/verification/details", summary="NTN, business address and tax-return exception")
def save_details(body: VerificationDetailsIn, background: BackgroundTasks,
                 user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    business = own_business(db, user)
    changed = [f for f in body.model_fields_set if getattr(business, f) != getattr(body, f)]
    for f in changed:
        setattr(business, f, getattr(body, f))
    if changed:
            audit(db, user.id, "verification.details_updated", "business_profile", business.id, {"changed_fields": sorted(changed)})
    db.commit()
    has_docs = bool(service.latest_documents(db, business.id))
    if has_docs and {"ntn_number", "business_address"} & set(changed):
        from app.verification.dispatch import dispatch
        dispatch("verification", db, business.id, user.id,
                 fallback=lambda: background.add_task(_run_background, business.id, user.id))
    return service.status(db, business)


def _own_document(db: Session, user: User, document_id: int) -> VerificationDocument:
    business = own_business(db, user)
    doc = db.get(VerificationDocument, document_id)
    if doc is None or doc.business_id != business.id or doc.removed_at is not None:
        raise AppError(404, "not_found", "Document not found")
    return doc


@router.get("/documents/{document_id}/file", summary="Preview one of my own documents")
def preview_document(document_id: int, user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    doc = _own_document(db, user, document_id)
    return Response(content=storage.read_bytes(doc.storage_key), media_type=doc.content_type, headers={
        "Content-Disposition": f'inline; filename="document-{doc.id}"', "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff"})


@router.delete("/documents/{document_id}", status_code=204, summary="Withdraw a supporting document")
def remove_document(document_id: int, background: BackgroundTasks, user: User = Depends(require_role("business")),
                    db: Session = Depends(get_db)):
    from datetime import datetime, timezone

    doc = _own_document(db, user, document_id)
    result = service.latest_results(db, [doc.id]).get(doc.id)
    flagged = any(f.get("flag") for f in ((getattr(result, "findings", None) or {}).get("items") or []))
    if doc.doc_type not in documents.SUPPORTING_TYPES or doc.review_status is not None or flagged:
        raise AppError(409, "not_removable", "This document cannot be removed. Upload a replacement instead.")
    for d in db.scalars(select(VerificationDocument).where(VerificationDocument.business_id == doc.business_id,
                                                           VerificationDocument.doc_type == doc.doc_type,
                                                           VerificationDocument.removed_at.is_(None))):
        d.removed_at = datetime.now(timezone.utc)  # kept for the audit trail; older copies must not resurface
        service.add_event(db, d, "removed", None, user.id)
    audit(db, user.id, "verification.document_removed", "verification_document", doc.id, {"doc_type": doc.doc_type})
    db.commit()


@router.get("/verification/history", summary="Verification history of my documents")
def history(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    business = own_business(db, user)
    rows = db.execute(select(DocumentEvent, VerificationDocument.doc_type, VerificationDocument.original_filename)
                      .join(VerificationDocument, VerificationDocument.id == DocumentEvent.document_id)
                      .where(DocumentEvent.business_id == business.id)
                      .order_by(DocumentEvent.id.desc()).limit(100)).all()
    return {"items": [{"id": e.id, "document_id": e.document_id, "doc_type": t, "filename": n, "status": e.status,
                       "reason": e.reason, "created_at": e.created_at} for e, t, n in rows]}


# ---------------------------------------------------------------- checks, appeal and labels
class DeclarationsIn(BaseModel):
    former_names: list[str] = Field(default_factory=list, max_length=10)
    directors: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("former_names", "directors")
    @classmethod
    def _clean(cls, values):
        cleaned = [v.strip() for v in values if v.strip()]
        if any(len(v) > 200 for v in cleaned):
            raise ValueError("Each name must be at most 200 characters")
        return cleaned


class AppealIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    statement: str = Field(min_length=20, max_length=2000)


class ManualCheckIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: str = Field(max_length=20)
    source_url: str = Field(default="", max_length=300)
    registration_number: str | None = Field(default=None, max_length=64)
    list_date: date | None = None
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("list_date")
    @classmethod
    def _not_future(cls, v: date | None) -> date | None:
        if v is not None and v > date.today():
            raise ValueError("The list date cannot be in the future")
        return v


class ReasonIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str = Field(min_length=5, max_length=2000)


class CorrectionIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    field: str = Field(max_length=32)
    value: str = Field(min_length=1, max_length=300)


class AppealDecisionIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: Literal["granted", "upheld"]
    response: str = Field(min_length=5, max_length=2000)


class ComplaintIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    note: str = Field(min_length=10, max_length=2000)


admin_only = require_role("admin")


def _rerun(background: BackgroundTasks, db: Session, business_id: int, actor_id: int) -> None:
    """Recompute the badge after a change; only businesses with documents have something to recompute."""
    if service.latest_documents(db, business_id):
        from app.verification.dispatch import dispatch
        dispatch("verification", db, business_id, actor_id,
                 fallback=lambda: background.add_task(_run_background, business_id, actor_id))


@router.get("/verification/review", summary="What I need to fix, decisions, labels and appeal")
def my_review(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    return review.business_view(db, own_business(db, user))


@router.put("/verification/declarations", summary="Former names and directors, used for warning-list screening")
def save_declarations(body: DeclarationsIn, background: BackgroundTasks, user: User = Depends(require_role("business")),
                      db: Session = Depends(get_db)):
    business = own_business(db, user)
    review.set_declarations(db, business, body.former_names, body.directors, user.id)
    db.commit()
    _rerun(background, db, business.id, user.id)
    return review.business_view(db, business)


@router.post("/verification/appeal", status_code=201, summary="Appeal a rejection once, after uploading new evidence")
def submit_appeal(body: AppealIn, user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    business = own_business(db, user)
    review.appeal(db, business, body.statement.strip(), user.id)
    db.commit()
    trust.schedule(db, business.id)
    return review.business_view(db, business)


@router.get("/businesses/{business_id}/verification-summary", summary="Badge, check names and dates (no documents or numbers)")
def summary(business_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    business = review.business_or_404(db, business_id)
    if user.role == "business" and business.user_id != user.id:
        raise AppError(403, "forbidden", "You can only view your own business's verification")
    return {"business_id": business.id, "badge": business.badge, **checks.labels(db, business)}


@router.get("/admin/verifications/{business_id}/checks", summary="All checks, history, decisions and corrections")
def admin_checks(business_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    view = review.review_view(db, review.business_or_404(db, business_id))
    db.commit()
    return view


@router.post("/admin/verifications/{business_id}/checks/{code}", summary="Record what a reviewer found on SECP or FBR")
def admin_manual_check(business_id: int, code: str, body: ManualCheckIn, background: BackgroundTasks,
                       admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    business = review.business_or_404(db, business_id)
    row = review.record_manual(db, business, code, body.status, body.source_url.strip(), body.note,
                               body.registration_number, body.list_date, admin.id)
    db.commit()
    _rerun(background, db, business.id, admin.id)
    return review.check_out(row)


@router.post("/admin/verifications/{business_id}/checks/{check_id}/override", summary="Override a flag, with a reason")
def admin_override_flag(business_id: int, check_id: int, body: ReasonIn, background: BackgroundTasks,
                        admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    business = review.business_or_404(db, business_id)
    row = review.override(db, business, check_id, body.reason.strip(), admin.id)
    db.commit()
    _rerun(background, db, business.id, admin.id)
    return review.check_out(row)


@router.post("/admin/documents/{document_id}/corrections", status_code=201, summary="Correct an extracted value")
def admin_correct(document_id: int, body: CorrectionIn, background: BackgroundTasks, admin: User = Depends(admin_only),
                  db: Session = Depends(get_db)):
    row = review.correct(db, document_id, body.field, body.value.strip(), admin.id)
    db.commit()
    _rerun(background, db, row.business_id, admin.id)
    return {"field": row.field, "original": row.original, "corrected": row.corrected}


@router.post("/admin/verifications/{business_id}/appeal", summary="Decide an open appeal")
def admin_appeal(business_id: int, body: AppealDecisionIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    business = review.business_or_404(db, business_id)
    review.decide_appeal(db, business, body.status, body.response.strip(), admin.id)
    db.commit()
    trust.schedule(db, business.id)
    return review.appeal_state(db, business)


@router.post("/admin/verifications/{business_id}/complaint", status_code=201,
             summary="Record a complaint that has been confirmed as fraud")
def admin_complaint(business_id: int, body: ComplaintIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    business = review.business_or_404(db, business_id)
    review.add_decision(db, business.id, "complaint", "complaint_confirmed", body.note.strip(), admin.id)
    audit(db, admin.id, "admin.complaint_confirmed", "business_profile", business.id, {})
    db.commit()
    return {"business_id": business.id, "outcome": "confirmed_fraud"}


@router.get("/admin/warning-lists", summary="Imported warning lists")
def warning_lists(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    rows = db.execute(select(WarningEntry.list_type, WarningEntry.list_date, WarningEntry.source_url, func.count())
                      .group_by(WarningEntry.list_type, WarningEntry.list_date, WarningEntry.source_url)
                      .order_by(WarningEntry.list_date.desc())).all()
    return {"items": [{"list_type": t, "list_date": d, "source_url": u, "entries": n} for t, d, u, n in rows],
            "columns": list(review.LIST_COLUMNS), "threshold": checks.threshold()}


@router.post("/admin/warning-lists", status_code=201, summary="Import a warning list CSV and screen every business")
def import_warning_list(background: BackgroundTasks, file: UploadFile = File(...), admin: User = Depends(admin_only),
                        db: Session = Depends(get_db)):
    data = file.file.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        raise AppError(413, "payload_too_large", "The list must be at most 2 MB")
    result = review.import_warning_csv(db, data, admin.id)
    db.commit()
    for business_id in result["businesses_flagged"]:
        _rerun(background, db, business_id, admin.id)
    return result
