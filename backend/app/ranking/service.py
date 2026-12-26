"""Ranking service: recompute and persist tiers with history (FR-6.x) and answer ranking queries."""
from __future__ import annotations

from datetime import date

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.ranking.tiering import TIER_DESCRIPTIONS as TIER_DESCRIPTIONS_, TIER_ORDER, TierConfig, assign_tier, cagr, next_step, suggestions


def tier_inputs(db: Session, business) -> dict:
    import app.database.models as m

    recs = list(db.scalars(select(m.FinancialRecord).where(m.FinancialRecord.business_id == business.id)
                           .order_by(m.FinancialRecord.year)).all())
    revenues = [(r.year, float(r.revenue)) for r in recs if r.revenue is not None]
    growth = cagr(revenues)
    if growth is None and recs and recs[-1].growth_rate is not None:
        growth = float(recs[-1].growth_rate) / 100.0  # stored as percent
    # Every star rating counts (BR-10), whether or not it came with a written review. Counting
    # approved written reviews instead let approving one review lower a tier.
    n_ratings = business.rating_count or 0
    return {"badge": business.badge, "latest_revenue": revenues[-1][1] if revenues else None, "revenue_cagr": growth,
            "age_years": max(0, date.today().year - int(business.year_established)) if business.year_established else None,
            "trust_score": business.trust_score,
            "average_rating": float(business.average_rating) if business.average_rating is not None else None,
            "review_count": int(n_ratings), "years_of_data": len(revenues)}


# FR-6.5 re-tiering events (financial data or Trust Score changes) plus BR-10 ratings
# and admin overrides. Every event recomputes the tier; financial events also run
# the Algorithm 6 anomaly scan.
RETIER_EVENTS = ("financial_created", "financial_updated", "financial_deleted", "profile_updated",
                 "trust_score_changed", "verification_override", "review_approved", "review_rejected", "rating_submitted")
FINANCIAL_EVENTS = ("financial_created", "financial_updated", "financial_deleted")


def on_event(db: Session, business_id: int, event: str) -> dict:
    if event not in RETIER_EVENTS:
        raise ValueError(f"unknown re-tier event: {event}")
    alerts = []
    if event in FINANCIAL_EVENTS:
        from app.verification.anomaly import scan_business
        alerts = scan_business(db, business_id)
    result = recompute_tier(db, business_id, reason=event)
    result["fraud_alerts"] = alerts
    return result


def recompute_tier(db: Session, business_id: int, reason: str | None = None, only_if_changed: bool = False) -> dict:
    import app.database.models as m

    db.flush()
    business = db.get(m.BusinessProfile, business_id)
    if business is None:
        raise ValueError("business not found")
    inputs = tier_inputs(db, business)
    result = assign_tier(**inputs, cfg=TierConfig.from_env())
    previous, previous_score = business.tier, business.tier_score
    # A score is only used for ranking positions when there is at least one year of figures.
    ranked_score = result["score"] if inputs["years_of_data"] else None
    changed = previous != result["tier"] or previous_score != ranked_score
    business.tier = result["tier"]
    business.tier_score = ranked_score
    if changed or not only_if_changed:
        db.add(m.TierRecord(business_id=business_id, tier=result["tier"], score=ranked_score,
                            inputs={"inputs": inputs, "components": result["components"], "reasons": result["reasons"],
                                    "previous_tier": previous, "previous_score": previous_score, "trigger": reason}))
    db.flush()
    result.update(previous_tier=previous, changed=changed)
    return result


def recompute_all(db: Session) -> dict:
    """Refresh every business: ages change with the calendar and settings can change."""
    import app.database.models as m

    ids = db.scalars(select(m.BusinessProfile.id).order_by(m.BusinessProfile.id)).all()
    changed = sum(1 for i in ids if recompute_tier(db, i, reason="scheduled", only_if_changed=True)["changed"])
    return {"businesses": len(ids), "changed": changed}


def _ranked_subquery():
    """id, position, sector_position over every rankable business."""
    import app.database.models as m

    B = m.BusinessProfile
    order = (case(TIER_ORDER, value=B.tier, else_=9), B.tier_score.desc(), B.trust_score.desc(), B.year_established, B.id)
    return (select(B.id.label("business_id"), func.row_number().over(order_by=order).label("position"),
                   func.row_number().over(partition_by=func.lower(B.sector), order_by=order).label("sector_position"))
            .where(B.badge == "verified", B.tier.is_not(None), B.tier_score.is_not(None))
            .subquery())


def positions(db: Session, business_ids: list[int] | None = None) -> dict[int, dict]:
    ranked = _ranked_subquery()
    stmt = select(ranked)
    if business_ids is not None:
        stmt = stmt.where(ranked.c.business_id.in_(business_ids))
    return {r.business_id: {"position": r.position, "sector_position": r.sector_position} for r in db.execute(stmt)}


def total_ranked(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(_ranked_subquery())) or 0


def leaderboard(db: Session, *, sector: str | None, tier: str | None, offset: int, limit: int) -> dict:
    import app.database.models as m

    B = m.BusinessProfile
    ranked = _ranked_subquery()
    stmt = select(B, ranked.c.position, ranked.c.sector_position).join(ranked, ranked.c.business_id == B.id)
    if sector:
        stmt = stmt.where(func.lower(B.sector) == sector.strip().lower())
    if tier:
        stmt = stmt.where(B.tier == tier)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(stmt.order_by(ranked.c.position).offset(offset).limit(limit)).all()
    return {"total": total, "total_ranked": total_ranked(db), "items": [
        {"business_id": b.id, "name": b.name, "sector": b.sector, "city": b.city, "business_type": b.business_type,
         "tier": b.tier, "score": b.tier_score, "trust_score": b.trust_score, "average_rating": b.average_rating,
         "rating_count": b.rating_count, "position": p, "sector_position": sp} for b, p, sp in rows]}


def detail(db: Session, business, *, include_advice: bool) -> dict:
    """Current score, position, factor breakdown, history and (for the owner) what to improve."""
    cfg = TierConfig.from_env()
    inputs = tier_inputs(db, business)
    current = assign_tier(**inputs, cfg=cfg)
    hist = history(db, business.id)
    pos = positions(db, [business.id]).get(business.id, {})
    eligibility = ("Ranked" if pos else "Unranked: only Verified businesses are ranked" if business.badge != "verified"
                   else "Not ranked yet: add at least one year of financial data" if not inputs["years_of_data"]
                   else "Ranking is being calculated")
    out = {"business_id": business.id, "tier": business.tier, "badge": business.badge,
           "current": hist[0] if hist else None, "history": hist,
           "score": current["score"] if inputs["years_of_data"] else None, "position": pos.get("position"), "sector_position": pos.get("sector_position"),
           "total_ranked": total_ranked(db), "eligibility": eligibility,
           "breakdown": current["breakdown"], "missing": current["missing"], "reasons": current["reasons"],
           "description": TIER_DESCRIPTIONS_.get(business.tier or ""),
           "years_of_data": inputs["years_of_data"],
           "thresholds": {"tier_1": cfg.tier1_score, "tier_1_years": cfg.tier1_years, "tier_2": cfg.tier2_score,
                          "min_years": cfg.min_years}}
    if include_advice:
        out["next_tier"] = next_step(business.tier, out["score"], inputs["years_of_data"], cfg)
        out["suggestions"] = suggestions(current["breakdown"], cfg)
    return out


def history(db: Session, business_id: int, limit: int = 50) -> list[dict]:
    import app.database.models as m

    rows = db.scalars(select(m.TierRecord).where(m.TierRecord.business_id == business_id)
                      .order_by(m.TierRecord.computed_at.desc(), m.TierRecord.id.desc()).limit(limit)).all()
    return [{"tier": r.tier, "score": r.score, "reasons": (r.inputs or {}).get("reasons", []),
             "previous_tier": (r.inputs or {}).get("previous_tier"), "trigger": (r.inputs or {}).get("trigger"),
             "computed_at": r.computed_at} for r in rows]
