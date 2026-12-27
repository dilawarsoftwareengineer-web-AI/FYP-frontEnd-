"""M-2 Business profile management (FR-2.1 to FR-2.5)."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.businesses.schemas import BusinessProfileIn, FinancialCreateIn, FinancialIn
from app.businesses.service import IDENTITY_FIELDS, PROFILE_FIELDS, add_version, business_out, financial_out, version_out, mask_cnic
from app.core import intelligence
from app.core.audit import audit
from app.core.errors import AppError, forbidden, not_found
from app.database.models import BusinessProfile, BusinessProfileVersion, FinancialRecord, TrustScoreRecord, User, VerificationDocument
from app.database.session import get_db
from app.security.deps import get_current_user, require_role

router = APIRouter(prefix="/api/businesses", tags=["businesses"])
business_only = require_role("business")


def own_profile(db: Session, user: User) -> BusinessProfile:
    bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if not bp:
        raise AppError(404, "profile_missing", "Create your business profile first")
    return bp


@router.get("/me")
def get_my_profile(user: User = Depends(business_only), db: Session = Depends(get_db)):
    return business_out(own_profile(db, user), full=True)


@router.put("/me")
def upsert_my_profile(body: BusinessProfileIn, user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    data = body.model_dump()
    for optional in ("ntn_number", "business_address"):  # clients that do not send them must not erase them
        if optional not in body.model_fields_set:
            data[optional] = getattr(bp, optional) if bp is not None else None
    created = bp is None
    if created:
        bp = BusinessProfile(user_id=user.id, badge="not_verified", **data)
        db.add(bp)
        db.flush()
        changed = list(PROFILE_FIELDS)
    else:
        changed = [f for f in PROFILE_FIELDS if getattr(bp, f) != data[f]]
        if not changed:
            return business_out(bp, full=True)
        for f in changed:
            setattr(bp, f, data[f])
        if "business_type" in changed and bp.business_type == "established":
            for r in bp.financial_records:  # startup-only fields do not apply
                r.monthly_expenses = None
                r.cash_balance = None
    add_version(db, bp, changed, user.id)
    reverify = False
    if not created and any(f in IDENTITY_FIELDS for f in changed):
        has_docs = db.scalar(select(VerificationDocument.id).where(VerificationDocument.business_id == bp.id).limit(1))
        if has_docs:
            # State diagram: identity data change sends the badge back to Pending until re-scored.
            bp.badge = "pending"
            db.add(TrustScoreRecord(business_id=bp.id, score=bp.trust_score, badge="pending", source="computed",
                                    reason="Identity data changed; re-verification required"))
            reverify = True
    audit(db, user.id, "business.profile_created" if created else "business.profile_updated", "business_profile", bp.id,
          {"changed_fields": changed})
    db.commit()
    if reverify:
        intelligence.process_verification(db, bp.id)
        db.commit()
    intelligence.recompute_tier(db, bp.id)
    db.refresh(bp)
    return business_out(bp, full=True)


@router.get("/me/versions")
def list_versions(user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = own_profile(db, user)
    rows = db.scalars(select(BusinessProfileVersion).where(BusinessProfileVersion.business_id == bp.id)
                      .order_by(BusinessProfileVersion.version_number.desc())).all()
    return {"items": [version_out(v) for v in rows], "total": len(rows)}


@router.get("/me/versions/{version_id}")
def get_version(version_id: int, user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = own_profile(db, user)
    v = db.get(BusinessProfileVersion, version_id)
    if not v or v.business_id != bp.id:
        raise not_found("Version")
    return {**version_out(v, include_snapshot=True), "read_only": True}


def _validate_year(bp: BusinessProfile, year: int) -> None:
    this_year = date.today().year
    if year < bp.year_established or year > this_year:
        raise AppError(422, "validation_error", "Invalid financial year",
                       [{"field": "year", "message": f"must be between {bp.year_established} and {this_year}"}])


def _apply_financial(bp: BusinessProfile, rec: FinancialRecord, body: FinancialIn) -> None:
    data = body.model_dump()
    if bp.business_type != "startup" and (data.get("monthly_expenses") is not None or data.get("cash_balance") is not None):
        raise AppError(422, "validation_error", "Monthly expenses and cash balance apply to startup profiles only",
                       [{"field": "monthly_expenses", "message": "startup only"}])
    for k, v in data.items():
        if k != "year":
            setattr(rec, k, v)


def _after_financial_change(db: Session, bp: BusinessProfile, event: str) -> None:
    intelligence.on_event(db, bp.id, event)


@router.get("/me/financials")
def list_financials(user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = own_profile(db, user)
    return {"items": [financial_out(r, bp.business_type) for r in sorted(bp.financial_records, key=lambda r: r.year)]}


@router.post("/me/financials", status_code=201)
def create_financial(body: FinancialCreateIn, user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = own_profile(db, user)
    _validate_year(bp, body.year)
    if any(r.year == body.year for r in bp.financial_records):
        raise AppError(409, "duplicate_year", f"A financial record for {body.year} already exists")
    rec = FinancialRecord(business_id=bp.id, year=body.year)
    _apply_financial(bp, rec, body)
    db.add(rec)
    audit(db, user.id, "business.financial_created", "financial_record", None, {"business_id": bp.id, "year": body.year})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "duplicate_year", f"A financial record for {body.year} already exists")
    _after_financial_change(db, bp, "financial_created")
    return financial_out(rec, bp.business_type)


@router.put("/me/financials/{year}")
def upsert_financial(year: int, body: FinancialIn, user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = own_profile(db, user)
    _validate_year(bp, year)
    rec = next((r for r in bp.financial_records if r.year == year), None)
    created = rec is None
    if created:
        rec = FinancialRecord(business_id=bp.id, year=year)
    _apply_financial(bp, rec, body)
    if created:
        db.add(rec)
    audit(db, user.id, "business.financial_created" if created else "business.financial_updated", "financial_record", rec.id,
          {"business_id": bp.id, "year": year})
    db.commit()
    _after_financial_change(db, bp, "financial_updated")
    return financial_out(rec, bp.business_type)


@router.delete("/me/financials/{year}", status_code=204)
def delete_financial(year: int, user: User = Depends(business_only), db: Session = Depends(get_db)):
    bp = own_profile(db, user)
    rec = next((r for r in bp.financial_records if r.year == year), None)
    if not rec:
        raise not_found("Financial record")
    db.delete(rec)
    audit(db, user.id, "business.financial_deleted", "financial_record", rec.id, {"business_id": bp.id, "year": year})
    db.commit()
    _after_financial_change(db, bp, "financial_deleted")


@router.get("/{business_id}")
def get_business(business_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bp = db.get(BusinessProfile, business_id)
    if not bp:
        raise not_found("Business")
    is_owner = bp.user_id == user.id
    if user.role == "business" and not is_owner:
        raise forbidden("Businesses can only view their own profile")
    out = business_out(bp, full=is_owner or user.role == "admin")
    if not is_owner:
        # An administrator sees the last digit only; an investor does not receive the CNIC at all.
        if user.role == "admin":
            out["owner_cnic"] = mask_cnic(bp.owner_cnic)
        else:
            out.pop("owner_cnic", None)
    return out
