"""M-3 Investor profile management (FR-3.1 to FR-3.4, BR-7)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.businesses.service import money, num
from app.core import intelligence
from app.core.audit import audit
from app.core.errors import AppError, forbidden, not_found
from app.database.models import BusinessProfile, InvestorProfile, InvestorSector, PortfolioEntry, User
from app.database.session import get_db
from app.investors.schemas import InvestorProfileIn, PortfolioIn
from app.security.deps import get_current_user, require_role

router = APIRouter(prefix="/api/investors", tags=["investors"])
investor_only = require_role("investor")


def portfolio_out(p: PortfolioEntry) -> dict:
    return {"id": p.id, "company": p.company, "sector": p.sector, "amount": money(p.amount), "roi": num(p.roi), "year": p.year}


def investor_out(ip: InvestorProfile, *, full: bool) -> dict:
    out = {"id": ip.id, "user_id": ip.user_id, "display_name": ip.display_name, "organization": ip.organization, "bio": ip.bio,
           "sectors": ip.sector_list, "stages": ip.stages, "ticket_min": money(ip.ticket_min), "ticket_max": money(ip.ticket_max),
           "currency": "PKR", "portfolio": [portfolio_out(p) for p in ip.portfolio]}
    if full:
        out.update({"visibility": ip.visibility, "interest_text": ip.interest_text, "created_at": ip.created_at.isoformat(),
                    "updated_at": ip.updated_at.isoformat()})
    return out


def own_investor(db: Session, user: User) -> InvestorProfile:
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    if not ip:
        raise AppError(404, "profile_missing", "Create your investor profile first")
    return ip


def can_view_investor(db: Session, viewer: User, ip: InvestorProfile) -> bool:
    """BR-7: visible to Verified businesses (and admins, and the owner)."""
    if viewer.role == "admin" or viewer.id == ip.user_id:
        return True
    if viewer.role == "business" and ip.visibility != "hidden":
        bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == viewer.id))
        return bool(bp and bp.badge == "verified")
    return False


@router.get("/me")
def get_me(user: User = Depends(investor_only), db: Session = Depends(get_db)):
    return investor_out(own_investor(db, user), full=True)


@router.put("/me")
def upsert_me(body: InvestorProfileIn, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    data = body.model_dump(exclude={"sectors"})
    created = ip is None
    if created:
        ip = InvestorProfile(user_id=user.id, **data)
        db.add(ip)
        db.flush()
    else:
        for k, v in data.items():
            setattr(ip, k, v)
    existing = {s.sector.lower(): s for s in ip.sectors}
    wanted = {s.lower(): s for s in body.sectors}
    for key, s in existing.items():
        if key not in wanted:
            ip.sectors.remove(s)
    for key, s in wanted.items():
        if key not in existing:
            ip.sectors.append(InvestorSector(sector=s))
    audit(db, user.id, "investor.profile_created" if created else "investor.profile_updated", "investor_profile", ip.id,
          {"sectors": body.sectors, "stages": body.stages})
    db.commit()
    # FR-5.4: refresh recommendations after a profile update (no-op if engine unavailable).
    intelligence.compute_recommendations(db, ip.id, 1, 20)
    db.commit()
    db.refresh(ip)
    return investor_out(ip, full=True)


@router.get("/me/portfolio")
def list_portfolio(user: User = Depends(investor_only), db: Session = Depends(get_db)):
    return {"items": [portfolio_out(p) for p in own_investor(db, user).portfolio]}


@router.post("/me/portfolio", status_code=201)
def add_portfolio(body: PortfolioIn, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = own_investor(db, user)
    p = PortfolioEntry(investor_id=ip.id, **body.model_dump())
    db.add(p)
    audit(db, user.id, "investor.portfolio_added", "portfolio_entry", None, {"company": body.company})
    db.commit()
    return portfolio_out(p)


@router.put("/me/portfolio/{entry_id}")
def update_portfolio(entry_id: int, body: PortfolioIn, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = own_investor(db, user)
    p = db.get(PortfolioEntry, entry_id)
    if not p or p.investor_id != ip.id:
        raise not_found("Portfolio entry")
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    db.commit()
    return portfolio_out(p)


@router.delete("/me/portfolio/{entry_id}", status_code=204)
def delete_portfolio(entry_id: int, user: User = Depends(investor_only), db: Session = Depends(get_db)):
    ip = own_investor(db, user)
    p = db.get(PortfolioEntry, entry_id)
    if not p or p.investor_id != ip.id:
        raise not_found("Portfolio entry")
    db.delete(p)
    db.commit()


@router.get("/{investor_id}")
def get_investor(investor_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ip = db.get(InvestorProfile, investor_id)
    if not ip:
        raise not_found("Investor")
    if not can_view_investor(db, user, ip):
        raise forbidden("Investor profiles are visible only to verified businesses")
    return investor_out(ip, full=user.role == "admin" or user.id == ip.user_id)
