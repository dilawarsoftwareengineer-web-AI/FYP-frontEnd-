"""Comparison PDF built only from stored values; missing values are shown as '-', never estimated."""
from __future__ import annotations

import io
from datetime import datetime, timezone

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.analytics.report import _money, _table


def _pct(v) -> str:
    return "-" if v is None else f"{float(v):.1f}%"


def build_compare_pdf(rows: list[dict]) -> bytes:
    buf = io.BytesIO()
    ss = getSampleStyleSheet()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), title="Business comparison")
    el = [Paragraph("Business comparison", ss["Title"]),
          Paragraph(f"{len(rows)} businesses &middot; generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", ss["Normal"]),
          Spacer(1, 12)]
    header = ["Metric"] + [r["business"].name for r in rows]

    def line(label, fn):
        return [label] + [fn(r) for r in rows]

    table = [header,
             line("Sector", lambda r: r["business"].sector or "-"),
             line("Badge", lambda r: (r["business"].badge or "-").replace("_", " ").title()),
             line("Trust Score", lambda r: "-" if r["business"].trust_score is None else str(r["business"].trust_score)),
             line("Tier", lambda r: (r["business"].tier or "Unranked").replace("_", " ").title()),
             line("Funding sought", lambda r: _money(r["business"].funding_sought)),
             line("Latest revenue", lambda r: _money(r["latest"].revenue) if r["latest"] else "-"),
             line("Revenue year", lambda r: str(r["latest"].year) if r["latest"] else "-"),
             line("Growth rate", lambda r: _pct(r["latest"].growth_rate) if r["latest"] else "-"),
             line("Profit margin", lambda r: _pct(r["latest"].profit_margin) if r["latest"] else "-"),
             line("Match score", lambda r: "-" if r["match_score"] is None else f"{r['match_score'] * 100:.0f}%")]
    el.append(_table(table, header=True))
    el += [Spacer(1, 18), Paragraph("Values are read from data stored on VentureBridge; '-' means the value is not available. "
                                    "Match score is your latest stored recommendation score. Decision support only, not investment advice.",
                                    ss["Italic"])]
    doc.build(el)
    return buf.getvalue()
