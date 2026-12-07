"""Account enumeration (login / reset / register) and rate limiting."""
from __future__ import annotations

import pytest

from app.core.config import settings
from app.security import passwords
from tests.security.conftest import PASSWORD, investor_client, new_client, register


def _err(r):
    body = r.json()
    body.pop("request_id", None)
    if isinstance(body.get("error"), dict):
        body["error"].pop("request_id", None)
    return r.status_code, body


def test_login_unknown_email_and_wrong_password_identical():
    register("known@example.com", "business")
    c = new_client()
    a = c.post("/api/auth/login", json={"email": "known@example.com", "password": "WrongPassw0rd"})
    b = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "WrongPassw0rd"})
    assert _err(a) == _err(b) and a.status_code == 401


def test_login_suspended_account_indistinguishable(db):
    from app.database.models import User
    register("sus@example.com", "business")
    u = db.query(User).filter_by(email="sus@example.com").one()
    u.is_active = False
    db.commit()
    c = new_client()
    a = c.post("/api/auth/login", json={"email": "sus@example.com", "password": PASSWORD})
    b = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert _err(a) == _err(b)


def test_forgot_password_identical_for_known_and_unknown():
    register("known@example.com", "business")
    c = new_client()
    a = c.post("/api/auth/forgot-password", json={"email": "known@example.com"})
    b = c.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert a.status_code == b.status_code == 202 and a.json() == b.json()


def test_lockout_response_identical_for_known_and_unknown(monkeypatch):
    register("known@example.com", "business")
    c = new_client()
    outs = []
    for email in ("known@example.com", "nobody@example.com"):
        for _ in range(settings.login_max_failures):
            c.post("/api/auth/login", json={"email": email, "password": "WrongPassw0rd"})
        outs.append(_err(c.post("/api/auth/login", json={"email": email, "password": "WrongPassw0rd"})))
    assert outs[0] == outs[1] and outs[0][0] == 429


def test_dummy_hash_cost_matches_real_hash_cost(monkeypatch):
    monkeypatch.setattr(settings, "bcrypt_rounds", 12)
    real_cost = passwords.hash_password("Xx1xxxxxxx").split("$")[2]
    dummy_cost = passwords._DUMMY_HASH.split("$")[2]
    assert dummy_cost == real_cost


def test_register_existing_email_reveals_account_documented():
    """SEC-AUD-06 (Low, accepted risk): registration answers 409 email_taken. Recorded, asserted as current behaviour
    so a future change is noticed; mitigated by the per-IP register rate limit."""
    register("known@example.com", "business")
    r = new_client().post("/api/auth/register", json={"email": "known@example.com", "password": PASSWORD, "role": "investor"})
    assert r.status_code == 409


# ------------------------------------------------------------------ rate limiting
def test_per_account_lockout_blocks_even_correct_password():
    register("victim@example.com", "business")
    c = new_client()
    for _ in range(settings.login_max_failures):
        assert c.post("/api/auth/login", json={"email": "victim@example.com", "password": "WrongPassw0rd"}).status_code == 401
    r = c.post("/api/auth/login", json={"email": "victim@example.com", "password": PASSWORD})
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_lockout_keyed_case_insensitively():
    register("victim@example.com", "business")
    c = new_client()
    for i in range(settings.login_max_failures):
        email = "VICTIM@example.com" if i % 2 else "victim@EXAMPLE.com"
        c.post("/api/auth/login", json={"email": email, "password": "WrongPassw0rd"})
    assert c.post("/api/auth/login", json={"email": "victim@example.com", "password": PASSWORD}).status_code == 429


@pytest.mark.parametrize("path,body", [
    ("/api/auth/login", {"email": "x@example.com", "password": "WrongPassw0rd"}),
    ("/api/auth/forgot-password", {"email": "x@example.com"}),
    ("/api/auth/reset-password", {"token": "0123456789abcdef", "new_password": "N3wPassword1"}),
    ("/api/auth/register", {"email": "new@example.com", "password": "weak", "role": "investor"}),
])
def test_per_ip_rate_limit(monkeypatch, path, body):
    monkeypatch.setattr(settings, "auth_rate_limit_per_minute", 3)
    monkeypatch.setattr(settings, "login_max_failures", 1000)
    c = new_client()
    codes = [c.post(path, json=body).status_code for _ in range(5)]
    assert 429 in codes, codes
    assert codes.index(429) == 3


def test_assistant_rate_limit_per_user():
    from app.assistant import api as assistant_api
    c, _ = investor_client()
    codes = [c.post("/api/assistant/ask", json={"question": "How do tiers work?"}).status_code
             for _ in range(assistant_api.RATE_LIMIT + 1)]
    assert codes[-1] == 429, codes


def test_reset_token_bruteforce_is_rate_limited(monkeypatch):
    monkeypatch.setattr(settings, "auth_rate_limit_per_minute", 10)
    c = new_client()
    codes = [c.post("/api/auth/reset-password", json={"token": f"guess-{i:010d}", "new_password": "N3wPassword1"}).status_code
             for i in range(12)]
    assert codes.count(400) == 10 and codes[-1] == 429


def test_reset_token_single_use():
    from app.auth.email import OUTBOX
    register("a@example.com", "business")
    c = new_client()
    c.post("/api/auth/forgot-password", json={"email": "a@example.com"})
    msg = OUTBOX[-1]
    text = msg["body"] if isinstance(msg, dict) else str(msg)
    import re
    token = re.search(r"token=([A-Za-z0-9_\-]+)", text).group(1)
    assert c.post("/api/auth/reset-password", json={"token": token, "new_password": "N3wPassword1"}).status_code == 200
    assert c.post("/api/auth/reset-password", json={"token": token, "new_password": "N3wPassword2"}).status_code == 400
