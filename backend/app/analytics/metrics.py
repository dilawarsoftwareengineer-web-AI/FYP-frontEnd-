"""Pure analytics formulas: SRS Algorithm 5 (burn, runway, Health Score) and BR-13 risk."""
from __future__ import annotations

import math
from statistics import median


def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5 + 1e-9))


def runway_months(cash_balance: float | None, monthly_expenses: float | None) -> float | None:
    if cash_balance is None or monthly_expenses is None or monthly_expenses <= 0:
        return None  # not applicable
    return max(0.0, cash_balance) / monthly_expenses


def health_score(*, revenue_growth: float | None, customer_growth: float | None, margin: float | None,
                 runway: float | None, previous_funding: float | None, established: bool) -> dict:
    """Inputs are fractions (0.25 == 25%). Missing inputs count as 0 and are reported."""
    missing = [k for k, v in (("revenue_growth", revenue_growth), ("customer_growth", customer_growth), ("margin", margin)) if v is None]
    g = min(1.0, max(0.0, revenue_growth or 0.0) / 0.5)
    cg = min(1.0, max(0.0, customer_growth or 0.0) / 0.5)
    m_part = min(1.0, max(0.0, margin or 0.0) / 0.20)
    if established:
        st = m_part
    else:
        if runway is None:
            missing.append("runway")
        st = 0.5 * m_part + 0.5 * min(1.0, (runway or 0.0) / 18.0)
    f = 1.0 if (previous_funding or 0) > 0 else 0.3
    score = round_half_up(100 * (0.35 * g + 0.25 * cg + 0.25 * st + 0.15 * f))
    return {"health_score": max(0, min(100, score)),
            "components": {"growth": round(g, 4), "customer_growth": round(cg, 4), "stability": round(st, 4), "funding": f},
            "missing_inputs": missing}


def risk_category(p: float) -> str:
    """BR-13: Low if p >= 0.80; Moderate if 0.50 <= p < 0.80; High otherwise."""
    if p >= 0.80:
        return "Low"
    if p >= 0.50:
        return "Moderate"
    return "High"


def expected_roi(sector_rois: list[float]) -> float | str:
    vals = [float(v) for v in sector_rois if v is not None]
    return round(median(vals), 2) if vals else "Not available"


def yoy(cur: float | None, prev: float | None) -> float | None:
    if cur is None or prev is None or prev <= 0:
        return None
    return (cur - prev) / prev
