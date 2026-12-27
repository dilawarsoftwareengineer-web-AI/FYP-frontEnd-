"""Recommendation service: Algorithm 1 over Verified businesses, cached per investor."""
from __future__ import annotations

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.recommendation.scoring import Candidate, rank, stage_of


SORTS = ("match", "trust_score", "revenue", "newest", "name")


def compute_recommendations(db: Session, investor_id: int, page: int = 1, size: int = 20, include_dismissed: bool = False,
                            q: str | None = None, sort: str = "match", order: str = "desc") -> dict:
    import app.database.models as m

    # Row lock: concurrent requests for one investor would otherwise both delete and re-insert the cached
    # rows below and collide on uq_recommendation_pair (HTTP 500). Held until the commit.
    inv = db.get(m.InvestorProfile, investor_id, with_for_update=True)
    if inv is None:
        raise ValueError("investor not found")
    businesses = db.scalars(select(m.BusinessProfile).where(m.BusinessProfile.badge == "verified")).all()
    year = date.today().year
    cands = [Candidate(b.id, " ".join(filter(None, [b.sector, b.sector, b.description or ""])),
                       stage_of(b.business_type, year - int(b.year_established)), float(b.funding_sought), b.trust_score)
             for b in businesses]
    sectors = [s.sector for s in inv.sectors]
    investor_text = " ".join(filter(None, sectors + sectors + [inv.interest_text or ""]))
    rows = rank(investor_text, inv.stages, float(inv.ticket_min), float(inv.ticket_max), cands)

    db.execute(delete(m.Recommendation).where(m.Recommendation.investor_id == investor_id))
    for r in rows:
        db.add(m.Recommendation(investor_id=investor_id, business_id=r["business_id"], sector_sim=r["sector_sim"],
                                stage_match=r["stage_match"], amount_compat=r["amount_compat"], score=r["score"],
                                explanation={"reasons": r["explanation"], "stage": r["stage"]}))
    db.commit()

    by_id = {b.id: b for b in businesses}
    from app.engagement.models import RecommendationFeedback
    feedback = {f.business_id: f.status for f in db.scalars(select(RecommendationFeedback).where(
        RecommendationFeedback.investor_id == investor_id))}
    if not include_dismissed:
        rows = [r for r in rows if feedback.get(r["business_id"]) != "dismissed"]
    # Searching and sorting only change what is shown; the ranking and match score above are unchanged.
    if q and q.strip():
        term = q.strip().lower()
        rows = [r for r in rows if term in f"{by_id[r['business_id']].name} {by_id[r['business_id']].sector}".lower()]
    latest = {i: max(b.financial_records, key=lambda f: f.year, default=None) for i, b in by_id.items()}
    if sort != "match":
        value = {"trust_score": lambda i: by_id[i].trust_score, "newest": lambda i: by_id[i].created_at,
                 "revenue": lambda i: latest[i].revenue if latest[i] else None, "name": lambda i: by_id[i].name.lower()}[sort]
        known = [r for r in rows if value(r["business_id"]) is not None]
        known.sort(key=lambda r: value(r["business_id"]), reverse=order == "desc")
        rows = known + [r for r in rows if value(r["business_id"]) is None]
    elif order == "asc":
        rows = rows[::-1]
    page, size = max(1, page), max(1, min(100, size))
    items = []
    for r in rows[(page - 1) * size: page * size]:
        b = by_id[r["business_id"]]
        f = latest[b.id]
        items.append({**r, "latest_year": f.year if f else None, "latest_revenue": float(f.revenue) if f else None,
                      "latest_growth_rate": float(f.growth_rate) if f and f.growth_rate is not None else None, "name": b.name, "sector": b.sector, "tier": b.tier, "badge": b.badge,
                      "funding_sought": float(b.funding_sought), "city": b.city,
                      "average_rating": b.average_rating, "rating_count": b.rating_count,
                      "feedback": feedback.get(r["business_id"])})
    return {"items": items, "total": len(rows), "page": page, "size": size,
            "weights": {"sector_similarity": 0.5, "stage_match": 0.3, "amount_compatibility": 0.2}}
