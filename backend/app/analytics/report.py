"""Fundability Diagnostic Report PDF (FR-9.6, BR-11, FR-10.5) built only from stored data."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from statistics import median

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import BusinessProfile, FinancialRecord
from app.visualization.service import chart_data, chart_png

# metric key -> (label, format, action when below the peer median)
PEER_METRICS = {
    "revenue": ("Latest annual revenue", "money", "Grow revenue"),
    "growth_rate": ("Revenue growth %", "pct", "Improve year-on-year revenue growth"),
    "profit_margin": ("Profit margin %", "pct", "Improve profit margin"),
    "customers": ("Customers", "int", "Grow the customer base"),
    "trust_score": ("Trust Score", "int", "Raise the Trust Score by re-uploading clearer, matching documents"),
}


def _values(business, records) -> dict:
    last = records[-1] if records else None
    out = {k: (None if last is None or getattr(last, k) is None else float(getattr(last, k)))
           for k in ("revenue", "growth_rate", "profit_margin", "customers")}
    out["trust_score"] = None if business.trust_score is None else float(business.trust_score)
    return out


def peer_benchmark(db: Session, business, records) -> dict:
    """Compare against the median of *verified* businesses in the same sector (BR-11)."""
    peers = db.scalars(select(BusinessProfile).where(
        BusinessProfile.id != business.id, BusinessProfile.badge == "verified",
        func.lower(BusinessProfile.sector) == (business.sector or "").lower())).all()
    by_peer: dict[int, list] = {p.id: [] for p in peers}
    if peers:
        for r in db.scalars(select(FinancialRecord).where(FinancialRecord.business_id.in_(by_peer))
                            .order_by(FinancialRecord.year)):
            by_peer[r.business_id].append(r)
    peer_values = [_values(p, by_peer[p.id]) for p in peers]
    own = _values(business, records)
    metrics = []
    for key, (label, fmt, action) in PEER_METRICS.items():
        sample = [v[key] for v in peer_values if v[key] is not None]
        metrics.append({"key": key, "label": label, "format": fmt, "action": action, "own": own[key],
                        "peer_median": median(sample) if sample else None, "sample": len(sample)})
    return {"sector": business.sector, "peer_count": len(peers), "metrics": metrics}


def _fmt(v, kind: str) -> str:
    if v is None:
        return "-"
    return _money(v) if kind == "money" else f"{v:.1f}" if kind == "pct" else f"{v:,.0f}"


def _gap(m: dict) -> float:
    """Relative shortfall against the peer median (0 when at or above it)."""
    if m["own"] is None or m["peer_median"] is None or m["own"] >= m["peer_median"]:
        return 0.0
    return (m["peer_median"] - m["own"]) / max(abs(m["peer_median"]), 1.0)


def missing_fields(business, records) -> list[str]:
    miss = [f for f in ("name", "sector", "year_established", "funding_sought", "business_type") if not getattr(business, f, None)]
    if not records:
        miss.append("financial_records")
    return miss


def _money(v):
    return "-" if v is None else f"PKR {float(v):,.0f}"


def build_pdf(business, records, analytics: dict, benchmark: dict | None = None) -> bytes:
    buf = io.BytesIO()
    ss = getSampleStyleSheet()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"Fundability Diagnostic Report - {business.name}")
    el = [Paragraph("Fundability Diagnostic Report", ss["Title"]),
          Paragraph(f"{business.name} &middot; {business.sector} &middot; generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", ss["Normal"]),
          Spacer(1, 12), Paragraph("Profile", ss["Heading2"])]
    prof = [["Business type", business.business_type], ["Year established", str(business.year_established)],
            ["Funding sought", _money(business.funding_sought)], ["Trust Score", str(business.trust_score if business.trust_score is not None else "-")],
            ["Badge", (business.badge or "-").replace("_", " ").title()], ["Tier", (business.tier or "Unranked").replace("_", " ").title()]]
    el.append(_table(prof))
    el += [Spacer(1, 12), Paragraph("Financial history", ss["Heading2"])]
    rows = [["Year", "Revenue", "Margin %", "Growth %", "Customers", "Monthly expenses", "Cash"]]
    for r in records:
        rows.append([str(r.year), _money(r.revenue), "-" if r.profit_margin is None else f"{float(r.profit_margin):.1f}",
                     "-" if r.growth_rate is None else f"{float(r.growth_rate):.1f}", "-" if r.customers is None else str(r.customers),
                     _money(r.monthly_expenses), _money(r.cash_balance)])
    el.append(_table(rows, header=True))
    el += [Spacer(1, 12), Paragraph("Analytics", ss["Heading2"])]
    a = analytics
    sp = a.get("success_percent")
    an = [["Funding success estimate", f"{sp}%" if sp is not None else "Model not available"],
          ["Risk category", a.get("risk") or "-"], ["Expected ROI", f"{a['expected_roi']}%" if isinstance(a.get("expected_roi"), float) else "Not available"],
          ["Business Health Score", str(a.get("health_score") if a.get("health_score") is not None else "-")],
          ["Runway (months)", str(a.get("runway")) if a.get("runway") is not None else "Not applicable"]]
    el.append(_table(an))
    if benchmark is not None:
        el += [Spacer(1, 12), Paragraph("Sector peer benchmark", ss["Heading2"])]
        if benchmark["peer_count"]:
            el.append(Paragraph(f"Peer group: {benchmark['peer_count']} other verified business(es) in the "
                                f"{benchmark['sector']} sector on VentureBridge. Figures are peer medians.", ss["Normal"]))
            table = [["Metric", "Your business", "Peer median", "Position"]]
            for m in benchmark["metrics"]:
                position = "-" if m["own"] is None or m["peer_median"] is None else (
                    "Below peers" if m["own"] < m["peer_median"] else "At or above peers")
                table.append([m["label"], _fmt(m["own"], m["format"]), _fmt(m["peer_median"], m["format"]), position])
            el.append(_table(table, header=True))
        else:
            el.append(Paragraph(f"Peer group: verified businesses in the {benchmark['sector']} sector. There are none yet, "
                                "so no benchmark is available.", ss["Normal"]))
    if records:
        el += [Spacer(1, 12), Paragraph("Charts", ss["Heading2"])]
        charts = [chart_data(records, "revenue"), chart_data(records, "growth")]
        for money in (True, False):  # profit in PKR and margin % need separate axes
            profit = chart_data(records, "profit")
            profit["series"] = [s for s in profit["series"] if ("PKR" in s["name"]) is money]
            charts.append(profit)
        el += [Image(io.BytesIO(chart_png(c)), width=440, height=220) for c in charts]
    recs = recommendations(a, business, benchmark)
    if recs:
        el += [Spacer(1, 12), Paragraph("Actions to improve fundability (in priority order)", ss["Heading2"])]
        el += [Paragraph(f"{i}. {t}", ss["Normal"]) for i, t in enumerate(recs, start=1)]
    model = a.get("model") or {}
    el += [Spacer(1, 18), Paragraph(
        f"Model: {model.get('version') or 'n/a'}; trained on: {model.get('trained_on') or 'n/a'}. "
        "Figures are computed from data stored on VentureBridge and are decision support only, not investment advice.", ss["Italic"])]
    doc.build(el)
    return buf.getvalue()


def recommendations(a: dict, business, benchmark: dict | None = None) -> list[str]:
    """Priority: verification first, then the largest shortfalls against peers, then health-score gaps."""
    out = []
    if business.badge != "verified":
        out.append("Complete document verification to earn the Verified badge and become eligible for tiering and recommendations.")
    for m in sorted((benchmark or {}).get("metrics", []), key=_gap, reverse=True):
        if _gap(m) > 0:
            out.append(f"{m['action']}: yours is {_fmt(m['own'], m['format'])} against a peer median of "
                       f"{_fmt(m['peer_median'], m['format'])}.")
    comps = a.get("health_components") or {}
    if comps.get("growth", 1) < 0.5:
        out.append("Revenue growth is below 25% year-on-year; growth contributes 35% of the Health Score.")
    if comps.get("customer_growth", 1) < 0.5:
        out.append("Customer growth is below 25%; consider reporting customer counts for each year.")
    if comps.get("stability", 1) < 0.5:
        out.append("Stability is low (profit margin under 10% and/or runway under 9 months).")
    for m in a.get("health_missing_inputs") or []:
        out.append(f"Missing input '{m}' was counted as zero; add it to improve accuracy.")
    return out


def _table(rows, header=False):
    t = Table(rows, hAlign="LEFT")
    style = [("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 9)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2747")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    t.setStyle(TableStyle(style))
    return t
