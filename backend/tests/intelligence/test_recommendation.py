import pytest

from app.recommendation.scoring import Candidate, amount_compat, rank, stage_match, stage_of


def test_amount_compat_srs_ut12():
    assert amount_compat(50, 20, 100) == 1.0
    assert amount_compat(150, 20, 100) == 0.5
    assert amount_compat(20, 20, 100) == 1.0 and amount_compat(100, 20, 100) == 1.0
    assert amount_compat(300, 20, 100) == 0.0
    assert amount_compat(10, 20, 100) == pytest.approx(0.9)
    assert amount_compat(10, 0, 0) == 0.0


def test_stages():
    assert stage_of("startup", 10) == "early"
    assert stage_of("established", 2.9) == "early"
    assert stage_of("established", 3) == "growth" and stage_of("established", 7) == "growth"
    assert stage_of("established", 8) == "established"
    assert stage_match("growth", ["growth"]) == 1.0
    assert stage_match("growth", ["early"]) == 0.5
    assert stage_match("early", ["established"]) == 0.0


def test_rank_weights_and_tiebreak():
    c = [Candidate(1, "fintech payments", "growth", 50, 70), Candidate(2, "agritech farming", "growth", 50, 90),
         Candidate(3, "fintech payments", "growth", 50, 95)]
    rows = rank("fintech payments", ["growth"], 20, 100, c)
    assert [r["business_id"] for r in rows] == [3, 1, 2]  # tie between 1 and 3 broken by trust score
    top = rows[0]
    assert top["score"] == pytest.approx(0.5 * top["sector_sim"] + 0.3 + 0.2, abs=1e-4)
    assert top["sector_sim"] == pytest.approx(1.0) and rows[2]["sector_sim"] == 0.0
    assert len(top["explanation"]) == 3


def test_empty_candidates():
    assert rank("anything", [], 0, 10, []) == []
