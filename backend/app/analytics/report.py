"""Fundability Diagnostic Report PDF (FR-9.6) built only from stored data."""
from __future__ import annotations

import io
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def missing_fields(business, records) -> list[str]:
    miss = [f for f in ("name", "sector", "year_established", "funding_sought", "business_type") if not getattr(business, f, None)]
    if not records:
        miss.append("financial_records")
    return miss


def _money(v):
    return "-" if v is None else f"PKR {float(v):,.0f}"


def build_pdf(business, records, analytics: dict) -> bytes:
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
    recs = recommendations(a, business)
    if recs:
        el += [Spacer(1, 12), Paragraph("Improvement areas", ss["Heading2"])] + [Paragraph(f"&bull; {t}", ss["Normal"]) for t in recs]
    model = a.get("model") or {}
    el += [Spacer(1, 18), Paragraph(
        f"Model: {model.get('version') or 'n/a'}; trained on: {model.get('trained_on') or 'n/a'}. "
        "Figures are computed from data stored on VentureBridge and are decision support only, not investment advice.", ss["Italic"])]
    doc.build(el)
    return buf.getvalue()


def recommendations(a: dict, business) -> list[str]:
    out = []
    if business.badge != "verified":
        out.append("Complete document verification to earn the Verified badge and become eligible for tiering and recommendations.")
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
