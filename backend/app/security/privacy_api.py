"""Privacy endpoints (NFR-PR1): account deletion and document removal."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.database.models import AccountDeletionRequest, BusinessProfile, User
from app.database.session import get_db
from app.security import privacy
from app.security.deps import get_current_user, require_role
from app.security.passwords import verify_password

router = APIRouter(tags=["privacy"])


class ConfirmIn(BaseModel):
    password: str = Field(min_length=1, max_length=256)


def _request_out(r: AccountDeletionRequest) -> dict:
    return {"id": r.id, "status": r.status, "requested_at": r.requested_at, "due_by": r.due_by,
            "completed_at": r.completed_at}


@router.post("/api/account/deletion", status_code=202)
def request_deletion(body: ConfirmIn, response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.password, user.password_hash):
        raise AppError(400, "invalid_password", "Password is incorrect")
    req = privacy.request_account_deletion(db, user)
    # Complete immediately; the scheduled purge command retries anything left pending.
    privacy.process_deletion_requests(db)
    db.refresh(req)
    response.delete_cookie(settings.session_cookie_name, path="/")
    return _request_out(req)


@router.post("/api/account/documents/purge")
def purge_documents(body: ConfirmIn, user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    if not verify_password(body.password, user.password_hash):
        raise AppError(400, "invalid_password", "Password is incorrect")
    business = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if business is None:
        raise AppError(404, "not_found", "Business profile not found")
    return privacy.purge_business_documents(db, business, user.id)


@router.get("/api/admin/privacy/deletion-requests")
def list_requests(_: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    rows = db.scalars(select(AccountDeletionRequest).order_by(AccountDeletionRequest.requested_at.desc()).limit(200)).all()
    return {"items": [_request_out(r) | {"user_id": r.user_id, "role": r.role, "summary": r.summary} for r in rows]}
