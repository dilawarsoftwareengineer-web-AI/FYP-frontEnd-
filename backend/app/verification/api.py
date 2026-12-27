"""Verification endpoints: API-12 POST /api/documents, API-13 GET /api/verification/status."""
from __future__ import annotations

import hashlib
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.database.models import BusinessProfile, DocumentEvent, User, VerificationDocument
from app.database.session import SessionLocal, get_db
from app.security.deps import require_role
from app.storage import service as storage
from app.verification import documents, engine, service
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
    from app.core.audit import audit
    audit(db, user.id, "verification.document_uploaded", "verification_document", None, {"doc_type": doc_type, "size": len(data)})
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
        from app.core.audit import audit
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
    from app.core.audit import audit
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
