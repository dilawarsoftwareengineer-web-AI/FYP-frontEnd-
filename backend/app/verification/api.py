"""Verification endpoints: API-12 POST /api/documents, API-13 GET /api/verification/status."""
from __future__ import annotations

import hashlib
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.database.models import BusinessProfile, User, VerificationDocument
from app.database.session import SessionLocal, get_db
from app.security.deps import require_role
from app.verification import engine, service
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
                "ocr_engines": engine.ocr_engines()}
    return service.status(db, b)


@router.post("/verification/recompute", summary="Re-run verification on the latest documents")
def recompute(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    b = own_business(db, user)
    return service.process_verification(db, b.id, user.id)
