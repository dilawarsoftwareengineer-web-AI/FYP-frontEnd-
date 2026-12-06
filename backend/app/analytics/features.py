"""Feature definition shared by training (backend/ml) and inference (Algorithm 4)."""
from __future__ import annotations

NUMERIC = ["revenue_growth", "profit_margin", "age_years", "trust_score", "average_rating", "ticket_fit"]
CATEGORICAL = ["sector", "stage"]
FEATURES = NUMERIC + CATEGORICAL
SECTORS = ["fintech", "agritech", "healthtech", "edtech", "ecommerce", "logistics", "manufacturing", "energy", "software", "retail"]
STAGES = ["early", "growth", "established"]


def normalise_sector(s: str | None) -> str:
    s = (s or "").strip().lower().replace(" ", "").replace("-", "")
    return s if s in SECTORS else "other"
