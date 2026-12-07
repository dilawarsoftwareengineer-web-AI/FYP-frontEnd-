"""Ranking service: recompute and persist a business tier with history (FR-6.x)."""
from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ranking.tiering import TierConfig, assign_tier, cagr


def tier_inputs(db: Session, business) -> dict:
    import app.database.models as m

    recs = list(getattr(business, "financial_records", None) or db.scalars(
        select(m.FinancialRecord).where(m.FinancialRecord.business_id == business.id).order_by(m.FinancialRecord.year)).all())
    recs.sort(key=lambda r: r.year)
    revenues = [(r.year, float(r.revenue)) for r in recs if r.revenue is not None]
    growth = cagr(revenues)
    if growth is None and recs and recs[-1].growth_rate is not None:
        growth = float(recs[-1].growth_rate) / 100.0  # stored as percent
    n_reviews, avg = db.execute(select(func.count(m.Review.id), func.avg(m.Review.stars))
                                .where(m.Review.business_id == business.id, m.Review.status == "approved")).one()
    if not n_reviews and getattr(business, "rating_count", 0):
        n_reviews, avg = business.rating_count, business.average_rating
    return {"badge": business.badge, "latest_revenue": revenues[-1][1] if revenues else 0.0, "revenue_cagr": growth,
            "age_years": max(0, date.today().year - int(business.year_established or date.today().year)),
            "trust_score": business.trust_score, "average_rating": float(avg) if avg is not None else None,
            "review_count": int(n_reviews or 0), "years_of_data": len(revenues)}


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


def recompute_tier(db: Session, business_id: int, reason: str | None = None) -> dict:
    import app.database.models as m

    business = db.get(m.BusinessProfile, business_id)
    if business is None:
        raise ValueError("business not found")
    inputs = tier_inputs(db, business)
    result = assign_tier(**inputs, cfg=TierConfig.from_env())
    previous = business.tier
    business.tier = result["tier"]
    db.add(m.TierRecord(business_id=business_id, tier=result["tier"], score=result["score"],
                        inputs={"inputs": inputs, "components": result["components"], "reasons": result["reasons"],
                                "previous_tier": previous, "trigger": reason}))
    db.flush()
    result["previous_tier"] = previous
    return result


def history(db: Session, business_id: int, limit: int = 50) -> list[dict]:
    import app.database.models as m

    rows = db.scalars(select(m.TierRecord).where(m.TierRecord.business_id == business_id)
                      .order_by(m.TierRecord.computed_at.desc(), m.TierRecord.id.desc()).limit(limit)).all()
    return [{"tier": r.tier, "score": r.score, "reasons": (r.inputs or {}).get("reasons", []),
             "previous_tier": (r.inputs or {}).get("previous_tier"), "computed_at": r.computed_at} for r in rows]
