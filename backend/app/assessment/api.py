"""V3 experimental assessment (owner or admin only)."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.analytics.api import visible_business
from app.assessment import service
from app.core.config import settings
from app.core.errors import AppError
from app.core.ratelimit import limiter
from app.database.models import User
from app.database.session import get_db
from app.security.deps import require_role

router = APIRouter(prefix="/api", tags=["assessment-v3"])
UPLOADS_PER_MINUTE = 6


@router.get("/businesses/{business_id}/v3-assessment", summary="Current experimental V3 assessment (owner or admin)")
def get_assessment(business_id: int, user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    return service.assess(db, visible_business(db, business_id, user).id)


@router.post("/businesses/{business_id}/v3-assessment", summary="Read a financial statement PDF and reassess")
def post_statement(business_id: int, fiscal_year: int = Form(...), file: UploadFile = File(...),
                   user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    business = visible_business(db, business_id, user)
    if not 2000 <= fiscal_year <= date.today().year + 1:
        raise AppError(400, "invalid_year", "Enter the financial year the statement ends in")
    if not limiter.hit(f"v3-upload:{user.id}", UPLOADS_PER_MINUTE, 60):
        raise AppError(429, "rate_limited", "Too many uploads; wait a minute and try again")
    max_bytes = int(settings.max_upload_mb) * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if not data:
        raise AppError(400, "empty_file", "The uploaded file is empty")
    if len(data) > max_bytes:
        raise AppError(413, "payload_too_large", f"File exceeds the {settings.max_upload_mb} MB limit")
    if not data.startswith(b"%PDF"):
        raise AppError(415, "unsupported_media_type", "Only PDF statements can be read")
    statement = service.read_statement(data, file.filename or "statement.pdf", fiscal_year, business.name)
    return service.assess(db, business.id, statement)


@router.get("/businesses/{business_id}/v3-assessments", summary="V3 assessment history (owner or admin)")
def get_history(business_id: int, user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    business = visible_business(db, business_id, user)
    return {"business_id": business.id, "items": service.history(db, business.id)}
