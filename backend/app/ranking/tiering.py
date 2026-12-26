"""Pure tier assignment and ranking rules (SRS Algorithm 3, BR-6, BR-10). Defaults are configurable.

Composite score TS = sum(weight_i * factor_i), every factor on 0-1:
  R  revenue      min(1, latest revenue / revenue_cap)
  G  growth       min(1, max(0, revenue CAGR) / growth_cap)
  Ag age          min(1, years since establishment / age_cap_years)
  Tr trust        Trust Score / 100
  Q  rating       average stars / 5 when at least min_reviews ratings exist, else neutral_rating (BR-10)

Missing data is never read as zero: an unavailable factor is left out and the
remaining weights are re-normalised to sum to 1. The result lists what was missing.
A business with fewer than min_years of financial data is capped at Tier 3.

Ranking order (all Verified businesses with financial data): better tier first,
then higher TS, then higher Trust Score, then older business, then lower id.
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass

WEIGHTS = ("w_revenue", "w_growth", "w_age", "w_trust", "w_rating")
TIER_ORDER = {"tier_1": 1, "tier_2": 2, "tier_3": 3}
TIER_DESCRIPTIONS = {
    "tier_1": "Established performance: strong composite score backed by at least three years of figures.",
    "tier_2": "Developing performance: a solid composite score with at least two years of figures.",
    "tier_3": "Early stage or limited evidence: a lower composite score or fewer than two years of figures.",
}
FACTOR_LABELS = {"R": "Revenue", "G": "Revenue growth", "Ag": "Business age", "Tr": "Trust Score", "Q": "Investor rating"}
ADVICE = {
    "R": "Record your latest revenue; the factor rises until revenue reaches PKR {revenue_cap:,.0f}.",
    "G": "Sustained revenue growth raises this factor until compound yearly growth reaches {growth_pct:.0f}%.",
    "Ag": "This rises on its own as the business ages, up to {age_cap:.0f} years.",
    "Tr": "Upload clear, matching registration, tax and CNIC documents to raise your Trust Score.",
    "Q": "Ratings count once at least {min_reviews} investors have rated you.",
}


@dataclass(frozen=True)
class TierConfig:
    revenue_cap: float = 50_000_000.0
    growth_cap: float = 0.5
    age_cap_years: float = 5.0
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

    def __post_init__(self):
        weights = [getattr(self, w) for w in WEIGHTS]
        if any(w < 0 for w in weights) or abs(sum(weights) - 1.0) > 1e-9:
            raise ValueError(f"tier weights must be non-negative and sum to 1 (got {sum(weights):.4f})")
        if not 0 <= self.tier2_score < self.tier1_score <= 1:
            raise ValueError("tier thresholds must satisfy 0 <= TIER2_SCORE < TIER1_SCORE <= 1")
        if min(self.revenue_cap, self.growth_cap, self.age_cap_years) <= 0:
            raise ValueError("tier caps must be positive")
        if not 0 <= self.neutral_rating <= 1 or self.min_reviews < 1:
            raise ValueError("invalid rating configuration")

    @classmethod
    def from_env(cls) -> "TierConfig":
        kw = {}
        for k, f in cls.__dataclass_fields__.items():
            env = os.getenv(f"TIER_{k.upper()}")
            if env is not None:
                kw[k] = type(f.default)(env)
        return cls(**kw)

    def public(self) -> dict:
        return asdict(self)


def cagr(revenues_by_year: list[tuple[int, float]]) -> float | None:
    """Compound annual growth of revenue from first to last year (None if undefined)."""
    pts = sorted((y, float(r)) for y, r in revenues_by_year if r is not None)
    if len(pts) < 2:
        return None
    (y0, r0), (y1, r1) = pts[0], pts[-1]
    if r0 <= 0 or y1 <= y0 or r1 < 0:
        return None
    return (r1 / r0) ** (1.0 / (y1 - y0)) - 1.0


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def assign_tier(*, badge: str, latest_revenue: float | None, revenue_cagr: float | None, age_years: float | None,
                trust_score: float | None, average_rating: float | None, review_count: int, years_of_data: int,
                cfg: TierConfig | None = None) -> dict:
    cfg = cfg or TierConfig()
    if badge != "verified":
        return {"tier": None, "label": "Unranked", "score": None, "components": {}, "breakdown": [], "missing": [],
                "reasons": ["Business is not Verified (BR-6), so it is Unranked"]}

    values: dict[str, float | None] = {
        "R": None if latest_revenue is None or years_of_data == 0 else _clip(latest_revenue / cfg.revenue_cap),
        "G": None if revenue_cagr is None else _clip(revenue_cagr / cfg.growth_cap),
        "Ag": None if age_years is None else _clip(age_years / cfg.age_cap_years),
        "Tr": None if trust_score is None else _clip(trust_score / 100.0),
        "Q": (average_rating or 0.0) / 5.0 if review_count >= cfg.min_reviews else cfg.neutral_rating,
    }
    weights = dict(zip(values, (getattr(cfg, w) for w in WEIGHTS)))
    available = sum(weights[k] for k, v in values.items() if v is not None)
    breakdown = []
    for k, v in values.items():
        eff = weights[k] / available if v is not None and available else 0.0
        breakdown.append({"key": k, "label": FACTOR_LABELS[k], "weight": weights[k], "effective_weight": round(eff, 4),
                          "value": None if v is None else round(v, 4), "points": round(eff * (v or 0.0), 4),
                          "headroom": round(eff * (1.0 - v), 4) if v is not None else 0.0, "available": v is not None})
    TS = sum(weights[k] * v for k, v in values.items() if v is not None) / available if available else 0.0
    comps = {k: None if v is None else round(v, 4) for k, v in values.items()}
    missing = [FACTOR_LABELS[k] for k, v in values.items() if v is None]
    reasons = [f"Tier score {TS:.3f} = " + " + ".join(
        f"{b['effective_weight']:.2f}*{b['key']}({b['value']:.2f})" for b in breakdown if b["available"])]
    if missing:
        reasons.append(f"Not available and left out of the score (weights re-normalised): {', '.join(missing)}")
    if review_count < cfg.min_reviews:
        reasons.append(f"Fewer than {cfg.min_reviews} ratings: neutral rating factor {cfg.neutral_rating} used (BR-10)")
    if years_of_data < cfg.min_years:
        tier = "tier_3"
        reasons.append(f"Only {years_of_data} year(s) of financial data (< {cfg.min_years}): capped at Tier 3")
    elif TS >= cfg.tier1_score - 1e-12 and years_of_data >= cfg.tier1_years:
        tier = "tier_1"
        reasons.append(f"Score >= {cfg.tier1_score} with {years_of_data} years of data: Tier 1")
    elif TS >= cfg.tier2_score - 1e-12:
        tier = "tier_2"
        if TS >= cfg.tier1_score:
            reasons.append(f"Score qualifies for Tier 1 but fewer than {cfg.tier1_years} years of data: Tier 2")
        else:
            reasons.append(f"Score >= {cfg.tier2_score}: Tier 2")
    else:
        tier = "tier_3"
        reasons.append(f"Score below {cfg.tier2_score}: Tier 3")
    return {"tier": tier, "label": tier.replace("tier_", "Tier "), "score": round(TS, 4), "components": comps,
            "breakdown": breakdown, "missing": missing, "reasons": reasons}


def next_step(tier: str | None, score: float | None, years_of_data: int, cfg: TierConfig) -> dict | None:
    """What stands between the business and the next tier up (None if already Tier 1 or unranked)."""
    if tier in (None, "tier_1") or score is None:
        return None
    target, need_score, need_years = (("tier_1", cfg.tier1_score, cfg.tier1_years) if tier == "tier_2"
                                      else ("tier_2", cfg.tier2_score, cfg.min_years))
    return {"tier": target, "required_score": need_score, "score_gap": round(max(0.0, need_score - score), 4),
            "required_years": need_years, "years_gap": max(0, need_years - years_of_data)}


def suggestions(breakdown: list[dict], cfg: TierConfig, limit: int = 3) -> list[dict]:
    """The factors with the most score still to gain, with plain advice."""
    fmt = {"revenue_cap": cfg.revenue_cap, "growth_pct": cfg.growth_cap * 100, "age_cap": cfg.age_cap_years,
           "min_reviews": cfg.min_reviews}
    ranked = sorted((b for b in breakdown if b["headroom"] > 0.005), key=lambda b: -b["headroom"])[:limit]
    return [{"factor": b["label"], "possible_gain": b["headroom"], "advice": ADVICE[b["key"]].format(**fmt)} for b in ranked]
