from datetime import timedelta

from sqlalchemy import select

from app.auth.email import OUTBOX
from app.database.models import PasswordResetToken, User, utcnow
from tests.core.conftest import PASSWORD, csrf, new_client, register


def test_register_login_me_logout():
    c = register("a@example.com", "business")
    assert c.cookies.get("vb_session") and c.cookies.get("vb_csrf")
    me = c.get("/api/auth/me").json()
    assert me["role"] == "business" and me["email"] == "a@example.com"
    assert c.post("/api/auth/logout").status_code == 200
    c.cookies.clear()
    assert c.get("/api/auth/me").status_code == 401

    c2 = new_client()
    r = c2.post("/api/auth/login", json={"email": "A@example.com", "password": PASSWORD})
    assert r.status_code == 200 and r.json()["role"] == "business"
    assert "access_token" not in r.json()  # token lives only in HttpOnly cookie
    set_cookie = r.headers.get_list("set-cookie")
    assert any("vb_session" in h and "HttpOnly" in h for h in set_cookie)


def test_register_rejects_admin_role_duplicate_and_weak_password():
    c = new_client()
    assert c.post("/api/auth/register", json={"email": "x@example.com", "password": PASSWORD, "role": "admin"}).status_code == 422
    r = c.post("/api/auth/register", json={"email": "x@example.com", "password": "short", "role": "investor"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "weak_password"
    register("dup@example.com", "investor")
    r = new_client().post("/api/auth/register", json={"email": "dup@example.com", "password": PASSWORD, "role": "investor"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"
    assert "request_id" in r.json()


def test_password_stored_as_bcrypt(db):
    register("hash@example.com", "investor")
    u = db.scalar(select(User).where(User.email == "hash@example.com"))
    assert u.password_hash.startswith("$2") and PASSWORD not in u.password_hash


def test_login_generic_error_and_lockout():
    register("lock@example.com", "investor")
    c = new_client()
    r = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong1234"})
    assert r.status_code == 401
    r2 = c.post("/api/auth/login", json={"email": "lock@example.com", "password": "Wrong1234"})
    assert r2.status_code == 401 and r.json()["error"]["message"] == r2.json()["error"]["message"]
    for _ in range(4):
        c.post("/api/auth/login", json={"email": "lock@example.com", "password": "Wrong1234"})
    r = c.post("/api/auth/login", json={"email": "lock@example.com", "password": PASSWORD})
    assert r.status_code == 429


def test_csrf_required_on_mutating_requests():
    c = register("csrf@example.com", "business")
    del c.headers["X-CSRF-Token"]
    r = c.post("/api/auth/logout")
    assert r.status_code == 403 and r.json()["error"]["code"] == "csrf_failed"
    c.headers["X-CSRF-Token"] = "wrong"
    assert c.post("/api/auth/logout").status_code == 403
    csrf(c)
    assert c.post("/api/auth/logout").status_code == 200


def test_password_reset_single_use_and_generic(db):
    register("reset@example.com", "investor")
    c = new_client()
    r1 = c.post("/api/auth/forgot-password", json={"email": "reset@example.com"})
    r2 = c.post("/api/auth/forgot-password", json={"email": "unknown@example.com"})
    assert r1.status_code == r2.status_code == 202 and r1.json() == r2.json()
    assert len(OUTBOX) == 1
    token = OUTBOX[0].body.split("token=")[1].split()[0]
    stored = db.scalars(select(PasswordResetToken)).all()
    assert all(t.token_hash != token for t in stored)  # only hash stored
    assert c.post("/api/auth/reset-password", json={"token": token, "new_password": "weak"}).status_code == 422
    assert c.post("/api/auth/reset-password", json={"token": token, "new_password": "N3wPassword"}).status_code == 200
    assert c.post("/api/auth/reset-password", json={"token": token, "new_password": "N3wPassword2"}).status_code == 400
    assert c.post("/api/auth/login", json={"email": "reset@example.com", "password": "N3wPassword"}).status_code == 200


def test_password_reset_expired(db):
    register("exp@example.com", "investor")
    c = new_client()
    c.post("/api/auth/forgot-password", json={"email": "exp@example.com"})
    token = OUTBOX[0].body.split("token=")[1].split()[0]
    for t in db.scalars(select(PasswordResetToken)).all():
        t.expires_at = utcnow() - timedelta(minutes=1)
    db.commit()
    assert c.post("/api/auth/reset-password", json={"token": token, "new_password": "N3wPassword"}).status_code == 400


def test_reset_invalidates_existing_sessions():
    c = register("sess@example.com", "investor")
    new_client().post("/api/auth/forgot-password", json={"email": "sess@example.com"})
    token = OUTBOX[0].body.split("token=")[1].split()[0]
    new_client().post("/api/auth/reset-password", json={"token": token, "new_password": "N3wPassword"})
    assert c.get("/api/auth/me").status_code == 401


def test_role_restrictions():
    inv = register("role-inv@example.com", "investor")
    assert inv.put("/api/businesses/me", json={}).status_code == 403
    assert inv.get("/api/admin/users").status_code == 403
    biz = register("role-biz@example.com", "business")
    assert biz.get("/api/investors/me").status_code == 403
    assert new_client().get("/api/businesses/me").status_code == 401
