"""All SQLAlchemy models (SRS data dictionary, section 4.4).

Enumerations are stored as constrained strings for portability between
SQLite (dev/tests) and PostgreSQL (production).
Money values use Numeric(18, 2) in PKR.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, LargeBinary, Numeric,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.verification.crypto import EncryptedString


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


Money = Numeric(18, 2)

ROLES = ("business", "investor", "admin")
BADGES = ("verified", "pending", "not_verified")
TIERS = ("tier_1", "tier_2", "tier_3")
BUSINESS_TYPES = ("startup", "established")
STAGES = ("early", "growth", "established")
DOC_TYPES = ("registration", "tax", "cnic", "income_tax", "bank", "address", "activity", "cnic_back")
DOC_STATUSES = ("uploaded", "processing", "processed", "unreadable", "failed")
REVIEW_STATUSES = ("pending", "approved", "rejected", "removed")
INTRO_STATUSES = ("pending", "accepted", "declined")
ALERT_STATUSES = ("open", "dismissed", "confirmed")


def _in(col: str, values: tuple[str, ...]) -> str:
    return f"{col} IN (" + ",".join(f"'{v}'" for v in values) + ")"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint(_in("role", ROLES), name="ck_users_role"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # bumped on password reset / deactivation to invalidate outstanding JWTs
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    business_profile: Mapped["BusinessProfile | None"] = relationship(back_populates="user", uselist=False)
    investor_profile: Mapped["InvestorProfile | None"] = relationship(back_populates="user", uselist=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)  # sha256 hex, never plaintext
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class BusinessProfile(TimestampMixin, Base):
    __tablename__ = "business_profiles"
    __table_args__ = (
        CheckConstraint(_in("business_type", BUSINESS_TYPES), name="ck_bp_type"),
        CheckConstraint(_in("badge", BADGES), name="ck_bp_badge"),
        CheckConstraint("tier IS NULL OR " + _in("tier", TIERS), name="ck_bp_tier"),
        CheckConstraint("trust_score IS NULL OR (trust_score >= 0 AND trust_score <= 100)", name="ck_bp_trust"),
        CheckConstraint("funding_sought > 0", name="ck_bp_funding_positive"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(200))
    owner_cnic: Mapped[str] = mapped_column(EncryptedString(128), nullable=False)  # #####-#######-#, encrypted at rest
    registration_number: Mapped[str | None] = mapped_column(String(64))
    sector: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100))
    year_established: Mapped[int] = mapped_column(Integer, nullable=False)
    funding_sought: Mapped[Decimal] = mapped_column(Money, nullable=False)
    business_type: Mapped[str] = mapped_column(String(16), nullable=False)
    trust_score: Mapped[int | None] = mapped_column(Integer)
    badge: Mapped[str] = mapped_column(String(16), default="not_verified", nullable=False, index=True)
    tier: Mapped[str | None] = mapped_column(String(8), index=True)
    tier_score: Mapped[float | None] = mapped_column(Float, index=True)  # ranking score 0-1; NULL = not rankable
    average_rating: Mapped[float | None] = mapped_column(Float)
    rating_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ntn_number: Mapped[str | None] = mapped_column(String(16))
    business_address: Mapped[str | None] = mapped_column(String(300))
    income_tax_exception: Mapped[str | None] = mapped_column(Text)  # why no return applies, for admin review

    user: Mapped[User] = relationship(back_populates="business_profile")
    financial_records: Mapped[list["FinancialRecord"]] = relationship(back_populates="business", cascade="all, delete-orphan", order_by="FinancialRecord.year")


class BusinessProfileVersion(Base):
    __tablename__ = "business_profile_versions"
    __table_args__ = (UniqueConstraint("business_id", "version_number", name="uq_bpv_business_version"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    changed_fields: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    saved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class FinancialRecord(TimestampMixin, Base):
    __tablename__ = "financial_records"
    __table_args__ = (
        UniqueConstraint("business_id", "year", name="uq_financial_business_year"),
        CheckConstraint("revenue >= 0", name="ck_fr_revenue"),
        CheckConstraint("customers IS NULL OR customers >= 0", name="ck_fr_customers"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    revenue: Mapped[Decimal] = mapped_column(Money, nullable=False)
    profit_margin: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))  # percent
    growth_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))  # percent
    future_valuation: Mapped[Decimal | None] = mapped_column(Money)
    customers: Mapped[int | None] = mapped_column(Integer)
    prior_funding: Mapped[Decimal | None] = mapped_column(Money)
    monthly_expenses: Mapped[Decimal | None] = mapped_column(Money)  # startups only
    cash_balance: Mapped[Decimal | None] = mapped_column(Money)  # startups only

    business: Mapped[BusinessProfile] = relationship(back_populates="financial_records")


class InvestorProfile(TimestampMixin, Base):
    __tablename__ = "investor_profiles"
    __table_args__ = (
        CheckConstraint("ticket_min >= 0 AND ticket_max >= ticket_min", name="ck_ip_ticket"),
        CheckConstraint(_in("visibility", ("verified_businesses", "hidden")), name="ck_ip_visibility"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    organization: Mapped[str | None] = mapped_column(String(200))
    bio: Mapped[str | None] = mapped_column(Text)
    interest_text: Mapped[str | None] = mapped_column(Text)
    stages: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ticket_min: Mapped[Decimal] = mapped_column(Money, nullable=False)
    ticket_max: Mapped[Decimal] = mapped_column(Money, nullable=False)
    visibility: Mapped[str] = mapped_column(String(32), default="verified_businesses", nullable=False)

    user: Mapped[User] = relationship(back_populates="investor_profile")
    sectors: Mapped[list["InvestorSector"]] = relationship(cascade="all, delete-orphan", order_by="InvestorSector.sector")
    portfolio: Mapped[list["PortfolioEntry"]] = relationship(cascade="all, delete-orphan", order_by="PortfolioEntry.id")

    @property
    def sector_list(self) -> list[str]:
        return [s.sector for s in self.sectors]


class InvestorSector(Base):
    __tablename__ = "investor_sectors"
    __table_args__ = (UniqueConstraint("investor_id", "sector", name="uq_investor_sector"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    sector: Mapped[str] = mapped_column(String(100), index=True, nullable=False)


class PortfolioEntry(Base):
    __tablename__ = "portfolio_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    sector: Mapped[str | None] = mapped_column(String(100))
    amount: Mapped[Decimal | None] = mapped_column(Money)
    roi: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))  # percent
    year: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class VerificationDocument(Base):
    __tablename__ = "verification_documents"
    __table_args__ = (
        CheckConstraint(_in("doc_type", DOC_TYPES), name="ck_vd_type"),
        CheckConstraint(_in("status", DOC_STATUSES), name="ck_vd_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    doc_type: Mapped[str] = mapped_column(String(16), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)  # random name, encrypted file
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="uploaded", nullable=False)
    ocr_text_ref: Mapped[str | None] = mapped_column(String(128))  # storage key of encrypted OCR text
    status_message: Mapped[str | None] = mapped_column(String(500))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_status: Mapped[str | None] = mapped_column(String(24))  # approved | rejected | resubmission_required
    review_reason: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL", name="fk_vd_reviewer"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DocumentEvent(Base):
    """Verification history of one document: upload, processing outcome, review, removal."""
    __tablename__ = "document_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("verification_documents.id", ondelete="CASCADE"), index=True, nullable=False)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class VerificationResult(Base):
    __tablename__ = "verification_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("verification_documents.id", ondelete="CASCADE"), index=True, nullable=False)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    ocr_engine: Mapped[str | None] = mapped_column(String(32))
    field_similarities: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    similarity: Mapped[float | None] = mapped_column(Float)
    rules_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rules_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rule_details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    extracted: Mapped[dict | None] = mapped_column(JSON)  # sensitive numbers masked
    findings: Mapped[dict | None] = mapped_column(JSON)  # {"matched": n, "items": [...]}
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class TrustScoreRecord(Base):
    __tablename__ = "trust_score_records"
    __table_args__ = (CheckConstraint("score IS NULL OR (score >= 0 AND score <= 100)", name="ck_tsr_score"),
                      CheckConstraint(_in("badge", BADGES), name="ck_tsr_badge"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    score: Mapped[int | None] = mapped_column(Integer)
    badge: Mapped[str] = mapped_column(String(16), nullable=False)
    source: Mapped[str] = mapped_column(String(16), default="computed", nullable=False)  # computed | override
    reason: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"
    __table_args__ = (UniqueConstraint("investor_id", "business_id", name="uq_recommendation_pair"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    sector_sim: Mapped[float] = mapped_column(Float, nullable=False)
    stage_match: Mapped[float] = mapped_column(Float, nullable=False)
    amount_compat: Mapped[float] = mapped_column(Float, nullable=False)
    score: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    explanation: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class TierRecord(Base):
    __tablename__ = "tier_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    tier: Mapped[str | None] = mapped_column(String(8))
    score: Mapped[float | None] = mapped_column(Float)
    inputs: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Introduction(Base):
    """Introduction request (TBD-4 second path for BR-8): investor requests, business accepts."""
    __tablename__ = "introductions"
    __table_args__ = (
        UniqueConstraint("investor_id", "business_id", name="uq_introduction_pair"),
        CheckConstraint(_in("status", INTRO_STATUSES), name="ck_intro_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    note: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("investor_id", "business_id", name="uq_conversation_pair"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    participants: Mapped[list["ConversationParticipant"]] = relationship(cascade="all, delete-orphan")


class ConversationParticipant(Base):
    __tablename__ = "conversation_participants"
    __table_args__ = (UniqueConstraint("conversation_id", "user_id", name="uq_conv_participant"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    last_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)  # AES-256-GCM from the sender's browser; no plaintext column exists
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    key_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # key_version 2 (end-to-end): the public keys the browser used, so history stays readable if a peer resets theirs.
    sender_key: Mapped[str | None] = mapped_column(String(200))
    recipient_key: Mapped[str | None] = mapped_column(String(200))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    __table_args__ = (Index("ix_messages_conv_sent", "conversation_id", "sent_at"),)
    read_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    type: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str | None] = mapped_column(String(1000))
    link: Mapped[str | None] = mapped_column(String(300))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Rating(TimestampMixin, Base):
    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("business_id", "investor_id", name="uq_rating_pair"),
        CheckConstraint("stars >= 1 AND stars <= 5", name="ck_rating_stars"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    stars: Mapped[int] = mapped_column(Integer, nullable=False)


class Review(TimestampMixin, Base):
    __tablename__ = "reviews"
    __table_args__ = (CheckConstraint(_in("status", REVIEW_STATUSES), name="ck_review_status"),
                      CheckConstraint("stars >= 1 AND stars <= 5", name="ck_review_stars"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    investor_id: Mapped[int] = mapped_column(ForeignKey("investor_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    rating_id: Mapped[int | None] = mapped_column(ForeignKey("ratings.id", ondelete="SET NULL"))
    stars: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True, nullable=False)
    moderated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    moderated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ModerationRecord(Base):
    __tablename__ = "moderation_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class FraudAlert(Base):
    __tablename__ = "fraud_alerts"
    __table_args__ = (CheckConstraint(_in("status", ALERT_STATUSES), name="ck_alert_status"),
                      Index("ix_alert_status_created", "status", "created_at"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    financial_record_id: Mapped[int | None] = mapped_column(ForeignKey("financial_records.id", ondelete="SET NULL"))
    metric: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[float | None] = mapped_column(Float)
    zscore: Mapped[float | None] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    resolution_reason: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    """Append-only: the application never updates or deletes rows."""
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64))
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class Prediction(Base):
    """Latest analytics outputs per business (SRS `predictions`; requested by INTELLIGENCE)."""
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("risk_category IS NULL OR " + _in("risk_category", ("Low", "Moderate", "High")), name="ck_pred_risk"),
        CheckConstraint("health_score IS NULL OR (health_score >= 0 AND health_score <= 100)", name="ck_pred_health"),
        CheckConstraint("success_prob IS NULL OR (success_prob >= 0 AND success_prob <= 1)", name="ck_pred_prob"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    success_prob: Mapped[float | None] = mapped_column(Float)
    risk_category: Mapped[str | None] = mapped_column(String(16))
    expected_roi: Mapped[float | None] = mapped_column(Float)
    health_score: Mapped[int | None] = mapped_column(Integer)
    model_version: Mapped[str | None] = mapped_column(String(64))
    input_hash: Mapped[str | None] = mapped_column(String(64))  # same inputs -> no new history row
    features: Mapped[dict | None] = mapped_column(JSON)
    contributions: Mapped[list | None] = mapped_column(JSON)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


CHECK_RESULTS = ("pass", "flag", "not_checked", "not_applicable")


class VerificationCheck(Base):
    """One result of one rule check. Rows are never edited; a newer row supersedes an older one."""
    __tablename__ = "verification_checks"
    __table_args__ = (CheckConstraint(_in("result", CHECK_RESULTS), name="ck_vc_result"),
                      Index("ix_vc_current", "business_id", "superseded_at"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    result: Mapped[str] = mapped_column(String(16), nullable=False)
    source: Mapped[str] = mapped_column(String(300), nullable=False)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    subject_key: Mapped[str] = mapped_column(String(64), nullable=False)  # what was checked; same key, same override
    performed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))  # NULL = the system
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    overridden_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    override_reason: Mapped[str | None] = mapped_column(Text)
    overridden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WarningEntry(Base):
    """A name on a published warning list, imported by an administrator."""
    __tablename__ = "warning_entries"
    __table_args__ = (UniqueConstraint("name_key", "list_type", "list_date", name="uq_warning_entry"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_name: Mapped[str] = mapped_column(String(300), nullable=False)
    name_key: Mapped[str] = mapped_column(String(300), index=True, nullable=False)
    list_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    list_date: Mapped[date] = mapped_column(Date, nullable=False)
    imported_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class VerificationDeclaration(Base):
    """Former names and directors the business declares, used for warning-list screening."""
    __tablename__ = "verification_declarations"
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), primary_key=True)
    former_names: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    directors: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class IdentifierDigest(Base):
    """Keyed digests of CNIC, NTN and bank account numbers, to find reuse without storing the numbers again."""
    __tablename__ = "identifier_digests"
    __table_args__ = (UniqueConstraint("business_id", "kind", "digest", name="uq_identifier"),
                      Index("ix_identifier_lookup", "kind", "digest"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)


class FieldCorrection(Base):
    """A reviewer's correction of an extracted value; the extracted value is kept."""
    __tablename__ = "field_corrections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("verification_documents.id", ondelete="CASCADE"), index=True, nullable=False)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    field: Mapped[str] = mapped_column(String(32), nullable=False)
    original: Mapped[str | None] = mapped_column(String(300))
    corrected: Mapped[str] = mapped_column(String(300), nullable=False)
    corrected_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class VerificationDecision(Base):
    """Structured outcome of a human decision. ``outcome`` keeps failed, incomplete and confirmed fraud apart."""
    __tablename__ = "verification_decisions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("verification_documents.id", ondelete="SET NULL"))
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(40), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)  # shown to the business
    internal_note: Mapped[str | None] = mapped_column(Text)  # reviewers only
    outcome: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class VerificationAppeal(Base):
    """One appeal per business."""
    __tablename__ = "verification_appeals"
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), primary_key=True)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="open", nullable=False)  # open | granted | upheld
    response: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ModelComparison(Base):
    """One dual-model assessment: both outputs, how they compare and the final assessment."""
    __tablename__ = "model_comparisons"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    v1_version: Mapped[str | None] = mapped_column(String(64))
    v1_probability: Mapped[float | None] = mapped_column(Float)
    v2_version: Mapped[str | None] = mapped_column(String(64))
    v2_probability: Mapped[float | None] = mapped_column(Float)
    v2_status: Mapped[str] = mapped_column(String(24), nullable=False)
    compatibility: Mapped[str] = mapped_column(String(24), nullable=False)
    agreement: Mapped[str] = mapped_column(String(24), nullable=False)
    final_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    result: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class V3Assessment(Base):
    """One experimental V3 assessment. Holds extracted figures and their source lines, never the uploaded file."""
    __tablename__ = "v3_assessments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    result: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


DELETION_STATUSES = ("pending", "completed", "cancelled")


class AccountDeletionRequest(Base):
    """NFR-PR1 / SDS 4.4: documents and CNIC data removed within 30 days of a deletion request.

    Not linked to users by FK: the row must survive the user's deletion as evidence that
    the request was honoured. Holds no personal data (only the former numeric user id).
    """
    __tablename__ = "account_deletion_requests"
    __table_args__ = (
        CheckConstraint(_in("status", DELETION_STATUSES), name="ck_adr_status"),
        CheckConstraint("due_by >= requested_at", name="ck_adr_due"),
        Index("ix_adr_status_due", "status", "due_by"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    due_by: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # counts only


# Module-owned tables (integrator): import so Base.metadata is complete for Alembic and create_all.
from app.jobs import models as _jobs_models  # noqa: E402,F401
from app.messaging import models as _messaging_models  # noqa: E402,F401
from app.reviews import models as _reviews_models  # noqa: E402,F401
from app.engagement import models as _engagement_models  # noqa: E402,F401
from app.assistant import models as _assistant_models  # noqa: E402,F401
