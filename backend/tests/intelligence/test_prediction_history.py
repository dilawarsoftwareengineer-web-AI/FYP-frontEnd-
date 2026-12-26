"""Stored prediction history (de-duplicated) and per-prediction explanations."""
from __future__ import annotations

from app.analytics import predictor, service
from app.database import models
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import _fresh_db, db  # noqa: F401


def _business(db):
    u = models.User(email="history@example.com", password_hash="x", role="business")
    db.add(u)
    db.flush()
    b = models.BusinessProfile(user_id=u.id, name="History Co", owner_cnic="12345-1234567-1", sector="fintech",
                               year_established=2019, funding_sought=1000, business_type="established")
    db.add(b)
    db.flush()
    rec = models.FinancialRecord(business_id=b.id, year=2025, revenue=5_000_000, growth_rate=20, profit_margin=10)
    db.add(rec)
    db.commit()
    return b, rec


def test_history_only_grows_when_inputs_change(db):
    b, rec = _business(db)
    first = service.business_analytics(db, b.id)
    second = service.business_analytics(db, b.id)
    assert len(service.prediction_history(db, b.id)) == 1
    assert first["computed_at"] == second["computed_at"]
    rec.profit_margin = -30
    db.commit()
    service.business_analytics(db, b.id)
    rows = service.prediction_history(db, b.id)
    assert len(rows) == 2 and rows[0]["id"] > rows[1]["id"]
    assert rows[0]["success_prob"] != rows[1]["success_prob"]


def test_read_only_call_stores_nothing(db):
    b, _ = _business(db)
    service.business_analytics(db, b.id, store=False)
    assert service.prediction_history(db, b.id) == []


def test_explain_reports_change_against_reference(monkeypatch):
    class Model:
        def predict_proba(self, frame):
            import numpy as np

            p = (0.5 + 0.2 * frame["a"].astype(float)).to_numpy()
            return np.column_stack([1 - p, p])

    meta = {"features": ["a", "b"], "reference": {"a": 0.0, "b": 1.0}, "feature_labels": {"a": "Alpha"}}
    monkeypatch.setattr(predictor, "load", lambda version=None: (Model(), meta))
    out = predictor.explain({"a": 1.0, "b": 5.0})
    assert out == [{"feature": "a", "label": "Alpha", "value": 1.0, "typical": 0.0, "effect": 0.2}]


def test_explain_without_reference_is_empty(monkeypatch):
    monkeypatch.setattr(predictor, "load", lambda version=None: (object(), {}))
    assert predictor.explain({"a": 1}) == []
