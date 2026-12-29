"""Durable, database-backed job queue for OCR verification and report generation.

Design:
- One row per job in ``background_jobs``. Workers claim with a conditional UPDATE
  (``WHERE id=? AND status='queued'``) so two workers can never run the same job.
- Duplicate prevention: while a job waits in the queue its idempotency key is
  ``"{kind}:{business_id}:queued"`` (unique), so at most one *queued* job exists per
  (kind, business). Enqueueing again returns that job. When claimed, the key becomes
  ``"...:run:{id}"`` so a fresh job may be queued while one runs (new uploads are not lost).
  Callers may also pass their own idempotency key; repeating it returns the same job.
- Retries with exponential backoff up to ``max_attempts``; then status ``failed``.
- Timeouts: the handler runs in a thread with its own session. Its commit is guarded by a
  ``before_commit`` hook that checks the job is still ``running`` under the same lock token.
  If the worker gave up on it (timeout) the late commit raises and is rolled back, so a
  timed-out or failed job can never write a Verified badge.
- Stale ``running`` jobs (worker crashed) are reclaimed after timeout + grace.
"""
from __future__ import annotations

import hashlib
import logging
import os
import socket
import threading
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import event, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.jobs.models import ACTIVE_STATUSES, BackgroundJob

logger = logging.getLogger("venturebridge.jobs")

DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_TIMEOUTS = {"verification": 300, "report": 120, "tier_recalc": 60, "analytics_refresh": 60,
                    "rank_all": 300, "maintenance": 300, "analytics_rollup": 60, "ts2_reassess": 120}
BACKOFF_BASE_SECONDS = 10
STALE_GRACE_SECONDS = 30
MAX_ERROR_LEN = 2000


class PermanentJobError(Exception):
    """Raised by a handler when retrying cannot help (e.g. incomplete profile)."""


class JobAborted(Exception):
    """Raised inside a handler session when the job no longer belongs to this attempt."""


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _queued_key(kind: str, business_id: int | None) -> str:
    return f"{kind}:{business_id}:queued"


def worker_id() -> str:
    return f"{socket.gethostname()}:{os.getpid()}:{threading.get_ident()}"


# ---------------------------------------------------------------- enqueue
def enqueue(db: Session, kind: str, business_id: int | None, *, actor_id: int | None = None,
            idempotency_key: str | None = None, max_attempts: int = DEFAULT_MAX_ATTEMPTS,
            timeout_seconds: int | None = None, commit: bool = True) -> BackgroundJob:
    """Create (or return the existing equivalent) job. Safe to call repeatedly."""
    if kind not in DEFAULT_TIMEOUTS:
        raise ValueError(f"unknown job kind {kind!r}")
    if idempotency_key is not None:
        existing = db.scalar(select(BackgroundJob).where(BackgroundJob.idempotency_key == idempotency_key))
        if existing:
            return existing
    queued = db.scalar(select(BackgroundJob).where(BackgroundJob.kind == kind, BackgroundJob.business_id == business_id,
                                                   BackgroundJob.status == "queued").limit(1))
    if queued:
        return queued
    now = utcnow()
    job = BackgroundJob(kind=kind, business_id=business_id, actor_id=actor_id,
                        idempotency_key=idempotency_key or _queued_key(kind, business_id), status="queued", attempts=0,
                        max_attempts=max(1, max_attempts), timeout_seconds=timeout_seconds or DEFAULT_TIMEOUTS[kind],
                        run_after=now, result={}, created_at=now, updated_at=now)
    nested = db.begin_nested()
    try:
        db.add(job)
        db.flush()
        nested.commit()
    except IntegrityError:
        nested.rollback()
        # Lost a race with a concurrent enqueue: return the winner.
        key = idempotency_key or _queued_key(kind, business_id)
        winner = db.scalar(select(BackgroundJob).where(BackgroundJob.idempotency_key == key))
        if winner is None:
            raise
        return winner
    if commit:
        db.commit()
    logger.info("enqueued job id=%s kind=%s business=%s", job.id, kind, business_id)
    return job


def enqueue_verification(db: Session, business_id: int, actor_id: int | None = None, **kw) -> BackgroundJob:
    return enqueue(db, "verification", business_id, actor_id=actor_id, **kw)


def enqueue_report(db: Session, business_id: int, actor_id: int | None = None, **kw) -> BackgroundJob:
    return enqueue(db, "report", business_id, actor_id=actor_id, **kw)


# ---------------------------------------------------------------- handlers
def _handle_verification(db: Session, job: BackgroundJob) -> dict:
    from app.verification import service as verification

    try:
        res = verification.process_verification(db, job.business_id, job.actor_id)
    except ValueError as exc:  # business not found
        raise PermanentJobError(str(exc)) from exc
    from app.trust import service as trust

    trust.schedule(db, job.business_id)
    return {"trust_score": res.get("trust_score"), "badge": res.get("badge"), "tier": res.get("tier")}


def _handle_report(db: Session, job: BackgroundJob) -> dict:
    from app.analytics import report, service as analytics
    from app.database.models import BusinessProfile, FinancialRecord
    from app.storage import service as storage

    b = db.get(BusinessProfile, job.business_id)
    if b is None:
        raise PermanentJobError("business not found")
    recs = db.scalars(select(FinancialRecord).where(FinancialRecord.business_id == b.id).order_by(FinancialRecord.year)).all()
    missing = report.missing_fields(b, recs)
    if missing:
        raise PermanentJobError(f"profile incomplete: {', '.join(missing)}")
    pdf = report.build_pdf(b, recs, analytics.business_analytics(db, b.id), report.peer_benchmark(db, b, recs))
    key = storage.store_bytes(pdf)
    db.commit()  # guarded: aborts if the job timed out meanwhile
    return {"storage_key": key, "size_bytes": len(pdf), "sha256": hashlib.sha256(pdf).hexdigest(),
            "content_type": "application/pdf"}


def _handle_tier_recalc(db: Session, job: BackgroundJob) -> dict:
    from app.ranking import service as ranking

    try:
        res = ranking.recompute_tier(db, job.business_id, reason="retry")
    except ValueError as exc:
        raise PermanentJobError(str(exc)) from exc
    db.commit()
    return {"tier": res["tier"], "score": res["score"]}


def _handle_analytics_refresh(db: Session, job: BackgroundJob) -> dict:
    from app.analytics import service as analytics

    try:
        out = analytics.business_analytics(db, job.business_id)
    except ValueError as exc:
        raise PermanentJobError(str(exc)) from exc
    db.commit()
    return {"status": out.get("status"), "success_prob": out.get("success_prob")}


def _handle_rank_all(db: Session, job: BackgroundJob) -> dict:
    from app.ranking import service as ranking

    res = ranking.recompute_all(db)
    db.commit()
    return res


def _handle_maintenance(db: Session, job: BackgroundJob) -> dict:
    from app.jobs import maintenance

    return maintenance.run(db)


def _handle_rollup(db: Session, job: BackgroundJob) -> dict:
    from app.jobs import maintenance

    return maintenance.rollup(db)


def _handle_ts2(db: Session, job: BackgroundJob) -> dict:
    from app.trust import service as trust

    return trust.reassess(db, job.business_id)


HANDLERS: dict[str, Callable[[Session, BackgroundJob], dict]] = {
    "verification": _handle_verification,
    "report": _handle_report,
    "tier_recalc": _handle_tier_recalc,
    "analytics_refresh": _handle_analytics_refresh,
    "rank_all": _handle_rank_all,
    "maintenance": _handle_maintenance,
    "analytics_rollup": _handle_rollup,
    "ts2_reassess": _handle_ts2,
}


# ---------------------------------------------------------------- claiming / finishing
def reclaim_stale(db: Session) -> int:
    """Running jobs whose worker vanished: count the attempt as failed."""
    now = utcnow()
    n = 0
    for job in db.scalars(select(BackgroundJob).where(BackgroundJob.status == "running")).all():
        started = _aware(job.locked_at) or now
        if started + timedelta(seconds=job.timeout_seconds + STALE_GRACE_SECONDS) < now:
            _record_failure(db, job, job.lock_token, "stale: worker stopped responding (timeout exceeded)", permanent=False)
            n += 1
    return n


def claim_next(db: Session, kinds: tuple[str, ...] | None = None, who: str | None = None) -> BackgroundJob | None:
    now = utcnow()
    stmt = select(BackgroundJob).where(BackgroundJob.status == "queued", BackgroundJob.run_after <= now)
    if kinds:
        stmt = stmt.where(BackgroundJob.kind.in_(kinds))
    for cand in db.scalars(stmt.order_by(BackgroundJob.run_after, BackgroundJob.id).limit(10)).all():
        token = uuid.uuid4().hex
        new_key = cand.idempotency_key
        if new_key == _queued_key(cand.kind, cand.business_id):
            new_key = f"{cand.kind}:{cand.business_id}:run:{cand.id}"
        res = db.execute(update(BackgroundJob).where(BackgroundJob.id == cand.id, BackgroundJob.status == "queued")
                         .values(status="running", lock_token=token, locked_by=(who or worker_id())[:120], locked_at=now,
                                 attempts=BackgroundJob.attempts + 1, idempotency_key=new_key, updated_at=now)
                         .execution_options(synchronize_session=False))
        db.commit()
        if res.rowcount == 1:
            db.refresh(cand)
            return cand
    return None


def _owns(db: Session, job_id: int, token: str | None) -> bool:
    row = db.execute(select(BackgroundJob.status, BackgroundJob.lock_token).where(BackgroundJob.id == job_id)).first()
    return bool(row) and row[0] == "running" and row[1] == token


def _record_success(db: Session, job_id: int, token: str, result: dict) -> bool:
    now = utcnow()
    res = db.execute(update(BackgroundJob).where(BackgroundJob.id == job_id, BackgroundJob.status == "running",
                                                 BackgroundJob.lock_token == token)
                     .values(status="succeeded", result=result, last_error=None, lock_token=None, finished_at=now, updated_at=now)
                     .execution_options(synchronize_session=False))
    db.commit()
    return res.rowcount == 1


def _record_failure(db: Session, job: BackgroundJob, token: str | None, error: str, permanent: bool) -> str:
    """Return the new status. Only acts if the job is still running under ``token``."""
    db.refresh(job)
    if job.status != "running" or job.lock_token != token:
        return job.status
    now = utcnow()
    error = error[:MAX_ERROR_LEN]
    if permanent or job.attempts >= job.max_attempts:
        job.status, job.finished_at = "failed", now
    else:
        qkey = _queued_key(job.kind, job.business_id)
        other = db.scalar(select(BackgroundJob.id).where(BackgroundJob.idempotency_key == qkey))
        if job.idempotency_key.endswith(f":run:{job.id}") and other is not None:
            job.status, job.finished_at = "cancelled", now
            error += f" (retry superseded by queued job {other})"
        else:
            job.status = "queued"
            job.run_after = now + timedelta(seconds=BACKOFF_BASE_SECONDS * 2 ** (job.attempts - 1))
            if job.idempotency_key.endswith(f":run:{job.id}"):
                job.idempotency_key = qkey
    job.last_error, job.lock_token, job.updated_at = error, None, now
    db.commit()
    logger.warning("job id=%s kind=%s attempt=%s -> %s: %s", job.id, job.kind, job.attempts, job.status, error)
    return job.status


# ---------------------------------------------------------------- execution
def _guarded_session(session_factory, job_id: int, token: str) -> Session:
    s = session_factory()
    checker = session_factory()

    @event.listens_for(s, "before_commit")
    def _guard(_session):  # pragma: no branch
        checker.expire_all()
        if not _owns(checker, job_id, token):
            raise JobAborted(f"job {job_id} no longer owned by this attempt; commit refused")

    s.info["vb_checker"] = checker
    return s


def execute(session_factory, job: BackgroundJob, timeout: float | None = None) -> str:
    """Run one claimed job with a timeout. Returns the final status for this attempt."""
    token = job.lock_token
    handler = HANDLERS.get(job.kind)
    db = session_factory()
    try:
        job = db.get(BackgroundJob, job.id)
        if handler is None:
            return _record_failure(db, job, token, f"no handler for kind {job.kind!r}", permanent=True)
        box: dict = {}

        def _run():
            hs = _guarded_session(session_factory, job.id, token)
            try:
                hjob = hs.get(BackgroundJob, job.id)
                box["result"] = handler(hs, hjob) or {}
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc
                try:
                    hs.rollback()
                except Exception:  # noqa: BLE001
                    pass
            finally:
                hs.info["vb_checker"].close()
                hs.close()

        t = threading.Thread(target=_run, name=f"job-{job.id}", daemon=True)
        t.start()
        t.join(timeout if timeout is not None else job.timeout_seconds)
        if t.is_alive():
            # Revoke ownership first: the guarded session can no longer commit.
            return _record_failure(db, job, token, f"timeout after {job.timeout_seconds}s", permanent=False)
        if "error" in box:
            exc = box["error"]
            return _record_failure(db, job, token, f"{type(exc).__name__}: {exc}", permanent=isinstance(exc, PermanentJobError))
        if _record_success(db, job.id, token, box.get("result", {})):
            return "succeeded"
        db.refresh(job)
        return job.status
    finally:
        db.close()


def run_once(session_factory, kinds: tuple[str, ...] | None = None) -> BackgroundJob | None:
    """Reclaim stale jobs, then claim and execute at most one job."""
    db = session_factory()
    try:
        reclaim_stale(db)
        job = claim_next(db, kinds)
    finally:
        db.close()
    if job is None:
        return None
    execute(session_factory, job)
    return job


# ---------------------------------------------------------------- admin helpers
def job_out(j: BackgroundJob, admin: bool = False) -> dict:
    out = {"id": j.id, "kind": j.kind, "business_id": j.business_id, "status": j.status, "attempts": j.attempts,
           "max_attempts": j.max_attempts, "created_at": _aware(j.created_at).isoformat(),
           "started_at": _aware(j.locked_at).isoformat() if j.locked_at else None,
           "updated_at": _aware(j.updated_at).isoformat(),
           "finished_at": _aware(j.finished_at).isoformat() if j.finished_at else None,
           "next_run_at": _aware(j.run_after).isoformat() if j.status == "queued" else None,
           "last_error": j.last_error}
    res = dict(j.result or {})
    res.pop("storage_key", None)  # never expose storage keys
    out["result"] = res
    if admin:
        out.update({"idempotency_key": j.idempotency_key, "locked_by": j.locked_by, "timeout_seconds": j.timeout_seconds})
    return out


def retry_failed(db: Session, job: BackgroundJob) -> BackgroundJob:
    """Admin retry of a failed/cancelled job: enqueue a fresh job (history is kept)."""
    if job.status not in ("failed", "cancelled"):
        raise ValueError("only failed or cancelled jobs can be retried")
    return enqueue(db, job.kind, job.business_id, actor_id=job.actor_id, max_attempts=job.max_attempts,
                   timeout_seconds=job.timeout_seconds)


def active_job(db: Session, kind: str, business_id: int) -> BackgroundJob | None:
    return db.scalar(select(BackgroundJob).where(BackgroundJob.kind == kind, BackgroundJob.business_id == business_id,
                                                 BackgroundJob.status.in_(ACTIVE_STATUSES)).order_by(BackgroundJob.id.desc()).limit(1))
