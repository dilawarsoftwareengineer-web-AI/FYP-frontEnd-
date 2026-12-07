"""Privacy deletion and data retention (NFR-PR1, SDS 4.4 / 4.6, SEC-6, R-6).

Rules implemented:
- Account deletion request: the account is deactivated immediately (all sessions
  invalidated) and a request row records a deadline of DELETION_GRACE_DAYS (<= 30).
  `process_deletion_requests` (run by `scripts/purge_data.py` on a schedule, and
  synchronously after each request) removes encrypted document files, OCR text,
  generated reports and the user row; database FKs cascade to profile, financials,
  versions, messages, ratings, reviews, notifications.
- Business users may remove their verification documents/OCR text at any time
  (`purge_business_documents`); the verification badge is reset because its
  evidence no longer exists.
- Audit logs are kept (actor id set NULL by FK) for >= 12 months; PostgreSQL audit
  rows older than AUDIT_LOG_RETENTION_DAYS are purged by the scheduled command.
- Orphan encrypted files (no DB reference, older than a safety window) are swept.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.config import settings
from app.database import mongo
from app.database.models import (AccountDeletionRequest, AuditLog, BusinessProfile, User, VerificationDocument,
                                 VerificationResult)
from app.storage import service as storage

logger = logging.getLogger("venturebridge.privacy")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is None:  # SQLite returns naive datetimes
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _job_model():
    try:
        from app.jobs.models import BackgroundJob
        return BackgroundJob
    except Exception:  # noqa: BLE001 - jobs module optional
        return None


def _business_storage_keys(db: Session, business_id: int) -> list[str]:
    keys: list[str] = []
    for doc in db.scalars(select(VerificationDocument).where(VerificationDocument.business_id == business_id)):
        keys.append(doc.storage_key)
        if doc.ocr_text_ref:
            keys.append(doc.ocr_text_ref)
    job = _job_model()
    if job is not None:
        for j in db.scalars(select(job).where(job.business_id == business_id)):
            k = (j.result or {}).get("storage_key")
            if k:
                keys.append(k)
    return keys


def _delete_files(keys: list[str]) -> int:
    n = 0
    for k in keys:
        try:
            path = storage._path(k)  # validates key format
            if path.exists():
                storage.delete(k)
                n += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("could not delete stored file (%s)", exc.__class__.__name__)
    return n


def purge_business_documents(db: Session, business: BusinessProfile, actor_id: int | None) -> dict:
    """Delete all verification documents, OCR text and generated reports for a business."""
    keys = _business_storage_keys(db, business.id)
    files = _delete_files(keys)
    results = db.execute(delete(VerificationResult).where(VerificationResult.business_id == business.id)).rowcount
    docs = db.execute(delete(VerificationDocument).where(VerificationDocument.business_id == business.id)).rowcount
    job = _job_model()
    if job is not None:
        for j in db.scalars(select(job).where(job.business_id == business.id)):
            if (j.result or {}).get("storage_key"):
                j.result = {k: v for k, v in j.result.items() if k != "storage_key"} | {"purged": True}
    business.badge = "not_verified"
    business.trust_score = None
    summary = {"documents": docs or 0, "results": results or 0, "files": files}
    audit(db, actor_id, "privacy.documents_purged", "business", business.id, summary)
    db.commit()
    return summary


def request_account_deletion(db: Session, user: User) -> AccountDeletionRequest:
    existing = db.scalar(select(AccountDeletionRequest).where(AccountDeletionRequest.user_id == user.id,
                                                              AccountDeletionRequest.status == "pending"))
    if existing:
        return existing
    now = _now()
    req = AccountDeletionRequest(user_id=user.id, role=user.role, status="pending", requested_at=now,
                                 due_by=now + timedelta(days=settings.deletion_grace_days), summary={})
    user.is_active = False
    user.token_version += 1
    db.add(req)
    audit(db, user.id, "privacy.deletion_requested", "user", user.id, {"due_by": req.due_by.isoformat()})
    db.commit()
    return req


def _purge_user(db: Session, req: AccountDeletionRequest) -> dict:
    user = db.get(User, req.user_id)
    summary: dict = {"user_found": user is not None, "files": 0}
    if user is not None:
        business = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
        if business is not None:
            summary["files"] = _delete_files(_business_storage_keys(db, business.id))
        # Core DELETE so the database's ON DELETE CASCADE / SET NULL rules apply.
        db.execute(delete(User).where(User.id == user.id))
    summary["analytics_events"] = mongo.delete_user_events(req.user_id)
    req.status = "completed"
    req.completed_at = _now()
    req.summary = summary
    audit(db, None, "privacy.account_deleted", "account_deletion_request", req.id,
          {"files": summary["files"], "on_time": _aware(req.completed_at) <= _aware(req.due_by)})
    db.commit()
    return summary


def process_deletion_requests(db: Session) -> dict:
    """Complete every pending deletion request. Returns counts, including overdue ones."""
    pending = db.scalars(select(AccountDeletionRequest).where(AccountDeletionRequest.status == "pending")
                         .order_by(AccountDeletionRequest.due_by)).all()
    done = overdue = failed = 0
    now = _now()
    for req in pending:
        if _aware(req.due_by) < now:
            overdue += 1
        try:
            _purge_user(db, req)
            done += 1
        except Exception:  # noqa: BLE001
            db.rollback()
            failed += 1
            logger.exception("deletion request %s failed", req.id)
    return {"pending": len(pending), "completed": done, "overdue_at_start": overdue, "failed": failed}


def purge_old_audit_logs(db: Session) -> int:
    cutoff = _now() - timedelta(days=settings.audit_log_retention_days)
    n = db.execute(delete(AuditLog).where(AuditLog.created_at < cutoff)).rowcount or 0
    db.commit()
    return n


def sweep_orphan_files(db: Session, min_age_hours: int = 24) -> int:
    """Delete encrypted files that no DB row references (e.g. upload aborted mid-transaction)."""
    root = Path(settings.storage_dir).resolve()
    if not root.exists():
        return 0
    referenced: set[str] = set()
    for key, ocr in db.execute(select(VerificationDocument.storage_key, VerificationDocument.ocr_text_ref)):
        referenced.add(key)
        if ocr:
            referenced.add(ocr)
    job = _job_model()
    if job is not None:
        for (result,) in db.execute(select(job.result)):
            if result and result.get("storage_key"):
                referenced.add(result["storage_key"])
    cutoff = _now().timestamp() - min_age_hours * 3600
    n = 0
    for f in root.glob("*.bin"):
        if f.stem not in referenced and f.stat().st_mtime < cutoff:
            f.unlink()
            n += 1
    return n


def run_retention(db: Session, sweep_min_age_hours: int = 24) -> dict:
    return {"deletion_requests": process_deletion_requests(db),
            "audit_logs_purged": purge_old_audit_logs(db),
            "orphan_files_removed": sweep_orphan_files(db, sweep_min_age_hours)}
