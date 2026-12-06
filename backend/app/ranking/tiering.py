"""Pure tier assignment (SRS Algorithm 3, BR-6, BR-10). Defaults are configurable."""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class TierConfig:
    revenue_cap: float = 50_000_000.0   # R <- min(1, revenue / 50M)
    growth_cap: float = 0.5             # G <- min(1, max(0, CAGR) / 0.5)
    age_cap_years: float = 5.0          # Ag <- min(1, age / 5)
    w_revenue: float = 0.35
    w_growth: float = 0.30
    w_age: float = 0.15
    w_trust: float = 0.10
    w_rating: float = 0.10
    min_reviews: int = 3                # BR-10
    neutral_rating: float = 0.5
    tier1_score: float = 0.70
    tier1_years: int = 3
    tier2_score: float = 0.40
    min_years: int = 2

    @classmethod
    def from_env(cls) -> "TierConfig":
        kw = {}
        for k, v in asdict(cls()).items():
            env = os.getenv(f"TIER_{k.upper()}")
            if env is not None:
                kw[k] = type(v)(env)
        return cls(**kw)


def cagr(revenues_by_year: list[tuple[int, float]]) -> float | None:
    """Compound annual growth of revenue from first to last year (None if undefined)."""
    pts = sorted((y, float(r)) for y, r in revenues_by_year if r is not None)
    if len(pts) < 2:
        return None
    (y0, r0), (y1, r1) = pts[0], pts[-1]
    if r0 <= 0 or y1 <= y0 or r1 < 0:
        return None
    return (r1 / r0) ** (1.0 / (y1 - y0)) - 1.0


def assign_tier(*, badge: str, latest_revenue: float, revenue_cagr: float | None, age_years: float, trust_score: float | None,
                average_rating: float | None, review_count: int, years_of_data: int, cfg: TierConfig | None = None) -> dict:
    cfg = cfg or TierConfig()
    if badge != "verified":
        return {"tier": None, "label": "Unranked", "score": None, "components": {},
                "reasons": ["Business is not Verified (BR-6), so it is Unranked"]}
    R = min(1.0, max(0.0, latest_revenue) / cfg.revenue_cap)
    G = min(1.0, max(0.0, revenue_cagr or 0.0) / cfg.growth_cap)
    Ag = min(1.0, max(0.0, age_years) / cfg.age_cap_years)
    Tr = max(0.0, min(100.0, trust_score or 0.0)) / 100.0
    Q = (average_rating or 0.0) / 5.0 if review_count >= cfg.min_reviews else cfg.neutral_rating
    TS = cfg.w_revenue * R + cfg.w_growth * G + cfg.w_age * Ag + cfg.w_trust * Tr + cfg.w_rating * Q
    comps = {"R": round(R, 4), "G": round(G, 4), "Ag": round(Ag, 4), "Tr": round(Tr, 4), "Q": round(Q, 4)}
    reasons = [f"Tier score {TS:.3f} = {cfg.w_revenue}*R({R:.2f}) + {cfg.w_growth}*G({G:.2f}) + {cfg.w_age}*Ag({Ag:.2f}) + "
               f"{cfg.w_trust}*Tr({Tr:.2f}) + {cfg.w_rating}*Q({Q:.2f})"]
    if review_count < cfg.min_reviews:
        reasons.append(f"Fewer than {cfg.min_reviews} reviews: neutral rating factor {cfg.neutral_rating} used (BR-10)")
    if years_of_data < cfg.min_years:
        tier = "tier_3"
        reasons.append(f"Only {years_of_data} year(s) of financial data (< {cfg.min_years}): capped at Tier 3")
    elif TS >= cfg.tier1_score and years_of_data >= cfg.tier1_years:
        tier = "tier_1"
        reasons.append(f"Score >= {cfg.tier1_score} with {years_of_data} years of data: Tier 1")
    elif TS >= cfg.tier2_score:
        tier = "tier_2"
        if TS >= cfg.tier1_score:
            reasons.append(f"Score qualifies for Tier 1 but fewer than {cfg.tier1_years} years of data: Tier 2")
        else:
            reasons.append(f"Score >= {cfg.tier2_score}: Tier 2")
    else:
        tier = "tier_3"
        reasons.append(f"Score below {cfg.tier2_score}: Tier 3")
    return {"tier": tier, "label": tier.replace("tier_", "Tier "), "score": round(TS, 4), "components": comps, "reasons": reasons}
