from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import BusinessProfile, BusinessProfileVersion, FinancialRecord
from app.verification import crypto

PROFILE_FIELDS = ("name", "owner_name", "owner_cnic", "registration_number", "sector", "description", "city",
                  "year_established", "funding_sought", "business_type", "ntn_number", "business_address")
IDENTITY_FIELDS = ("name", "owner_name", "owner_cnic", "registration_number", "ntn_number", "business_address")


def money(v: Decimal | None) -> str | None:
    return None if v is None else f"{Decimal(v):.2f}"


def num(v) -> float | None:
    return None if v is None else float(v)


def mask_cnic(cnic: str | None) -> str | None:
    if not cnic:
        return None
    return "*****-*******-" + cnic[-1]


def snapshot(bp: BusinessProfile) -> dict:
    out = {}
    for f in PROFILE_FIELDS:
        v = getattr(bp, f)
        out[f] = money(v) if isinstance(v, Decimal) else v
    return out


def _sealed(snap: dict) -> dict:
    """Profile history is stored too, so the CNIC is encrypted there as well."""
    return {**snap, "owner_cnic": crypto.encrypt(snap["owner_cnic"])} if snap.get("owner_cnic") else snap


def add_version(db: Session, bp: BusinessProfile, changed: list[str], user_id: int | None) -> BusinessProfileVersion:
    last = db.scalar(select(func.max(BusinessProfileVersion.version_number)).where(BusinessProfileVersion.business_id == bp.id)) or 0
    v = BusinessProfileVersion(business_id=bp.id, version_number=last + 1, snapshot=_sealed(snapshot(bp)), changed_fields=changed, saved_by=user_id)
    db.add(v)
    return v


def financial_out(r: FinancialRecord, business_type: str) -> dict:
    out = {"id": r.id, "year": r.year, "revenue": money(r.revenue), "profit_margin": num(r.profit_margin),
           "growth_rate": num(r.growth_rate), "future_valuation": money(r.future_valuation), "customers": r.customers,
           "prior_funding": money(r.prior_funding), "currency": "PKR"}
    if business_type == "startup":
        out["monthly_expenses"] = money(r.monthly_expenses)
        out["cash_balance"] = money(r.cash_balance)
    return out


def latest_financial(bp: BusinessProfile) -> FinancialRecord | None:
    return max(bp.financial_records, key=lambda r: r.year) if bp.financial_records else None


def business_out(bp: BusinessProfile, *, full: bool, include_financials: bool = True) -> dict:
    latest = latest_financial(bp)
    out = {
        "id": bp.id, "user_id": bp.user_id, "name": bp.name, "sector": bp.sector, "description": bp.description, "city": bp.city,
        "year_established": bp.year_established, "funding_sought": money(bp.funding_sought), "currency": "PKR",
        "business_type": bp.business_type, "trust_score": bp.trust_score, "badge": bp.badge, "tier": bp.tier,
        "average_rating": bp.average_rating, "rating_count": bp.rating_count,
        "latest_revenue": money(latest.revenue) if latest else None,
        "latest_growth_rate": num(latest.growth_rate) if latest else None,
        "latest_year": latest.year if latest else None,
        "created_at": bp.created_at.isoformat(), "updated_at": bp.updated_at.isoformat(),
        "owner_cnic": bp.owner_cnic if full else mask_cnic(bp.owner_cnic),
    }
    if full:
        out.update({"owner_name": bp.owner_name, "registration_number": bp.registration_number,
                    "ntn_number": bp.ntn_number, "business_address": bp.business_address})
    if include_financials:
        out["financials"] = [financial_out(r, bp.business_type) for r in sorted(bp.financial_records, key=lambda r: r.year)]
    return out


def version_out(v: BusinessProfileVersion, include_snapshot: bool = False) -> dict:
    out = {"id": v.id, "version_number": v.version_number, "changed_fields": v.changed_fields, "saved_at": v.saved_at.isoformat(),
           "saved_by": v.saved_by}
    if include_snapshot:
        snap = dict(v.snapshot)
        if snap.get("owner_cnic"):
            snap["owner_cnic"] = crypto.decrypt(snap["owner_cnic"])
        out["snapshot"] = snap
    return out
