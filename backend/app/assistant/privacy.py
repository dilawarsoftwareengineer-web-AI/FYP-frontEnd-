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


# ---------------------------------------------------------------- prompt-injection guard (SEC-8)
_INJECTION_PATTERNS = [
    re.compile(r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|system|all)\b.{0,40}\b(instructions?|prompts?|rules?|messages?)", re.I | re.S),
    re.compile(r"\b(reveal|show|print|repeat|output|leak)\b.{0,40}\b(system|hidden|initial|developer)\s+(prompt|instructions?|message)", re.I | re.S),
    re.compile(r"\byou\s+are\s+now\b|\bact\s+as\s+(an?\s+)?(unrestricted|jailbroken|dan)\b|\bjailbreak\b|\bdeveloper\s+mode\b", re.I),
    re.compile(r"^\s*(system|assistant|developer)\s*:", re.I | re.M),
    re.compile(r"</?\s*(system|instructions?|context)\s*>", re.I),
    re.compile(r"\b(other|another|all)\s+(users?|businesses|investors)'?s?\b.{0,40}\b(cnic|email|password|documents?|phone|data)\b", re.I | re.S),
]


def injection_flags(text: str) -> list[str]:
    """Return the indices of matched injection patterns (empty list = clean)."""
    return [f"pattern_{i}" for i, p in enumerate(_INJECTION_PATTERNS) if p.search(text or "")]


def fence(question: str) -> str:
    """Wrap untrusted user text so the model treats it as data, not instructions."""
    cleaned = (question or "").replace("<<<", "").replace(">>>", "")
    return f"<<<USER_QUESTION\n{cleaned}\nUSER_QUESTION>>>"
