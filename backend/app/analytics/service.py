"""Analytics service: prediction (Alg. 4), risk (BR-13), expected ROI, Health Score / runway (Alg. 5)."""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import date, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics import metrics, predictor
from app.analytics.features import normalise_sector
from app.analytics.preprocessing import sec_features
from app.core.config import settings
from app.recommendation.scoring import stage_of


logger = logging.getLogger("venturebridge.analytics")


def _f(v):
    return None if v is None else float(v)


def _records(db: Session, business_id: int):
    import app.database.models as m

    return db.scalars(select(m.FinancialRecord).where(m.FinancialRecord.business_id == business_id)
                      .order_by(m.FinancialRecord.year)).all()


def ticket_fit(db: Session, funding: float) -> float:
    import app.database.models as m

    total = db.scalar(select(func.count(m.InvestorProfile.id))) or 0
    if not total:
        return 0.0
    fit = db.scalar(select(func.count(m.InvestorProfile.id)).where(m.InvestorProfile.ticket_min <= funding,
                                                                   m.InvestorProfile.ticket_max >= funding)) or 0
    return fit / total


def figures(b, recs) -> dict:
    """Figures derived from the financial records; shared by every model's feature builder."""
    last, prev = recs[-1], (recs[-2] if len(recs) > 1 else None)
    burn = _f(last.monthly_expenses)
    return {
        "last": last, "prev": prev, "burn": burn,
        "rev_growth": _f(last.growth_rate) / 100 if last.growth_rate is not None else metrics.yoy(_f(last.revenue), _f(prev.revenue) if prev else None),
        "margin": _f(last.profit_margin) / 100 if last.profit_margin is not None else None,
        "cust_growth": metrics.yoy(_f(last.customers), _f(prev.customers)) if prev else None,
        "age": max(0, date.today().year - int(b.year_established)),
        "established": b.business_type == "established",
        "runway": metrics.runway_months(_f(last.cash_balance), burn),
        "funding_total": sum(_f(r.prior_funding) or 0 for r in recs),
        "funding_recorded": any(r.prior_funding is not None for r in recs),
    }


def profile_features(db: Session, b, fig: dict) -> dict:
    """Inputs of the v1 model (app.analytics.features.FEATURES)."""
    n_reviews = b.rating_count or 0
    return {"revenue_growth": fig["rev_growth"] or 0.0, "profit_margin": fig["margin"] or 0.0, "age_years": float(fig["age"]),
            "trust_score": float(b.trust_score or 0), "average_rating": float(b.average_rating) if (b.average_rating and n_reviews >= 3) else 2.5,
            "ticket_fit": ticket_fit(db, float(b.funding_sought)), "sector": normalise_sector(b.sector),
            "stage": stage_of(b.business_type, fig["age"])}


def sec_model_features(b, fig: dict) -> dict:
    """Inputs of the SEC model (preprocessing.SEC_FEATURES); PKR amounts are converted at USD_PKR."""
    rate = settings.usd_pkr
    last, prev, burn = fig["last"], fig["prev"], fig["burn"]

    def usd(v):
        return None if v is None else float(v) / rate

    feats = sec_features(
        revenue=usd(last.revenue), prior_revenue=usd(prev.revenue) if prev else None, net_income=None,
        age_years=fig["age"], funding_sought=usd(b.funding_sought), cash=usd(last.cash_balance),
        annual_costs=None if burn is None else 12 * burn / rate, has_prior_funding=fig["funding_total"] > 0,
        revenue_growth=float("nan") if fig["rev_growth"] is None else fig["rev_growth"],
        profit_margin=float("nan") if fig["margin"] is None else fig["margin"])
    return {k: (None if v != v else round(v, 6)) for k, v in feats.items()}  # JSON has no NaN


def business_analytics(db: Session, business_id: int, store: bool = True) -> dict:
    import app.database.models as m

    b = db.get(m.BusinessProfile, business_id)
    if b is None:
        raise ValueError("business not found")
    recs = _records(db, business_id)
    if not recs:
        return {"business_id": business_id, "business_type": b.business_type, "status": "insufficient_data",
                "message": "Add at least one year of financial data to see analytics.", "success_prob": None,
                "risk": None, "expected_roi": "Not available", "health_score": None, "runway": None}
    fig = figures(b, recs)
    last, rev_growth, margin, established = fig["last"], fig["rev_growth"], fig["margin"], fig["established"]
    burn, runway, funding_total = fig["burn"], fig["runway"], fig["funding_total"]
    health = metrics.health_score(revenue_growth=rev_growth, customer_growth=fig["cust_growth"], margin=margin, runway=runway,
                                  previous_funding=funding_total, established=established)

    _, meta = predictor.load()
    feats = sec_model_features(b, fig) if "log_revenue" in ((meta or {}).get("features") or []) else profile_features(db, b, fig)
    p, meta = predictor.predict_proba(feats)

    rois = db.scalars(select(m.PortfolioEntry.roi).where(func.lower(m.PortfolioEntry.sector) == (b.sector or "").lower(),
                                                        m.PortfolioEntry.roi.is_not(None))).all()
    out = {
        "business_id": business_id, "business_type": b.business_type, "status": "ok",
        "success_prob": round(p, 4) if p is not None else None,
        "success_percent": metrics.round_half_up(100 * p) if p is not None else None,
        "risk": predictor.risk(p, meta) if p is not None else None,
        "model": {"version": meta.get("model_version"), "trained_on": meta.get("dataset"), "synthetic": meta.get("synthetic"),
                  "test_f1": (meta.get("test") or {}).get("f1"), "test_roc_auc": (meta.get("test") or {}).get("roc_auc"),
                  "target": meta.get("target"), "risk_bands": meta.get("risk_bands"), "available": p is not None, "reason": meta.get("reason")},
        "expected_roi": metrics.expected_roi([_f(r) for r in rois]),
        "expected_roi_basis": f"median ROI of {len(rois)} portfolio entries in sector '{b.sector}'" if rois else "no sector benchmark data",
        "health_score": health["health_score"], "health_components": health["components"], "health_missing_inputs": health["missing_inputs"],
        "burn_rate": burn, "runway": round(runway, 1) if runway is not None else None,
        "runway_warning_months": settings.runway_warning_months,
        "runway_warning": runway is not None and runway < settings.runway_warning_months,
        "runway_note": None if runway is not None else "Not applicable (monthly expenses or cash balance not provided)",
        "features": feats, "latest_year": last.year,
        "disclaimer": "Predictions are model estimates for decision support only, not investment advice.",
    }
    out["contributions"] = predictor.explain(feats) if p is not None else []
    if store:
        _store(db, out, meta)
    return out


def _store(db: Session, out: dict, meta: dict) -> None:
    """Keep one history row per distinct set of inputs and model version (not one per page view)."""
    import app.database.models as m

    fingerprint = hashlib.sha256(json.dumps([out["features"], meta.get("model_version"), out["health_score"],
                                             out["expected_roi"]], sort_keys=True, default=str).encode()).hexdigest()
    try:
        last = db.scalar(select(m.Prediction).where(m.Prediction.business_id == out["business_id"])
                         .order_by(m.Prediction.id.desc()).limit(1))
        if last is not None and last.input_hash == fingerprint:
            out["computed_at"] = _iso(last.computed_at)
            return
        row = m.Prediction(business_id=out["business_id"], success_prob=out["success_prob"], risk_category=out["risk"],
                           expected_roi=out["expected_roi"] if isinstance(out["expected_roi"], float) else None,
                           health_score=out["health_score"], model_version=meta.get("model_version"),
                           input_hash=fingerprint, features=out["features"], contributions=out["contributions"])
        db.add(row)
        db.commit()
        out["computed_at"] = _iso(row.computed_at)
    except Exception:  # noqa: BLE001 - history must never break the live figures
        logger.exception("could not store prediction history")
        db.rollback()


def _iso(dt):
    return None if dt is None else (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


def prediction_history(db: Session, business_id: int, limit: int = 30) -> list[dict]:
    import app.database.models as m

    rows = db.scalars(select(m.Prediction).where(m.Prediction.business_id == business_id)
                      .order_by(m.Prediction.id.desc()).limit(limit)).all()
    return [{"id": r.id, "computed_at": _iso(r.computed_at), "success_prob": r.success_prob, "risk": r.risk_category,
             "health_score": r.health_score, "model_version": r.model_version} for r in rows]
