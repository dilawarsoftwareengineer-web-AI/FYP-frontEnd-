"""TS-2 preview storage (migration 0016). Additive: no existing table or value changes."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models import utcnow
from app.database.session import Base

LEGAL_FORMS = ("private_limited", "public_limited", "single_member_company", "llp",
               "association_of_persons", "sole_proprietor", "other")
SECP_FORMS = ("private_limited", "public_limited", "single_member_company", "llp")
TAXPAYER_TYPES = ("company", "aop", "individual")
CHECK_KINDS = ("secp_incorporation", "fbr_identity", "income_tax_atl", "return_acknowledgment")
CHECK_MODES = ("official_portal_review", "official_api", "test_fixture")
CHECK_OUTCOMES = ("confirmed", "mismatch", "ambiguous", "not_found", "unavailable", "requested", "inactive")
EXEMPTION_STATUSES = ("requested", "approved", "rejected")


def _in(col: str, values) -> str:
    return f"{col} IN (" + ",".join(f"'{v}'" for v in values) + ")"


class RegistrationDetails(Base):
    """Legal form and taxpayer details. The registration number and NTN stay on the business profile."""
    __tablename__ = "registration_details"
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), primary_key=True)
    legal_form: Mapped[str | None] = mapped_column(String(32))
    taxpayer_type: Mapped[str | None] = mapped_column(String(16))
    legal_name: Mapped[str | None] = mapped_column(String(200))
    trading_name: Mapped[str | None] = mapped_column(String(200))
    registration_authority: Mapped[str | None] = mapped_column(String(120))
    incorporation_date: Mapped[date | None] = mapped_column(Date)
    registration_in_progress: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class OfficialCheck(Base):
    """One recorded outcome. Append-only; it applies only while `revision` matches the identifiers."""
    __tablename__ = "official_checks"
    __table_args__ = (CheckConstraint(_in("kind", CHECK_KINDS), name="ck_oc_kind"),
                      CheckConstraint(_in("mode", CHECK_MODES), name="ck_oc_mode"),
                      CheckConstraint(_in("outcome", CHECK_OUTCOMES), name="ck_oc_outcome"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    revision: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(200))
    compared: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    observed_at: Mapped[date] = mapped_column(Date, nullable=False)
    expires_at: Mapped[date | None] = mapped_column(Date)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReturnExemption(Base):
    """A business with no filing period yet may ask to be excused from the income tax return."""
    __tablename__ = "return_exemptions"
    __table_args__ = (CheckConstraint(_in("status", EXEMPTION_STATUSES), name="ck_re_status"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="requested", nullable=False)
    basis: Mapped[str] = mapped_column(String(1000), nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(String(1000))
    next_check: Mapped[date | None] = mapped_column(Date)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Ts2Assessment(Base):
    """A preview result, stored when it differs from the one before."""
    __tablename__ = "ts2_assessments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger: Mapped[str] = mapped_column(String(64), nullable=False)
    result: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


ATL_STATUSES = ("staged", "active", "retired")


class AtlSnapshot(Base):
    """One imported release of FBR's income-tax Active Taxpayer List (migration 0018)."""
    __tablename__ = "atl_snapshots"
    __table_args__ = (CheckConstraint(_in("status", ATL_STATUSES), name="ck_atl_status"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    release_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(8), default="staged", nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    parser_version: Mapped[str] = mapped_column(String(32), nullable=False)
    acquisition_note: Mapped[str] = mapped_column(Text, nullable=False)  # where and how the file was obtained
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # rejected rows by reason, conflicts
    imported_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    activated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    provenance_review: Mapped[str | None] = mapped_column(Text)


class AtlEntry(Base):
    """A listed taxpayer. The number itself is not stored, only its keyed digest."""
    __tablename__ = "atl_entries"
    __table_args__ = (Index("ix_atl_lookup", "snapshot_id", "digest"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("atl_snapshots.id", ondelete="CASCADE"), nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str | None] = mapped_column(String(200))
