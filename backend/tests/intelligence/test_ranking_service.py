"""Ranking order, tie-breaking, missing data, configuration validation and the D-1 regression."""
from __future__ import annotations

import pytest

from app.ranking import service
from app.ranking.tiering import TierConfig, assign_tier
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import _fresh_db, db  # noqa: F401
from app.database import models

BASE = dict(badge="verified", latest_revenue=50_000_000, revenue_cagr=0.5, age_years=5, trust_score=100,
            average_rating=5, review_count=3, years_of_data=3)


def test_missing_growth_is_left_out_not_zeroed():
    r = assign_tier(**{**BASE, "revenue_cagr": None, "latest_revenue": 25_000_000})
    # weights without growth: 0.35, 0.15, 0.10, 0.10 -> (0.35*.5 + 0.35) / 0.70
    assert r["score"] == pytest.approx(0.75)
    assert r["missing"] == ["Revenue growth"] and r["components"]["G"] is None
    assert sum(b["effective_weight"] for b in r["breakdown"]) == pytest.approx(1.0, abs=1e-3)


@pytest.mark.parametrize("bad", [dict(w_revenue=0.9), dict(w_revenue=-0.35, w_growth=1.0), dict(tier2_score=0.8),
                                 dict(revenue_cap=0), dict(min_reviews=0)])
def test_invalid_configuration_is_rejected(bad):
    with pytest.raises(ValueError):
        TierConfig(**bad)


def _make(db, name, *, revenue, sector="agritech", trust=90, badge="verified"):
    u = models.User(email=f"{name}@example.com", password_hash="x", role="business")
    db.add(u)
    db.flush()
    b = models.BusinessProfile(user_id=u.id, name=name, owner_cnic="12345-1234567-1", sector=sector, year_established=2018,
                               funding_sought=1000, business_type="established", badge=badge, trust_score=trust)
    db.add(b)
    db.flush()
    for i, year in enumerate((2023, 2024, 2025)):
        db.add(models.FinancialRecord(business_id=b.id, year=year, revenue=revenue * (1 + 0.1 * i)))
    db.flush()
    service.recompute_tier(db, b.id, reason="profile_updated")
    db.commit()
    return b


def test_positions_order_ties_and_exclusions(db):
    low = _make(db, "low", revenue=1_000_000)
    top = _make(db, "top", revenue=60_000_000, sector="fintech")
    tie_less_trusted = _make(db, "tie1", revenue=10_000_000, trust=80)
    tie_trusted = _make(db, "tie2", revenue=10_000_000, trust=80)
    tie_trusted.trust_score = 80
    hidden = _make(db, "pending", revenue=90_000_000, badge="pending")
    pos = service.positions(db)
    assert pos[top.id]["position"] == 1 and hidden.id not in pos
    assert pos[tie_less_trusted.id]["position"] < pos[tie_trusted.id]["position"] < pos[low.id]["position"]  # id breaks exact ties
    assert pos[top.id]["sector_position"] == 1 and pos[tie_less_trusted.id]["sector_position"] == 1
    board = service.leaderboard(db, sector="agritech", tier=None, offset=0, limit=10)
    assert [i["name"] for i in board["items"]] == ["tie1", "tie2", "low"] and board["total_ranked"] == 4


def test_approving_a_review_cannot_lower_the_rating_factor(db):
    b = _make(db, "rated", revenue=20_000_000)
    b.rating_count, b.average_rating = 3, 5.0
    db.add(models.Review(business_id=b.id, investor_id=_investor(db), stars=5, text="good", status="approved"))
    db.commit()
    assert service.tier_inputs(db, b)["review_count"] == 3
    assert service.recompute_tier(db, b.id)["components"]["Q"] == 1.0


def _investor(db):
    u = models.User(email="inv@example.com", password_hash="x", role="investor")
    db.add(u)
    db.flush()
    p = models.InvestorProfile(user_id=u.id, display_name="I", ticket_min=1, ticket_max=2)
    db.add(p)
    db.flush()
    return p.id


def test_recompute_all_records_only_changes(db):
    _make(db, "a", revenue=5_000_000)
    assert service.recompute_all(db) == {"businesses": 1, "changed": 0}


def test_leaderboard_is_closed_to_business_users(db):
    c, _ = business_client()
    assert c.get("/api/rankings").status_code == 403


def test_no_financial_data_means_no_score(db):
    u = models.User(email="nodata@example.com", password_hash="x", role="business")
    db.add(u)
    db.flush()
    b = models.BusinessProfile(user_id=u.id, name="No Data", owner_cnic="12345-1234567-1", sector="agritech",
                               year_established=2018, funding_sought=1000, business_type="established",
                               badge="verified", trust_score=90)
    db.add(b)
    db.flush()
    service.recompute_tier(db, b.id, reason="profile_updated")
    d = service.detail(db, b, include_advice=True)
    assert d["score"] is None and d["current"]["score"] is None and d["position"] is None and d["next_tier"] is None
