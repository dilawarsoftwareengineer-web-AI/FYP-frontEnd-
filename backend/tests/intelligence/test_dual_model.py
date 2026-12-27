"""Dual-model assessment: preservation, independence, compatibility, comparison rules and access."""
from __future__ import annotations

import time
from dataclasses import replace

import pytest

from app.analytics import dual, predictor
from app.analytics.preprocessing import sec_features
from app.core.config import settings
from tests.security.conftest import *  # noqa: F401,F403
from tests.security.conftest import _fresh_db, anon_client, business_client, db, investor_client, make_admin, models  # noqa: F401

V1_INPUT = dict(revenue_growth=0.2, profit_margin=0.1, age_years=4.0, trust_score=70.0, average_rating=3.5,
                ticket_fit=0.5, sector="fintech", stage="growth")


def v2_input():
    return sec_features(revenue=100_000, prior_revenue=80_000, net_income=None, age_years=4, funding_sought=50_000,
                        cash=20_000, annual_costs=60_000, has_prior_funding=True, revenue_growth=0.25, profit_margin=0.1)


# ------------------------------------------------------------------ preservation
@pytest.mark.parametrize("version", ["v1", "v2"])
def test_model_file_is_the_approved_one(version):
    assert dual.file_digest(version) == dual.SPECS[version].sha256


def test_model_outputs_are_unchanged():
    assert predictor.predict_proba(V1_INPUT, "v1")[0] == pytest.approx(0.7084761762167754, abs=1e-9)
    assert predictor.predict_proba(v2_input(), "v2")[0] == pytest.approx(0.054393688836957055, abs=1e-9)


# ------------------------------------------------------------------ compatibility and comparison
SPEC1, SPEC2 = dual.SPECS["v1"], dual.SPECS["v2"]
SAME = replace(SPEC1, calibrated=True)


def result(version, positive=True, probability=0.7, status="ok", reason=None):
    return {"version": version, "status": status, "positive": positive, "probability": probability,
            "result": "yes" if positive else "no", "reason": reason}


def test_the_real_models_are_not_comparable():
    comp = dual.compatibility(SPEC1, SPEC2)
    assert comp["level"] == "incompatible" and len(comp["reasons"]) == 2
    out = dual.compare(result("v1", True), result("v2", False, 0.1), SPEC1, SPEC2)
    assert out["agreement"] == "not_comparable" and out["final"]["status"] == "not_comparable"
    assert out["probability_comparison"]["shown"] is False and out["probability_comparison"]["difference"] is None
    assert out["final"]["primary_result"] == "yes" and out["final"]["combined_probability"] is None


@pytest.mark.parametrize("second,status", [(True, "agreement"), (False, "disagreement")])
def test_same_target_models_agree_or_disagree(second, status):
    out = dual.compare(result("v1", True, 0.8), result("v2", second, 0.3), SAME, replace(SAME, version="v2"))
    assert out["compatibility"]["level"] == "full" and out["final"]["status"] == status
    assert out["probability_comparison"] == {"shown": True, "v1": 0.8, "v2": 0.3, "difference": 0.5, "reason": None}
    assert out["final"]["primary_result"] == "yes" and out["final"]["combined_probability"] is None


def test_partial_compatibility_hides_probabilities():
    out = dual.compare(result("v1"), result("v2"), SAME, replace(SAME, version="v2", population="elsewhere"))
    assert out["compatibility"]["level"] == "partial" and out["agreement"] == "agree"
    assert out["probability_comparison"]["shown"] is False


def test_unavailable_models():
    gone = result("v2", None, None, "unavailable", "Missing revenue.")
    out = dual.compare(result("v1"), gone, SPEC1, SPEC2)
    assert out["final"]["status"] == "experimental_unavailable" and "Missing revenue." in out["final"]["explanation"]
    out = dual.compare(result("v1", None, None, "failed"), result("v2", True, 0.9), SPEC1, SPEC2)
    assert out["final"]["status"] == "primary_unavailable" and out["final"]["primary_result"] is None
    assert out["final"]["primary_model"] == "v1"


# ------------------------------------------------------------------ through the API
def owner(email="dual@example.com", prior_funding="0"):
    client, b = business_client(email)
    record = {"year": 2025, "revenue": "20000000", "growth_rate": "20", "profit_margin": "10",
              "monthly_expenses": "500000", "cash_balance": "3000000"}
    if prior_funding is not None:
        record["prior_funding"] = prior_funding
    r = client.post("/api/businesses/me/financials", json=record)
    assert r.status_code in (200, 201), r.text
    return client, b["id"]


def test_assessment_keeps_v1_as_the_primary_production_result():
    client, bid = owner()
    analytics = client.get(f"/api/businesses/{bid}/analytics").json()
    a = client.get(f"/api/businesses/{bid}/assessment").json()
    assert a["v1"]["probability"] == analytics["success_prob"] and analytics["model"]["version"] == "v1"
    assert a["v1"]["model_status"] == "production" and a["v2"]["model_status"] == "experimental"
    assert a["v2"]["status"] == "ok" and a["v2"]["threshold"] == pytest.approx(0.126)
    assert a["final"]["primary_model"] == "v1" and a["final"]["primary_result"] == a["v1"]["result"]
    assert a["final"]["status"] == "not_comparable" and a["probability_comparison"]["shown"] is False
    assert a["data"]["shared_inputs"] == ["age_years", "profit_margin", "revenue_growth"]
    assert "confidence" not in str(a).lower()


def test_history_stores_one_row_per_change_and_snapshots_both_models():
    client, bid = owner()
    first = client.get(f"/api/businesses/{bid}/assessment").json()
    again = client.get(f"/api/businesses/{bid}/assessment").json()
    assert first["id"] == again["id"] and first["computed_at"] == again["computed_at"]
    r = client.put("/api/businesses/me/financials/2025", json={"year": 2025, "revenue": "90000000"})
    assert r.status_code == 200, r.text
    client.get(f"/api/businesses/{bid}/assessment")
    items = client.get(f"/api/businesses/{bid}/assessments").json()["items"]
    assert len(items) == 2 and items[0]["id"] > items[1]["id"]
    assert items[0]["result"]["v1"]["inputs"] and items[0]["result"]["v2"]["inputs"]
    assert (items[0]["v1_version"], items[0]["v2_version"]) == ("v1", "v2")


def test_v2_is_not_run_when_an_input_it_needs_is_unknown():
    client, bid = owner(prior_funding=None)
    a = client.get(f"/api/businesses/{bid}/assessment").json()
    assert a["v1"]["status"] == "ok" and a["v2"]["status"] == "unavailable" and a["v2"]["probability"] is None
    assert "earlier funding" in a["v2"]["reason"] and a["final"]["status"] == "experimental_unavailable"


def test_no_financial_records_runs_neither_model():
    client, b = business_client("empty@example.com")
    a = client.get(f"/api/businesses/{b['id']}/assessment").json()
    assert a["status"] == "insufficient_data" and "v1" not in a
    assert client.get(f"/api/businesses/{b['id']}/assessments").json()["items"] == []


def broken(version_to_break, how):
    real = predictor.predict_proba

    def fake(features, version=None):
        if version == version_to_break:
            return how()
        return real(features, version)

    return fake


def boom():
    raise RuntimeError("secret internal detail")


@pytest.mark.parametrize("how", [boom, lambda: (None, {"reason": "model artifact missing"})], ids=["raises", "missing"])
def test_v2_failure_does_not_break_v1(monkeypatch, how):
    client, bid = owner()
    monkeypatch.setattr(predictor, "predict_proba", broken("v2", how))
    r = client.get(f"/api/businesses/{bid}/assessment")
    assert r.status_code == 200 and r.json()["v1"]["status"] == "ok" and r.json()["v2"]["status"] == "failed"
    assert "secret" not in r.text


def test_v1_failure_is_an_error_and_v2_is_not_promoted(monkeypatch):
    client, bid = owner()
    monkeypatch.setattr(predictor, "predict_proba", broken("v1", boom))
    r = client.get(f"/api/businesses/{bid}/assessment")
    assert r.status_code == 503 and "production_model_unavailable" in r.text
    assert "secret" not in r.text
    logged = make_admin().get("/api/admin/model-comparisons", params={"status": "primary_unavailable"}).json()["items"]
    assert len(logged) == 1 and logged[0]["v1_probability"] is None
    assert logged[0]["result"]["final"]["primary_result"] is None


def test_slow_model_times_out(monkeypatch):
    monkeypatch.setattr(settings, "model_timeout_seconds", 0.05)
    monkeypatch.setattr(predictor, "predict_proba", lambda f, v=None: time.sleep(0.5))
    out = dual.run_model("v2", v2_input())
    assert out["status"] == "failed" and "too long" in out["reason"]


def test_assessment_never_changes_the_trust_score(db):
    client, bid = owner()
    b = db.get(models.BusinessProfile, bid)
    b.trust_score, b.badge_status = 67, "pending"
    db.commit()
    assert client.get(f"/api/businesses/{bid}/assessment").status_code == 200
    db.expire_all()
    b = db.get(models.BusinessProfile, bid)
    assert (b.trust_score, b.badge_status) == (67, "pending")


def test_access_is_limited_to_the_owner_and_admins():
    client, bid = owner()
    other, _ = business_client("other@example.com", name="Other Co", registration_number="REG-0009")
    investor, _ = investor_client("inv@example.com")
    for path in (f"/api/businesses/{bid}/assessment", f"/api/businesses/{bid}/assessments"):
        assert other.get(path).status_code == 403
        assert investor.get(path).status_code == 403
        assert anon_client().get(path).status_code == 401
    admin = make_admin()
    assert admin.get(f"/api/businesses/{bid}/assessment").status_code == 200
    meta = admin.get("/api/admin/models").json()
    assert meta["primary"] == "v1" and all(m["file_unchanged"] for m in meta["models"])
    assert client.get("/api/admin/models").status_code == 403
