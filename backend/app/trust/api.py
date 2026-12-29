"""Registration details, official checks and the TS-2 preview.

The owner sees their own case; a reviewer records official-portal outcomes. Investors get nothing
from here: the preview is not the published score.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import ConfigDict, BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.businesses.service import mask_cnic
from app.core.audit import audit
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.database.models import BusinessProfile, User, utcnow
from app.database.session import get_db
from app.notifications.service import notify
from app.security.deps import require_role
from app.trust import providers, service
from app.trust.models import (CHECK_KINDS, LEGAL_FORMS, TAXPAYER_TYPES, OfficialCheck, RegistrationDetails,
                              ReturnExemption)
from app.verification import engine
from app.verification.api import own_business

router = APIRouter(prefix="/api", tags=["trust"])
owner_only = require_role("business")
admin_only = require_role("admin")


def _on() -> None:
    if not service.enabled():
        raise AppError(409, "ts2_disabled", "The TS-2 preview is not switched on in this environment")


def _clean(value: str | None) -> str | None:
    return (value or "").strip() or None


class RegistrationIn(BaseModel):
    legal_form: str | None = None
    taxpayer_type: str | None = None
    legal_name: str | None = Field(default=None, max_length=200)
    trading_name: str | None = Field(default=None, max_length=200)
    registration_authority: str | None = Field(default=None, max_length=120)
    registration_number: str | None = Field(default=None, max_length=64)
    incorporation_date: date | None = None
    registration_in_progress: bool = False
    ntn_number: str | None = Field(default=None, max_length=16)

    @field_validator("legal_name", "trading_name", "registration_authority", "registration_number", "ntn_number",
                     "legal_form", "taxpayer_type")
    @classmethod
    def _blank(cls, v):
        return _clean(v)

    @field_validator("legal_form")
    @classmethod
    def _form(cls, v):
        if v and v not in LEGAL_FORMS:
            raise ValueError(f"Legal form must be one of {', '.join(LEGAL_FORMS)}")
        return v

    @field_validator("taxpayer_type")
    @classmethod
    def _type(cls, v):
        if v and v not in TAXPAYER_TYPES:
            raise ValueError(f"Taxpayer type must be one of {', '.join(TAXPAYER_TYPES)}")
        return v

    @field_validator("incorporation_date")
    @classmethod
    def _past(cls, v):
        if v and v > date.today():
            raise ValueError("The incorporation date cannot be in the future")
        return v


def _registration_out(bp: BusinessProfile, reg: RegistrationDetails | None) -> dict:
    individual = bool(reg and reg.taxpayer_type == "individual")
    return {
        "legal_form": reg.legal_form if reg else None, "taxpayer_type": reg.taxpayer_type if reg else None,
        "legal_name": reg.legal_name if reg else None, "trading_name": reg.trading_name if reg else None,
        "registration_authority": reg.registration_authority if reg else None,
        "incorporation_date": reg.incorporation_date.isoformat() if reg and reg.incorporation_date else None,
        "registration_in_progress": bool(reg and reg.registration_in_progress),
        "registration_number": bp.registration_number,
        # A proprietor's tax identifier is their CNIC, which is never sent back in full.
        "ntn_number": None if individual else bp.ntn_number,
        "masked_cnic": mask_cnic(bp.owner_cnic) if individual else None,
        "ntn_format": "valid" if bp.ntn_number and engine.rule_ok("ntn", bp.ntn_number) else "missing",
        "revision": reg.revision if reg else 0,
    }


def _exemption_out(e: ReturnExemption | None) -> dict | None:
    return None if e is None else {"status": e.status, "basis": e.basis, "decision_reason": e.decision_reason,
                                   "next_check": e.next_check.isoformat() if e.next_check else None}


def _checks_out(db: Session, bp: BusinessProfile) -> list[dict]:
    out = []
    for kind in CHECK_KINDS:
        found = service.latest_check(db, bp.id, kind)
        state = service.check_state(db, bp, kind)
        out.append({**providers.capability(kind), "state": state,
                    "observed_at": found.observed_at.isoformat() if found and state != "unchecked" else None,
                    "basis": None if not found or state == "unchecked" else
                    ("Confirmed via authorised service" if found.mode == "official_api" else "Reviewed against official record")})
    return out


@router.get("/businesses/me/verification", summary="Registration details, official checks and the TS-2 preview")
def my_verification(user: User = Depends(owner_only), db: Session = Depends(get_db)):
    bp = own_business(db, user)
    return {"preview_enabled": service.enabled(), "registration": _registration_out(bp, service.details(db, bp.id)),
            "checks": _checks_out(db, bp), "exemption": _exemption_out(service.exemption(db, bp.id)),
            "assessment": service.assess(db, bp, "owner_view") if service.enabled() else None}


@router.patch("/businesses/me/registration", summary="Save legal form and taxpayer details")
def save_registration(body: RegistrationIn, user: User = Depends(owner_only), db: Session = Depends(get_db)):
    bp = own_business(db, user)
    reg = service.details(db, bp.id)
    sent = body.model_fields_set
    taxpayer = body.taxpayer_type if "taxpayer_type" in sent else (reg.taxpayer_type if reg else None)
    if "ntn_number" in sent and body.ntn_number:
        if taxpayer == "individual":
            raise AppError(422, "validation_error", "A proprietor is identified by CNIC, which is already on your profile",
                           {"ntn_number": "Leave this empty for an individual taxpayer"})
        if not engine.rule_ok("ntn", body.ntn_number):
            raise AppError(422, "validation_error", "NTN must be 7 digits, optionally followed by a check digit (1234567-8)",
                           {"ntn_number": "Invalid NTN format"})
    before = {k: service.revision(bp, reg, k) for k in ("secp_incorporation", "fbr_identity")}
    had = {k: service.check_state(db, bp, k) for k in before}
    if reg is None:
        reg = RegistrationDetails(business_id=bp.id, revision=0, registration_in_progress=False)
        db.add(reg)
    for name in sent:
        target = bp if name in ("ntn_number", "registration_number") else reg
        setattr(target, name, getattr(body, name))
    reg.revision, reg.updated_at = reg.revision + 1, utcnow()
    db.flush()
    invalidated = [k for k in before if had[k] == "confirmed" and service.revision(bp, reg, k) != before[k]]
    audit(db, user.id, "trust.registration_saved", "business", bp.id, {"fields": sorted(sent), "invalidated": invalidated})
    if invalidated:
        notify(db, user.id, "verification", "An official check has to be repeated",
               "You changed registration or tax details, so the earlier confirmation no longer applies.",
               "/dashboard/verification")
    if service.enabled():
        for admin_id in db.scalars(select(User.id).where(User.role == "admin", User.is_active.is_(True))):
            notify(db, admin_id, "verification", "An official check is waiting",
                   f"{bp.name} saved registration or tax details.", f"/dashboard/admin/verification?business={bp.id}")
    db.commit()
    service.schedule(db, bp.id)
    return _registration_out(bp, reg)


class ExemptionIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    basis: str = Field(min_length=20, max_length=1000)


@router.post("/businesses/me/return-exemption", status_code=201, summary="Ask to be excused from the tax return")
def request_exemption(body: ExemptionIn, user: User = Depends(owner_only), db: Session = Depends(get_db)):
    _on()
    bp = own_business(db, user)
    current = service.exemption(db, bp.id)
    if current is not None and current.status == "requested":
        raise AppError(409, "already_requested", "A request is already waiting for a reviewer")
    row = ReturnExemption(business_id=bp.id, basis=body.basis.strip())
    db.add(row)
    audit(db, user.id, "trust.exemption_requested", "business", bp.id, {})
    db.commit()
    return _exemption_out(row)


def _business(db: Session, business_id: int) -> BusinessProfile:
    bp = db.get(BusinessProfile, business_id)
    if bp is None:
        raise not_found("Business")
    return bp


@router.get("/admin/official-checks/{business_id}", summary="Identifiers to check, official outcomes and history")
def official_case(business_id: int, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    bp = _business(db, business_id)
    reg = service.details(db, bp.id)
    checks = _checks_out(db, bp)
    for row in checks:
        ids = service.identifiers(bp, reg, row["kind"])
        if row["kind"] != "secp_incorporation" and ids.get("taxpayer_type") == "individual":
            ids["identifier"] = mask_cnic(bp.owner_cnic)
        row["identifiers"] = ids
        row["revision"] = service.revision(bp, reg, row["kind"])
    history = db.scalars(select(OfficialCheck).where(OfficialCheck.business_id == bp.id).order_by(OfficialCheck.id.desc())).all()
    audit(db, admin.id, "admin.official_case_viewed", "business", bp.id, {}, commit=True)
    return {"preview_enabled": service.enabled(), "registration": _registration_out(bp, reg), "checks": checks,
            "exemption": _exemption_out(service.exemption(db, bp.id)),
            "history": [{"kind": h.kind, "mode": h.mode, "outcome": h.outcome, "reference": h.evidence_reference,
                         "compared": h.compared, "reason": h.reason, "observed_at": h.observed_at.isoformat()} for h in history],
            "assessment": service.assess(db, bp, "admin_view") if service.enabled() else None}


class CheckIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    kind: Literal["secp_incorporation", "fbr_identity", "income_tax_atl", "return_acknowledgment"]
    revision: str = Field(min_length=64, max_length=64)
    outcome: Literal["confirmed", "mismatch", "ambiguous", "not_found", "unavailable", "requested", "inactive"]
    reason: str = Field(min_length=5, max_length=2000)
    evidence_reference: str | None = Field(default=None, max_length=200)
    identifier_matches: bool = False
    name_matches: bool = False
    observed_at: date

    @field_validator("observed_at")
    @classmethod
    def _past(cls, v):
        if v > date.today():
            raise ValueError("The check date cannot be in the future")
        return v


def _record(db: Session, bp: BusinessProfile, admin: User, kind: str, mode: str, outcome: str, reason: str,
            reference: str | None, compared: dict, observed: date) -> None:
    expires = observed + timedelta(days=settings.ts2_check_validity_days) if outcome == "confirmed" else None
    row = OfficialCheck(business_id=bp.id, kind=kind, mode=mode, outcome=outcome, reason=reason,
                        evidence_reference=reference, compared=compared, observed_at=observed, expires_at=expires,
                        revision=service.revision(bp, service.details(db, bp.id), kind), actor_id=admin.id)
    db.add(row)
    db.flush()
    audit(db, admin.id, "trust.official_check_recorded", "business", bp.id,
          {"kind": kind, "mode": mode, "outcome": outcome, "check_id": row.id})
    notify(db, bp.user_id, "verification", "An official check was recorded",
           f"{providers.capability(kind)['name']}: {outcome.replace('_', ' ')}.", "/dashboard/verification")
    db.commit()


@router.post("/admin/official-checks/{business_id}", status_code=201, summary="Record an official-portal outcome")
def record_check(business_id: int, body: CheckIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    _on()
    bp = _business(db, business_id)
    reg = service.details(db, bp.id)
    if body.revision != service.revision(bp, reg, body.kind):
        raise AppError(409, "stale_identifiers", "The details changed while you were checking. Reload and check again.")
    if body.outcome == "confirmed":
        ids = service.identifiers(bp, reg, body.kind)
        if any(v in (None, "") for v in ids.values()):
            raise AppError(409, "details_incomplete", "The business has not entered everything this check needs",
                           {"missing": [k for k, v in ids.items() if v in (None, "")]})
        if not (body.identifier_matches and body.name_matches and _clean(body.evidence_reference)
                and len(body.evidence_reference.strip()) >= 5):
            raise AppError(422, "validation_error",
                           "A confirmation needs matching identifier and name, and an official reference")
    _record(db, bp, admin, body.kind, "official_portal_review", body.outcome, body.reason.strip(),
            _clean(body.evidence_reference),
            {"identifier_matches": body.identifier_matches, "name_matches": body.name_matches}, body.observed_at)
    return service.assess(db, bp, f"official_check:{body.kind}")


@router.post("/admin/official-checks/{business_id}/{kind}/lookup", summary="Run an authorised automatic lookup")
def automatic_lookup(business_id: int, kind: str, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    _on()
    if kind not in CHECK_KINDS:
        raise not_found("Check")
    provider = providers.PROVIDERS.get(kind)
    if provider is None:
        raise AppError(409, "provider_unavailable", providers.capability(kind)["missing_for_automatic"])
    bp = _business(db, business_id)
    try:
        found = providers.validated(provider.lookup(service.identifiers(bp, service.details(db, bp.id), kind)))
    except Exception:  # noqa: BLE001 - an outage is "unavailable", never a negative finding
        found = providers.Lookup("unavailable", "lookup-failed")
    _record(db, bp, admin, kind, provider.mode, found.outcome, "Automatic lookup", found.reference,
            {"identifier_matches": found.identifier_matches, "name_matches": found.name_matches}, date.today())
    return service.assess(db, bp, f"official_check:{kind}")


class ExemptionDecisionIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    decision: Literal["approved", "rejected"]
    reason: str = Field(min_length=5, max_length=1000)
    next_check: date | None = None


@router.post("/admin/official-checks/{business_id}/exemption/decision", summary="Decide a tax return exemption")
def decide_exemption(business_id: int, body: ExemptionDecisionIn, admin: User = Depends(admin_only),
                     db: Session = Depends(get_db)):
    _on()
    bp = _business(db, business_id)
    row = service.exemption(db, bp.id)
    if row is None or row.status != "requested":
        raise AppError(409, "no_request", "There is no request waiting for a decision")
    if body.next_check is not None and body.next_check <= date.today():
        raise AppError(422, "validation_error", "The next check date must be in the future")
    if body.decision == "approved" and body.next_check is None:
        raise AppError(422, "validation_error", "An exemption needs a future date to check it again")
    row.status, row.decision_reason, row.next_check = body.decision, body.reason.strip(), body.next_check
    row.reviewer_id, row.decided_at = admin.id, utcnow()
    audit(db, admin.id, "trust.exemption_decided", "business", bp.id, {"decision": body.decision})
    notify(db, bp.user_id, "verification", "Your tax return exemption was decided",
           f"{body.decision.capitalize()}: {row.decision_reason}", "/dashboard/verification")
    db.commit()
    return service.assess(db, bp, "exemption_decision")
