import json
import math

import pytest

from app.analytics import metrics as m
from app.analytics import predictor
from app.analytics.predictor import ARTIFACT_DIR, predict_proba
from app.analytics.preprocessing import sec_features
from app.assistant.privacy import redact


def test_runway_srs_example():
    assert m.runway_months(1_200_000, 100_000) == 12
    assert m.runway_months(1_000, 0) is None and m.runway_months(None, 5) is None


def test_risk_boundaries():
    assert m.risk_category(0.80) == "Low"
    assert m.risk_category(0.7999) == "Moderate"
    assert m.risk_category(0.50) == "Moderate"
    assert m.risk_category(0.4999) == "High"


def test_health_score_startup_and_established():
    r = m.health_score(revenue_growth=0.5, customer_growth=0.5, margin=0.2, runway=18, previous_funding=1, established=False)
    assert r["health_score"] == 100
    r = m.health_score(revenue_growth=0.25, customer_growth=0, margin=0.1, runway=None, previous_funding=0, established=True)
    # 0.35*.5 + 0 + 0.25*.5 + 0.15*.3 = 0.345 -> 35 (half-up of 34.5)
    assert r["health_score"] == 35
    r = m.health_score(revenue_growth=None, customer_growth=None, margin=None, runway=None, previous_funding=None, established=False)
    assert r["health_score"] == 5 and "runway" in r["missing_inputs"]


def test_expected_roi():
    assert m.expected_roi([]) == "Not available"
    assert m.expected_roi([10, 30, 20]) == 20


def test_model_artifact_and_inference():
    meta_path = ARTIFACT_DIR / "funding_model_v1.metrics.json"
    if not meta_path.exists():
        pytest.skip("model not trained; run python -m ml.train")
    meta = json.loads(meta_path.read_text())
    assert meta["synthetic"] is True and "SYNTHETIC" in meta["dataset"]
    assert len(meta["test"]["confusion_matrix"]["matrix"]) == 2 and meta["cv"]["folds"] == 5
    base = dict(revenue_growth=0.1, profit_margin=0.05, age_years=4, trust_score=70, average_rating=3.5, ticket_fit=0.5,
                sector="fintech", stage="growth")
    lo, _ = predict_proba({**base, "revenue_growth": -0.3, "profit_margin": -0.2}, "v1")
    hi, _ = predict_proba({**base, "revenue_growth": 0.8, "profit_margin": 0.3}, "v1")
    assert 0 <= lo < hi <= 1
    p, _ = predict_proba({**base, "sector": "unknown-sector"}, "v1")
    assert 0 <= p <= 1


def test_sec_model_artifact_handles_missing_values_and_own_risk_bands():
    meta = json.loads((ARTIFACT_DIR / "funding_model_v2.metrics.json").read_text())
    assert meta["synthetic"] is False and meta["split"]["kind"] == "temporal"
    assert meta["test"]["roc_auc"] > 0.7 > meta["comparison"]["baseline_base_rate"]["test"]["roc_auc"]
    row = sec_features(revenue=100_000, prior_revenue=None, net_income=None, age_years=4, funding_sought=20_000,
                       cash=None, annual_costs=None, has_prior_funding=False)
    assert math.isnan(row["revenue_growth"]) and math.isnan(row["runway_months"])
    p, _ = predict_proba({k: (None if v != v else v) for k, v in row.items()}, "v2")
    assert 0 < p < 1
    bands = meta["risk_bands"]
    assert predictor.risk(bands["low_from"], meta) == "Low" and predictor.risk(0.0, meta) == "High"
    assert predictor.risk(0.6, {}) == "Moderate"  # BR-13 still applies without model bands


def test_redaction():
    s = redact("my cnic 35202-1234567-1 email a.b@x.com phone 0300-1234567 card 4111 1111 1111 1111 revenue 1200000")
    assert "35202" not in s and "a.b@x.com" not in s and "0300" not in s and "4111" not in s
    assert "1200000" in s
