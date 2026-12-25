"""Unit tests for supporting modules: anomaly detection (Algorithm 6), email adapter, at-rest encryption,
MongoDB logging safeguards and the intelligence bridge."""
from decimal import Decimal
from types import SimpleNamespace

import pytest
from cryptography.exceptions import InvalidTag

import app.database.models as m
from app.auth import email
from app.core import crypto, intelligence
from app.database import mongo
from app.verification import anomaly


# ------------------------------------------------------------------ anomaly detection
def rec(**kw):
    return SimpleNamespace(**{"revenue": 1000, "growth_rate": None, "profit_margin": None, "customers": None, **kw})


def test_metrics_derive_growth_and_revenue_per_customer():
    out = anomaly.record_metrics(rec(revenue=1500, customers=10, profit_margin=Decimal("12.5")), rec(revenue=1000))
    assert out == {"revenue_growth": 50.0, "profit_margin": 12.5, "revenue_per_customer": 150.0}
    assert anomaly.record_metrics(rec(growth_rate=7))["revenue_growth"] == 7.0
    assert anomaly.record_metrics(rec())["revenue_per_customer"] is None


@pytest.mark.parametrize("value,severity", [(30, None), (31, "medium"), (40, "medium"), (41, "high"), (-41, "high")])
def test_zscore_thresholds(value, severity):
    alerts = anomaly.zscore_alerts({"profit_margin": value}, {"profit_margin": (0.0, 10.0)})
    assert [a["severity"] for a in alerts] == ([severity] if severity else [])


def test_zscore_skips_missing_or_flat_benchmarks():
    assert anomaly.zscore_alerts({"profit_margin": 99}, {}) == []
    assert anomaly.zscore_alerts({"profit_margin": 99}, {"profit_margin": (1.0, 0.0)}) == []
    assert anomaly.zscore_alerts({"profit_margin": None}, {"profit_margin": (1.0, 2.0)}) == []


def test_year_on_year_alert_only_above_300_percent():
    assert anomaly.yoy_alert(400, 100) is None  # exactly +300 %
    assert anomaly.yoy_alert(401, 100)["severity"] == "medium"
    assert anomaly.yoy_alert(401, 0) is None and anomaly.yoy_alert(None, 100) is None


def test_benchmarks_need_two_values():
    out = anomaly.benchmarks_from([{"profit_margin": 10, "revenue_growth": 5}, {"profit_margin": 20}])
    assert out == {"profit_margin": (15.0, 5.0)}


def _business(db, n, margin, *, badge="verified", revenues=(1000,)):
    user = m.User(email=f"b{n}@example.com", password_hash="x", role="business")
    db.add(user)
    db.flush()
    b = m.BusinessProfile(user_id=user.id, name=f"B{n}", owner_cnic="12345-1234567-1", sector="fintech", year_established=2020,
                          funding_sought=1000, business_type="startup", badge=badge)
    db.add(b)
    db.flush()
    for i, revenue in enumerate(revenues):
        db.add(m.FinancialRecord(business_id=b.id, year=2023 + i, revenue=revenue, profit_margin=margin))
    db.flush()
    return b


def test_scan_stores_each_alert_once_and_keeps_the_badge(db):
    for n, margin in enumerate([9, 10, 11, 10, 9, 11]):
        _business(db, n, margin)
    odd = _business(db, 99, 90, revenues=(100, 900))
    found = {a["metric"] for a in anomaly.scan_business(db, odd.id)}
    assert {"profit_margin", "revenue_yoy_change"} <= found
    assert anomaly.scan_business(db, odd.id) == []  # still open: not duplicated
    assert odd.badge == "verified"
    stored = db.query(m.FraudAlert).filter_by(business_id=odd.id).all()
    assert len(stored) == len(found) and stored[0].details["peer_scope"] == "all_sectors"


def test_scan_without_records_or_business(db):
    assert anomaly.scan_business(db, 12345) == []
    assert anomaly.scan_business(db, _business(db, 1, 1, revenues=()).id) == []


# ------------------------------------------------------------------ email adapter
class FakeSMTP:
    sent: list = []
    fail = False

    def __init__(self, host, port, timeout):
        if FakeSMTP.fail:
            raise OSError("down")
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        self.calls.append("tls")

    def login(self, user, password):
        self.calls.append("login")

    def send_message(self, message):
        FakeSMTP.sent.append((message["To"], self.calls))


def test_email_uses_smtp_with_tls_and_login(monkeypatch):
    for key, value in {"smtp_host": "mail.test", "smtp_starttls": True, "smtp_user": "u", "smtp_password": "p"}.items():
        monkeypatch.setattr(email.settings, key, value)
    monkeypatch.setattr(email.smtplib, "SMTP", FakeSMTP)
    FakeSMTP.sent, FakeSMTP.fail = [], False
    assert email.send_email("a@example.com", "Hi", "Body") is True
    assert FakeSMTP.sent == [("a@example.com", ["tls", "login"])]
    FakeSMTP.fail = True
    assert email.send_email("a@example.com", "Hi", "Body") is False


def test_email_without_smtp_goes_to_outbox_and_never_logs_body_in_production(monkeypatch, caplog):
    monkeypatch.setattr(email.settings, "smtp_host", "")
    monkeypatch.setattr(email.settings, "environment", "production")
    email.OUTBOX.clear()
    with caplog.at_level("INFO"):
        assert email.send_email("a@example.com", "Reset", "token=SECRET123")
    assert email.OUTBOX[0].body == "token=SECRET123"
    assert "SECRET123" not in caplog.text


# ------------------------------------------------------------------ encryption at rest
def test_encrypt_round_trip_detects_tampering():
    key = bytes(32)
    nonce, sealed = crypto.encrypt(key, b"document", b"aad")
    assert sealed != b"document" and crypto.decrypt(key, nonce, sealed, b"aad") == b"document"
    for bad in [(nonce, sealed[:-1] + bytes([sealed[-1] ^ 1]), b"aad"), (nonce, sealed, b"other")]:
        with pytest.raises(InvalidTag):
            crypto.decrypt(key, *bad)


# ------------------------------------------------------------------ MongoDB safeguards
def test_mongo_scrubs_sensitive_keys():
    out = mongo._scrub({"Password": "x", "nested": [{"owner_cnic": "1", "city": "Lahore"}]})
    assert out == {"Password": "[redacted]", "nested": [{"owner_cnic": "[redacted]", "city": "Lahore"}]}


def test_mongo_is_optional(monkeypatch):
    mongo.reset()
    monkeypatch.setattr(mongo.settings, "mongo_url", "")
    assert mongo.status() == "disabled"
    assert mongo.log_event("search") is False and mongo.mirror_audit(1, "a", "b", None, None) is False
    assert mongo.delete_user_events(1) == 0


def test_mongo_unreachable_is_reported_not_raised(monkeypatch):
    mongo.reset()
    monkeypatch.setattr(mongo.settings, "mongo_url", "mongodb://127.0.0.1:1")
    monkeypatch.setattr(mongo.settings, "mongo_timeout_ms", 200)
    assert mongo.status() == "unavailable"
    assert mongo.log_app("error", "x", "y") is False
    mongo.reset()


# ------------------------------------------------------------------ intelligence bridge
def test_missing_or_failing_intelligence_never_breaks_the_core():
    assert intelligence._call("app.does_not_exist", "f") is None
    assert intelligence._call("app.ranking.service", "no_such_function") is None
    assert intelligence._call("app.ranking.tiering", "cagr", None) is None
