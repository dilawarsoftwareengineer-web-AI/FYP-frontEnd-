"""PII redaction and allowlisted context for the assistant (SEC-8, FR-9.8)."""
from __future__ import annotations

import re

_PATTERNS = [
    (re.compile(r"\b\d{5}-?\d{7}-?\d\b"), "[CNIC]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[EMAIL]"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[CARD]"),
    (re.compile(r"\bPK\d{2}[A-Z]{4}\d{16}\b", re.I), "[IBAN]"),
    (re.compile(r"(?:\+92|0092|\b0)3\d{2}[ -]?\d{7}\b"), "[PHONE]"),
    (re.compile(r"\+\d[\d ()-]{8,}\d"), "[PHONE]"),
]

BUSINESS_FIELDS = ("name", "sector", "business_type", "year_established", "funding_sought", "trust_score", "badge", "tier", "city")
FINANCIAL_FIELDS = ("year", "revenue", "profit_margin", "growth_rate", "customers", "monthly_expenses", "cash_balance")


def redact(text: str) -> str:
    out = text or ""
    for pat, repl in _PATTERNS:
        out = pat.sub(repl, out)
    return out


def _clean(v):
    try:
        from decimal import Decimal
        if isinstance(v, Decimal):
            return float(v)
    except ImportError:  # pragma: no cover
        pass
    return v


def business_context(business, records) -> dict:
    """Only allowlisted, non-identifying fields. Never CNIC, owner name, email or documents."""
    ctx = {k: _clean(getattr(business, k, None)) for k in BUSINESS_FIELDS}
    ctx["financials"] = [{k: _clean(getattr(r, k, None)) for k in FINANCIAL_FIELDS} for r in list(records)[-5:]]
    return ctx
