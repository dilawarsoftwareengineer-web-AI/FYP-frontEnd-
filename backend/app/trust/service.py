"""Collect the evidence TS-2 reads, evaluate it, and keep the preview history."""
from __future__ import annotations

import hashlib
import hmac
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models import (BusinessProfile, Conversation, FraudAlert, InvestorProfile, Message, Rating, Review, User)
from app.trust import ts2
from app.trust.models import SECP_FORMS, OfficialCheck, RegistrationDetails, ReturnExemption, Ts2Assessment
from app.verification import explain
from app.verification import service as verification


def enabled() -> bool:
    return settings.trust_policy_ts2 == "preview"


def schedule(db: Session, business_id: int | None) -> None:
    """Queue a re-evaluation after a committed change. None means every business. Nothing while the preview is off.

    Only one job per business can be waiting, so repeated triggers never pile up."""
    if not enabled():
        return
    from app.jobs import service as jobs

    jobs.enqueue(db, "ts2_reassess", business_id)


def reassess(db: Session, business_id: int | None) -> dict:
    if not enabled():
        return {"assessed": 0}
    ids = [business_id] if business_id is not None else db.scalars(select(BusinessProfile.id)).all()
    done = 0
    for bp in (db.get(BusinessProfile, i) for i in ids):
        if bp is not None:
            assess(db, bp, "background" if business_id is not None else "daily_sweep")
            done += 1
    return {"assessed": done}


def details(db: Session, business_id: int) -> RegistrationDetails | None:
    return db.get(RegistrationDetails, business_id)


def identifiers(bp: BusinessProfile, reg: RegistrationDetails | None, kind: str) -> dict:
    """What a check of this kind is about. A change here makes earlier outcomes stop applying."""
    name = (reg.legal_name if reg and reg.legal_name else bp.name) or ""
    if kind == "secp_incorporation":
        return {"legal_form": reg.legal_form if reg else None, "legal_name": name,
                "registration_number": bp.registration_number}
    individual = bool(reg and reg.taxpayer_type == "individual")
    return {"taxpayer_type": reg.taxpayer_type if reg else None, "legal_name": name,
            "identifier": bp.owner_cnic if individual else bp.ntn_number}


def revision(bp: BusinessProfile, reg: RegistrationDetails | None, kind: str) -> str:
    text = "|".join(f"{k}={v}" for k, v in sorted(identifiers(bp, reg, kind).items()))
    return hmac.new(settings.secret_key.encode(), f"{kind}|{text}".encode(), hashlib.sha256).hexdigest()


def latest_check(db: Session, business_id: int, kind: str) -> OfficialCheck | None:
    return db.scalar(select(OfficialCheck).where(OfficialCheck.business_id == business_id, OfficialCheck.kind == kind)
                     .order_by(OfficialCheck.id.desc()).limit(1))


def check_state(db: Session, bp: BusinessProfile, kind: str, today: date | None = None) -> str:
    reg = details(db, bp.id)
    if kind == "secp_incorporation" and reg:
        if reg.registration_in_progress:
            return "registration_in_progress"
    found = latest_check(db, bp.id, kind)
    if found is None or found.revision != revision(bp, reg, kind):
        return "unchecked"
    if found.mode == "test_fixture" and settings.environment != "test":
        return "unchecked"  # a test double is never evidence outside the test suite
    if found.expires_at and found.expires_at < (today or date.today()):
        return "expired"
    return found.outcome


def category_states(db: Session, bp: BusinessProfile) -> dict[str, str]:
    """Only a reviewer's approval of the current file counts as accepted."""
    docs = verification.latest_documents(db, bp.id)
    results = verification.latest_results(db, [d.id for d in docs.values()])
    profile = verification.profile_dict(bp)
    states: dict[str, str] = {}
    for doc_type, doc in docs.items():
        if doc_type not in ts2.WEIGHTS:
            continue
        result = results.get(doc.id)
        if doc.review_status == "approved":
            states[doc_type] = "accepted"
        elif doc.review_status:
            states[doc_type] = "rejected"
        elif explain.document_state(doc, result)["stage"] in ("unreadable", "failed"):
            states[doc_type] = "unreadable"
        elif any(row["result"] == "mismatch" for row in explain.comparison(doc, result, profile)):
            states[doc_type] = "conflict"
        else:
            states[doc_type] = "pending_review"
    return states


def eligible_ratings(db: Session, business_id: int) -> tuple[int, ...]:
    """One rating per active investor who exchanged messages both ways with the business."""
    bp = db.get(BusinessProfile, business_id)
    stars = []
    for rating in db.scalars(select(Rating).where(Rating.business_id == business_id).order_by(Rating.id)).all():
        investor = db.get(InvestorProfile, rating.investor_id)
        user = db.get(User, investor.user_id) if investor else None
        if user is None or not user.is_active or investor.user_id == bp.user_id:
            continue
        rejected = db.scalar(select(Review.id).where(Review.business_id == business_id, Review.investor_id == investor.id,
                                                     Review.status == "rejected").limit(1))
        senders = set(db.scalars(select(Message.sender_id).join(Conversation, Conversation.id == Message.conversation_id)
                                 .where(Conversation.business_id == business_id,
                                        Conversation.investor_id == investor.id)).all())
        if rejected is None and {investor.user_id, bp.user_id} <= senders:
            stars.append(rating.stars)
    return tuple(stars)


def exemption(db: Session, business_id: int) -> ReturnExemption | None:
    return db.scalar(select(ReturnExemption).where(ReturnExemption.business_id == business_id)
                     .order_by(ReturnExemption.id.desc()).limit(1))


def collect(db: Session, bp: BusinessProfile, today: date | None = None) -> ts2.Evidence:
    today = today or date.today()
    reg = details(db, bp.id)
    excused = exemption(db, bp.id)
    alerts = db.scalars(select(FraudAlert).where(FraudAlert.business_id == bp.id,
                                                 FraudAlert.metric.like("verification:%"))).all()
    return ts2.Evidence(
        categories=category_states(db, bp),
        company_path=reg is None or reg.legal_form is None or reg.legal_form in SECP_FORMS,
        secp=check_state(db, bp, "secp_incorporation", today),
        fbr=check_state(db, bp, "fbr_identity", today),
        return_exempt=bool(excused and excused.status == "approved"
                           and (excused.next_check is None or excused.next_check >= today)),
        falsification_confirmed=any(a.status == "confirmed" for a in alerts),
        open_flags=any(a.status == "open" for a in alerts),
        ratings=eligible_ratings(db, bp.id),
    )


def assess(db: Session, bp: BusinessProfile, trigger: str) -> dict:
    """Evaluate now; record it only if it differs from the last one. The live score is not touched."""
    result = ts2.evaluate(collect(db, bp))
    last = db.scalar(select(Ts2Assessment).where(Ts2Assessment.business_id == bp.id)
                     .order_by(Ts2Assessment.id.desc()).limit(1))
    if last is None or last.result != result:
        last = Ts2Assessment(business_id=bp.id, policy_version=ts2.POLICY_VERSION, trigger=trigger, result=result)
        db.add(last)
        db.commit()
    return {**result, "evaluated_at": last.created_at.isoformat(), "trigger": last.trigger,
            "legacy": {"trust_score": bp.trust_score, "badge": bp.badge, "tier": bp.tier}}
