"""Job status / admin visibility endpoints. Router to be registered by the integrator."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.errors import AppError, not_found
from app.database.models import BusinessProfile, User
from app.database.session import get_db
from app.jobs import service
from app.jobs.models import JOB_KINDS, JOB_STATUSES, BackgroundJob
from app.security.deps import require_role

router = APIRouter(prefix="/api", tags=["jobs"])


def _own_job(db: Session, job_id: int, user: User) -> BackgroundJob:
    job = db.get(BackgroundJob, job_id)
    if job is None:
        raise not_found("Job")
    if user.role != "admin":
        bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
        if not bp or job.business_id != bp.id:
            raise not_found("Job")
    return job


@router.post("/businesses/me/fundability-report/jobs", status_code=202, summary="Queue fundability report generation")
def queue_report(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if bp is None:
        raise AppError(409, "incomplete_profile", "Create your business profile first", {"missing": ["profile"]})
    return service.job_out(service.enqueue_report(db, bp.id, user.id))


@router.get("/jobs/{job_id}", summary="Status of a background job (owner business or admin)")
def job_status(job_id: int, user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    return service.job_out(_own_job(db, job_id, user), admin=user.role == "admin")


@router.get("/jobs/{job_id}/report", summary="Download the PDF produced by a succeeded report job",
            response_class=Response, responses={200: {"content": {"application/pdf": {}}}})
def job_report(job_id: int, user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    job = _own_job(db, job_id, user)
    if job.kind != "report":
        raise not_found("Report")
    if job.status != "succeeded" or not (job.result or {}).get("storage_key"):
        raise AppError(409, "job_not_ready", "Report is not available", {"status": job.status})
    from app.storage import service as storage
    pdf = storage.read_bytes(job.result["storage_key"])
    return Response(pdf, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="fundability-report-{job.business_id}.pdf"', "Cache-Control": "no-store"})


@router.get("/admin/jobs", summary="Background jobs (failed-job visibility for admins)")
def admin_jobs(status: str | None = Query(None), kind: str | None = Query(None), limit: int = Query(50, ge=1, le=200),
               offset: int = Query(0, ge=0), user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if status and status not in JOB_STATUSES:
        raise AppError(422, "validation_error", f"status must be one of {', '.join(JOB_STATUSES)}")
    if kind and kind not in JOB_KINDS:
        raise AppError(422, "validation_error", f"kind must be one of {', '.join(JOB_KINDS)}")
    stmt = select(BackgroundJob)
    if status:
        stmt = stmt.where(BackgroundJob.status == status)
    if kind:
        stmt = stmt.where(BackgroundJob.kind == kind)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(BackgroundJob.id.desc()).offset(offset).limit(limit)).all()
    counts = dict(db.execute(select(BackgroundJob.status, func.count()).group_by(BackgroundJob.status)).all())
    return {"items": [service.job_out(j, admin=True) for j in rows], "total": total,
            "counts": {s: counts.get(s, 0) for s in JOB_STATUSES}}


@router.post("/admin/jobs/{job_id}/retry", status_code=202, summary="Re-queue a failed or cancelled job")
def admin_retry(job_id: int, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    job = db.get(BackgroundJob, job_id)
    if job is None:
        raise not_found("Job")
    try:
        new = service.retry_failed(db, job)
    except ValueError as exc:
        raise AppError(409, "not_retryable", str(exc)) from exc
    audit(db, user.id, "job.retried", "background_job", job.id, {"new_job_id": new.id})
    db.commit()
    return service.job_out(new, admin=True)
