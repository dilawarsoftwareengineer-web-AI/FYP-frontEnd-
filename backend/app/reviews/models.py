"""Module-owned table for profile reports (FR-12.4 "reviews and profile reports awaiting action").

Defined here (not in app/database/models.py) per the concurrency rule; requested in docs/CONTRACT_REQUESTS.md
so the integrator can add the Alembic migration.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base

REPORT_TARGETS = ("business", "investor")
REPORT_STATUSES = ("open", "upheld", "dismissed")


def _utcnow() -> datetime:
    from datetime import timezone
    return datetime.now(timezone.utc)


class ProfileReport(Base):
    __tablename__ = "profile_reports"
    __table_args__ = (
        CheckConstraint("target_type IN ('business','investor')", name="ck_profile_report_target"),
        CheckConstraint("status IN ('open','upheld','dismissed')", name="ck_profile_report_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reporter_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    target_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True, nullable=False)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    resolution_reason: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
