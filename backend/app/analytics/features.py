"""Feature definition shared by training (backend/ml) and inference (Algorithm 4)."""
from __future__ import annotations

NUMERIC = ["revenue_growth", "profit_margin", "age_years", "trust_score", "average_rating", "ticket_fit"]
CATEGORICAL = ["sector", "stage"]
FEATURES = NUMERIC + CATEGORICAL
FEATURE_LABELS = {"revenue_growth": "Revenue growth", "profit_margin": "Profit margin", "age_years": "Company age",
                  "trust_score": "Trust Score", "average_rating": "Average rating", "ticket_fit": "Investors whose range fits",
                  "sector": "Sector", "stage": "Stage"}
SECTORS = ["fintech", "agritech", "healthtech", "edtech", "ecommerce", "logistics", "manufacturing", "energy", "software", "retail"]
STAGES = ["early", "growth", "established"]


def normalise_sector(s: str | None) -> str:
    s = (s or "").strip().lower().replace(" ", "").replace("-", "")
    return s if s in SECTORS else "other"
