"""Handlers for the scheduled maintenance and daily aggregation jobs."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.database.models import (BusinessProfile, FraudAlert, PasswordResetToken, User, VerificationDocument)
from app.jobs.models import BackgroundJob, PlatformSnapshot

logger = logging.getLogger("venturebridge.jobs")

KEEP_FINISHED_JOBS_DAYS = 30


def run(db: Session) -> dict:
    """Data retention (NFR-PR1), expired reset tokens, old job rows and a model health check."""
    from app.analytics import predictor
    from app.security import privacy

    retention = privacy.run_retention(db)
    now = datetime.now(timezone.utc)
    tokens = db.execute(delete(PasswordResetToken).where(PasswordResetToken.expires_at < now - timedelta(days=1))).rowcount
    # report jobs are kept: they hold the only reference to the generated PDF
    jobs = db.execute(delete(BackgroundJob).where(
        BackgroundJob.status.in_(("succeeded", "cancelled")), BackgroundJob.kind != "report",
        BackgroundJob.finished_at < now - timedelta(days=KEEP_FINISHED_JOBS_DAYS))).rowcount
    db.commit()
    model, meta = predictor.load()
    if model is None:
        logger.warning("funding model unavailable: %s", meta.get("reason"))
    return {"retention": retention, "expired_tokens_deleted": tokens, "old_jobs_deleted": jobs,
            "model_available": model is not None}


def rollup(db: Session) -> dict:
    def grouped(column):
        return {str(k): v for k, v in db.execute(select(column, func.count()).group_by(column)).all()}

    metrics = {"users_by_role": grouped(User.role), "businesses_by_badge": grouped(BusinessProfile.badge),
               "businesses_by_tier": grouped(BusinessProfile.tier), "documents_by_status": grouped(VerificationDocument.status),
               "fraud_alerts_by_status": grouped(FraudAlert.status)}
    now = datetime.now(timezone.utc)
    day = now.date().isoformat()
    row = db.get(PlatformSnapshot, day)
    if row is None:
        db.add(PlatformSnapshot(day=day, metrics=metrics, computed_at=now))
    else:
        row.metrics, row.computed_at = metrics, now
    db.commit()
    return {"day": day}
