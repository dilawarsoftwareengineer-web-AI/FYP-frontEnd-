import pytest

from app.ranking.tiering import TierConfig, assign_tier, cagr

BASE = dict(badge="verified", latest_revenue=50_000_000, revenue_cagr=0.5, age_years=5, trust_score=100,
            average_rating=5, review_count=3, years_of_data=3)


def test_unverified_is_unranked():
    r = assign_tier(**{**BASE, "badge": "pending"})
    assert r["tier"] is None and r["label"] == "Unranked"


def test_max_is_tier1():
    r = assign_tier(**BASE)
    assert r["score"] == 1.0 and r["tier"] == "tier_1"


def test_less_than_two_years_capped_tier3():
    assert assign_tier(**{**BASE, "years_of_data": 1})["tier"] == "tier_3"


def test_tier1_needs_three_years():
    assert assign_tier(**{**BASE, "years_of_data": 2})["tier"] == "tier_2"


def test_neutral_rating_under_three_reviews():
    r = assign_tier(**{**BASE, "review_count": 2, "average_rating": 1})
    assert r["components"]["Q"] == 0.5


def test_boundaries_070_and_040():
    # R only: TS = 0.35*R. Use custom weights to hit exact boundaries.
    cfg = TierConfig(w_revenue=1.0, w_growth=0, w_age=0, w_trust=0, w_rating=0)
    assert assign_tier(**{**BASE, "latest_revenue": 35_000_000}, cfg=cfg)["tier"] == "tier_1"   # 0.70
    assert assign_tier(**{**BASE, "latest_revenue": 34_999_000}, cfg=cfg)["tier"] == "tier_2"
    assert assign_tier(**{**BASE, "latest_revenue": 20_000_000}, cfg=cfg)["tier"] == "tier_2"   # 0.40
    assert assign_tier(**{**BASE, "latest_revenue": 19_999_000}, cfg=cfg)["tier"] == "tier_3"


def test_default_weights_exact():
    r = assign_tier(badge="verified", latest_revenue=25_000_000, revenue_cagr=0.25, age_years=2.5, trust_score=80,
                    average_rating=4, review_count=5, years_of_data=3)
    # 0.35*.5 + 0.30*.5 + 0.15*.5 + 0.10*.8 + 0.10*.8 = 0.56
    assert r["score"] == pytest.approx(0.56) and r["tier"] == "tier_2" and r["reasons"]


def test_negative_growth_clamped_and_cagr():
    assert assign_tier(**{**BASE, "revenue_cagr": -0.4})["components"]["G"] == 0
    assert cagr([(2022, 100), (2024, 144)]) == pytest.approx(0.2)
    assert cagr([(2024, 100)]) is None and cagr([(2023, 0), (2024, 10)]) is None


def test_env_config(monkeypatch):
    monkeypatch.setenv("TIER_TIER1_SCORE", "0.9")
    assert TierConfig.from_env().tier1_score == 0.9
