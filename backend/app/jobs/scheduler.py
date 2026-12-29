"""Periodic jobs and worker heartbeats.

A periodic job is enqueued with the idempotency key "<kind>:<time slot>", so it is
created at most once per slot however many workers are running or restarting.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.jobs import service
from app.jobs.models import WorkerHeartbeat

logger = logging.getLogger("venturebridge.jobs")

SCHEDULE = {"rank_all": 24 * 3600, "maintenance": 24 * 3600, "analytics_rollup": 3600}  # kind -> seconds
TICK_SECONDS = 60.0
HEARTBEAT_SECONDS = 10.0
STALE_AFTER_SECONDS = 45.0


def _due() -> dict[str, int]:
    """SCHEDULE, plus the daily TS-2 sweep (expired checks and exemptions) while the preview is on."""
    from app.trust import service as trust

    return {**SCHEDULE, "ts2_reassess": 24 * 3600} if trust.enabled() else SCHEDULE


def enqueue_due(session_factory, now: float | None = None) -> list[int]:
    now = time.time() if now is None else now
    db: Session = session_factory()
    try:
        ids = []
        for kind, every in _due().items():
            job = service.enqueue(db, kind, None, idempotency_key=f"{kind}:slot:{int(now // every)}")
            ids.append(job.id)
        return ids
    finally:
        db.close()


def heartbeat(session_factory, mode: str, processed: int) -> None:
    db: Session = session_factory()
    try:
        now = datetime.now(timezone.utc)
        wid = service.socket.gethostname() + ":" + str(service.os.getpid())
        row = db.get(WorkerHeartbeat, wid)
        if row is None:
            db.execute(delete(WorkerHeartbeat).where(WorkerHeartbeat.last_seen_at < now - timedelta(days=1)))
            db.add(WorkerHeartbeat(worker_id=wid[:120], mode=mode, started_at=now, last_seen_at=now, processed=processed))
        else:
            row.last_seen_at, row.processed, row.mode = now, processed, mode
        db.commit()
    finally:
        db.close()


def workers(db: Session) -> list[dict]:
    now = datetime.now(timezone.utc)
    out = []
    for w in db.scalars(select(WorkerHeartbeat).order_by(WorkerHeartbeat.last_seen_at.desc()).limit(10)).all():
        seen = service._aware(w.last_seen_at)
        out.append({"worker_id": w.worker_id, "mode": w.mode, "started_at": service._aware(w.started_at).isoformat(),
                    "last_seen_at": seen.isoformat(), "processed": w.processed,
                    "alive": (now - seen).total_seconds() <= STALE_AFTER_SECONDS})
    return out
