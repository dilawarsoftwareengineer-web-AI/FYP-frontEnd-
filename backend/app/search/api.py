"""M-7 Search and filtering (FR-7.1 to FR-7.4). All filtering is server-side SQL."""
from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.businesses.service import business_out
from app.core.errors import AppError, forbidden
from app.core.pagination import PageParams
from app.database.models import BusinessProfile, FinancialRecord, InvestorProfile, InvestorSector, User
from app.database.session import get_db
from app.investors.api import investor_out
from app.ranking import service as ranking
from app.ranking.tiering import TIER_ORDER
from app.security.deps import get_current_user

router = APIRouter(prefix="/api", tags=["search"])
ESC = chr(92)


def _escape_like(q: str) -> str:
    bs = chr(92)
    return q.replace(bs, bs + bs).replace("%", bs + "%").replace("_", bs + "_")


@router.get("/search")
def search(
    type: Literal["businesses", "investors"] = "businesses",
    q: str | None = Query(None, max_length=100),
    sector: str | None = Query(None, max_length=100),
    tier: Literal["tier_1", "tier_2", "tier_3"] | None = None,
    verified: Literal["verified", "pending", "not_verified"] | None = None,
    business_type: Literal["startup", "established"] | None = None,
    min_revenue: Decimal | None = Query(None, ge=0),
    max_revenue: Decimal | None = Query(None, ge=0),
    min_growth: Decimal | None = None,
    max_growth: Decimal | None = None,
    sort: Literal["relevance", "revenue", "trust_score", "date", "growth", "name", "rank"] = "relevance",
    order: Literal["asc", "desc"] = "desc",
    params: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if min_revenue is not None and max_revenue is not None and min_revenue > max_revenue:
        raise AppError(422, "validation_error", "min_revenue must not exceed max_revenue", [{"field": "min_revenue", "message": "greater than max_revenue"}])
    if type == "investors":
        return _search_investors(db, user, q, sector, params)
    if user.role == "business":
        raise forbidden("Business users can search investors only")
    return _search_businesses(db, q, sector, tier, verified, business_type, min_revenue, max_revenue, min_growth, max_growth, sort, order, params)


def _search_businesses(db, q, sector, tier, verified, business_type, min_revenue, max_revenue, min_growth, max_growth, sort, order, params):
    latest_year = (select(FinancialRecord.business_id, func.max(FinancialRecord.year).label("year"))
                   .group_by(FinancialRecord.business_id).subquery())
    fr = aliased(FinancialRecord)
    stmt = (select(BusinessProfile, fr.revenue, fr.growth_rate)
            .outerjoin(latest_year, latest_year.c.business_id == BusinessProfile.id)
            .outerjoin(fr, and_(fr.business_id == BusinessProfile.id, fr.year == latest_year.c.year)))
    relevance = None
    if q and q.strip():
        pat = f"%{_escape_like(q.strip().lower())}%"
        name_m = func.lower(BusinessProfile.name).like(pat, escape=ESC)
        sector_m = func.lower(BusinessProfile.sector).like(pat, escape=ESC)
        desc_m = func.lower(func.coalesce(BusinessProfile.description, "")).like(pat, escape=ESC)
        stmt = stmt.where(or_(name_m, sector_m, desc_m))
        relevance = case((name_m, 3), else_=0) + case((sector_m, 2), else_=0) + case((desc_m, 1), else_=0)
    if sector:
        stmt = stmt.where(func.lower(BusinessProfile.sector) == sector.strip().lower())
    if tier:
        stmt = stmt.where(BusinessProfile.tier == tier)
    if verified:
        stmt = stmt.where(BusinessProfile.badge == verified)
    if business_type:
        stmt = stmt.where(BusinessProfile.business_type == business_type)
    if min_revenue is not None:
        stmt = stmt.where(fr.revenue >= min_revenue)
    if max_revenue is not None:
        stmt = stmt.where(fr.revenue <= max_revenue)
    if min_growth is not None:
        stmt = stmt.where(fr.growth_rate >= min_growth)
    if max_growth is not None:
        stmt = stmt.where(fr.growth_rate <= max_growth)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    col = {"revenue": fr.revenue, "trust_score": BusinessProfile.trust_score, "date": BusinessProfile.created_at,
           "growth": fr.growth_rate, "name": func.lower(BusinessProfile.name)}.get(sort)
    if sort == "rank":
        # best rank first when descending; unranked businesses always last
        score = BusinessProfile.tier_score
        tier_no = case(TIER_ORDER, value=BusinessProfile.tier, else_=9)
        keys = ([tier_no.asc(), score.desc().nulls_last()] if order == "desc" else [score.is_(None), tier_no.desc(), score.asc()])
    elif sort == "relevance":
        keys = ([relevance.desc()] if relevance is not None else []) + [BusinessProfile.trust_score.desc().nulls_last()]
    else:
        keys = [col.asc().nulls_last() if order == "asc" else col.desc().nulls_last()]
    rows = db.execute(stmt.order_by(*keys, BusinessProfile.id.asc()).offset(params.offset).limit(params.size)).all()
    ranks = ranking.positions(db, [bp.id for bp, _, _ in rows])
    items = [{**business_out(bp, full=False, include_financials=False), "tier_score": bp.tier_score,
              "rank_position": ranks.get(bp.id, {}).get("position")} for bp, _, _ in rows]
    return {"items": items, "total": total, "count": total, "page": params.page, "size": params.size}


def _search_investors(db, user: User, q, sector, params):
    # BR-7: investor profiles are visible only to verified businesses and admins.
    if user.role == "business":
        from app.database.models import BusinessProfile as BP
        bp = db.scalar(select(BP).where(BP.user_id == user.id))
        if not bp or bp.badge != "verified":
            raise forbidden("Investor profiles are visible only to verified businesses")
    elif user.role != "admin":
        raise forbidden("Investors cannot search other investors")
    stmt = select(InvestorProfile)
    if user.role != "admin":
        stmt = stmt.where(InvestorProfile.visibility != "hidden")
    if q and q.strip():
        pat = f"%{_escape_like(q.strip().lower())}%"
        stmt = stmt.where(or_(func.lower(InvestorProfile.display_name).like(pat, escape=ESC),
                              func.lower(func.coalesce(InvestorProfile.organization, "")).like(pat, escape=ESC)))
    if sector:
        stmt = stmt.where(InvestorProfile.id.in_(select(InvestorSector.investor_id).where(func.lower(InvestorSector.sector) == sector.strip().lower())))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(func.lower(InvestorProfile.display_name), InvestorProfile.id).offset(params.offset).limit(params.size)).all()
    return {"items": [investor_out(i, full=user.role == "admin") for i in rows], "total": total, "count": total,
            "page": params.page, "size": params.size}


@router.get("/sectors")
def list_sectors(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Distinct sectors present in real data (for filter dropdowns)."""
    rows = db.scalars(select(BusinessProfile.sector).distinct().order_by(BusinessProfile.sector)).all()
    return {"items": rows}
