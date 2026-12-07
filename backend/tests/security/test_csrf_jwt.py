"""CSRF (double submit) and JWT tampering / expiry / revocation."""
from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from tests.security.conftest import PASSWORD, new_client, register


# ------------------------------------------------------------------ CSRF
def _strip_csrf(c):
    c.headers.pop("X-CSRF-Token", None)
    return c


def test_csrf_missing_header_rejected():
    c = _strip_csrf(register("a@example.com", "business"))
    r = c.post("/api/auth/change-password", json={"current_password": PASSWORD, "new_password": "N3wPassword1"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "csrf_failed"


def test_csrf_mismatched_header_rejected():
    c = register("a@example.com", "business")
    c.headers["X-CSRF-Token"] = "attacker-guess"
    assert c.put("/api/businesses/me", json={}).status_code == 403


def test_csrf_header_without_cookie_rejected():
    c = register("a@example.com", "business")
    token = c.cookies.get("vb_csrf")
    c.cookies.delete("vb_csrf")
    c.headers["X-CSRF-Token"] = token
    assert c.post("/api/notifications/read-all").status_code == 403


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_csrf_enforced_for_every_mutating_verb(method):
    c = _strip_csrf(register("a@example.com", "investor"))
    r = c.request(method, "/api/investors/me/portfolio/1", json={})
    assert r.status_code == 403


def test_csrf_token_is_readable_cookie_session_is_httponly():
    c = new_client()
    r = c.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD, "role": "business"})
    cookies = r.headers.get_list("set-cookie")
    session = [h for h in cookies if h.startswith("vb_session=")][0].lower()
    assert "httponly" in session and "samesite=lax" in session


# ------------------------------------------------------------------ JWT
def _session(c):
    return c.cookies.get("vb_session")


def _bearer_me(token):
    return new_client().get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_valid_bearer_accepted_baseline():
    c = register("a@example.com", "business")
    assert _bearer_me(_session(c)).status_code == 200


def test_jwt_signature_tampered_rejected():
    tok = _session(register("a@example.com", "business"))
    h, p, s = tok.split(".")
    s = ("A" if s[0] != "A" else "B") + s[1:]
    assert _bearer_me(f"{h}.{p}.{s}").status_code == 401


def test_jwt_payload_role_escalation_rejected():
    tok = _session(register("a@example.com", "business"))
    h, p, s = tok.split(".")
    claims = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
    claims["role"] = "admin"
    p2 = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    assert _bearer_me(f"{h}.{p2}.{s}").status_code == 401


def test_jwt_alg_none_rejected():
    tok = _session(register("a@example.com", "business"))
    claims = jwt.decode(tok, options={"verify_signature": False})
    forged = jwt.encode(claims, key=None, algorithm="none") if hasattr(jwt, "encode") else None
    assert _bearer_me(forged).status_code == 401


def test_jwt_wrong_secret_rejected():
    tok = _session(register("a@example.com", "business"))
    claims = jwt.decode(tok, options={"verify_signature": False})
    forged = jwt.encode(claims, "x" * 64, algorithm="HS256")
    assert _bearer_me(forged).status_code == 401


def test_jwt_signed_role_mismatch_rejected():
    """Even with the real key, a role claim that differs from the DB role is refused."""
    tok = _session(register("a@example.com", "business"))
    claims = jwt.decode(tok, options={"verify_signature": False})
    claims["role"] = "admin"
    forged = jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)
    assert _bearer_me(forged).status_code == 401


def test_jwt_expired_rejected():
    tok = _session(register("a@example.com", "business"))
    claims = jwt.decode(tok, options={"verify_signature": False})
    claims["exp"] = int((datetime.now(timezone.utc) - timedelta(seconds=5)).timestamp())
    forged = jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)
    assert _bearer_me(forged).status_code == 401


def test_jwt_without_exp_rejected():
    tok = _session(register("a@example.com", "business"))
    claims = jwt.decode(tok, options={"verify_signature": False})
    claims.pop("exp")
    forged = jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)
    assert _bearer_me(forged).status_code == 401


def test_jwt_other_user_sub_with_stale_token_version_rejected():
    a = register("a@example.com", "business")
    b = register("b@example.com", "business")
    claims = jwt.decode(_session(a), options={"verify_signature": False})
    claims_b = jwt.decode(_session(b), options={"verify_signature": False})
    claims["sub"] = claims_b["sub"]
    claims["tv"] = 999
    forged = jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)
    assert _bearer_me(forged).status_code == 401


def test_password_change_revokes_old_token():
    c = register("a@example.com", "business")
    old = _session(c)
    r = c.post("/api/auth/change-password", json={"current_password": PASSWORD, "new_password": "N3wPassword1"})
    assert r.status_code == 200
    assert _bearer_me(old).status_code == 401


def test_jwt_lifetime_is_bounded():
    tok = _session(register("a@example.com", "business"))
    claims = jwt.decode(tok, options={"verify_signature": False})
    assert claims["exp"] - claims["iat"] <= 24 * 3600


def test_logout_revokes_token_server_side():
    c = register("a@example.com", "business")
    old = _session(c)
    assert c.post("/api/auth/logout").status_code == 200
    assert _bearer_me(old).status_code == 401
