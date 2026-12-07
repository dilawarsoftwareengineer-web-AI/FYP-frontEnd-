"""SRS Algorithm 6: anomaly detection for fraud alerts (M-12, FR-12.3, SEC-12, BR-12).

For each metric in {revenue growth, profit margin, revenue per customer} the record
is compared against verified peers of the same sector (all sectors when fewer than
10 peers): |z| > 4 -> High, |z| > 3 -> Medium. A year-on-year revenue change above
300% raises a Medium alert. Alerts are queued for administrators; they never change
a badge automatically.
"""
from __future__ import annotations

import logging
import statistics

logger = logging.getLogger("venturebridge.fraud")

METRICS = ("revenue_growth", "profit_margin", "revenue_per_customer")
MIN_PEERS = 10
Z_HIGH, Z_MEDIUM = 4.0, 3.0
YOY_LIMIT = 3.0  # 300 %


def _f(v):
    return None if v is None else float(v)


def record_metrics(rec, prev=None) -> dict:
    """Metrics of one financial record (growth/margin stored as percent)."""
    out = {}
    growth = _f(getattr(rec, "growth_rate", None))
    if growth is None and prev is not None and _f(prev.revenue):
        growth = (float(rec.revenue) - float(prev.revenue)) / float(prev.revenue) * 100.0
    out["revenue_growth"] = growth
    out["profit_margin"] = _f(getattr(rec, "profit_margin", None))
    cust = getattr(rec, "customers", None)
    out["revenue_per_customer"] = float(rec.revenue) / cust if cust else None
    return out


def zscore_alerts(values: dict, benchmarks: dict) -> list[dict]:
    """benchmarks: metric -> (mean, std). Pure function (lines 1-5)."""
    alerts = []
    for m in METRICS:
        x = values.get(m)
        bench = benchmarks.get(m)
        if x is None or not bench:
            continue
        mu, sigma = bench
        if not sigma:
            continue
        z = (x - mu) / sigma
        if abs(z) > Z_HIGH:
            alerts.append({"metric": m, "value": x, "zscore": round(z, 3), "severity": "high"})
        elif abs(z) > Z_MEDIUM:
            alerts.append({"metric": m, "value": x, "zscore": round(z, 3), "severity": "medium"})
    return alerts


def yoy_alert(rev, prev_rev) -> dict | None:
    """Line 6: year-on-year revenue change above 300 %."""
    if rev is None or not prev_rev:
        return None
    change = (float(rev) - float(prev_rev)) / abs(float(prev_rev))
    if change > YOY_LIMIT:
        return {"metric": "revenue_yoy_change", "value": round(change * 100, 2), "zscore": None, "severity": "medium"}
    return None


def benchmarks_from(peer_values: list[dict]) -> dict:
    out = {}
    for m in METRICS:
        xs = [p[m] for p in peer_values if p.get(m) is not None]
        if len(xs) >= 2:
            out[m] = (statistics.fmean(xs), statistics.pstdev(xs))
    return out


def _peer_values(db, business, exclude_id):
    """Latest-record metrics of verified peers, same sector unless < MIN_PEERS."""
    from sqlalchemy import select
    import app.database.models as m

    def collect(sector):
        q = select(m.BusinessProfile).where(m.BusinessProfile.badge == "verified", m.BusinessProfile.id != exclude_id)
        if sector is not None:
            q = q.where(m.BusinessProfile.sector == sector)
        vals = []
        for b in db.scalars(q).all():
            recs = sorted(b.financial_records or [], key=lambda r: r.year)
            if recs:
                vals.append(record_metrics(recs[-1], recs[-2] if len(recs) > 1 else None))
        return vals

    peers = collect(business.sector)
    scope = "sector"
    if len(peers) < MIN_PEERS:
        peers, scope = collect(None), "all_sectors"
    return peers, scope


def scan_business(db, business_id: int) -> list[dict]:
    """Run Algorithm 6 on the latest financial record; store new alerts (deduplicated)."""
    from sqlalchemy import select
    import app.database.models as m

    b = db.get(m.BusinessProfile, business_id)
    if b is None:
        return []
    # Query directly: the ORM relationship may be stale within the request that just saved a record.
    db.flush()
    recs = list(db.scalars(select(m.FinancialRecord).where(m.FinancialRecord.business_id == b.id)
                           .order_by(m.FinancialRecord.year)).all())
    if not recs:
        return []
    rec, prev = recs[-1], (recs[-2] if len(recs) > 1 else None)
    peers, scope = _peer_values(db, b, b.id)
    alerts = zscore_alerts(record_metrics(rec, prev), benchmarks_from(peers)) if len(peers) >= 2 else []
    y = yoy_alert(rec.revenue, prev.revenue if prev else None)
    if y:
        alerts.append(y)
    stored = []
    for a in alerts:
        exists = db.scalar(select(m.FraudAlert.id).where(
            m.FraudAlert.business_id == b.id, m.FraudAlert.financial_record_id == rec.id,
            m.FraudAlert.metric == a["metric"], m.FraudAlert.status == "open").limit(1))
        if exists:
            continue
        db.add(m.FraudAlert(business_id=b.id, financial_record_id=rec.id, metric=a["metric"], value=a["value"],
                            zscore=a["zscore"], severity=a["severity"],
                            details={"year": rec.year, "peer_scope": scope, "peer_count": len(peers), "algorithm": "SRS Alg. 6"}))
        stored.append(a)
    if stored:
        try:
            from app.core.audit import audit
            audit(db, None, "fraud.alerts_raised", "business", b.id, {"alerts": stored})
        except Exception:  # noqa: BLE001
            logger.exception("audit write failed")
        db.flush()
    return stored
