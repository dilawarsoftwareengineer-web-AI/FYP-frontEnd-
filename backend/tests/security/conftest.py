"""Shared fixtures for the SECURITY-QA suite.

Every user, profile and document here is synthetic test data created inside a
throw-away SQLite database. Nothing is presented as real.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="vb-security-tests-")
os.environ.update({
    "ENVIRONMENT": "test",
    "DATABASE_URL": f"sqlite:///{_TMP}/test.db".replace("\\", "/"),
    "BCRYPT_ROUNDS": "4",
    "STORAGE_DIR": os.path.join(_TMP, "storage"),
    "SMTP_HOST": "",
    "AUTH_RATE_LIMIT_PER_MINUTE": "1000",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth.email import OUTBOX  # noqa: E402
from app.core.ratelimit import limiter  # noqa: E402
from app.database import models  # noqa: E402
from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.security.passwords import hash_password  # noqa: E402

PASSWORD = "Str0ngPassw0rd"
STORAGE_DIR = os.environ["STORAGE_DIR"]

BUSINESS = {"name": "Synthetic Agritech Pvt Ltd", "owner_name": "Test Owner", "owner_cnic": "35202-1234567-1",
            "registration_number": "REG-0001", "sector": "Agritech", "description": "Synthetic test business",
            "year_established": 2020, "funding_sought": "5000000.00", "business_type": "startup"}
INVESTOR = {"display_name": "Synthetic Capital", "organization": "Test Fund", "sectors": ["Agritech", "Fintech"],
            "stages": ["early", "growth"], "ticket_min": "1000000", "ticket_max": "10000000"}


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
    OUTBOX.clear()
    try:
        from app.assistant import api as assistant_api
        assistant_api._hits.clear()
    except Exception:  # noqa: BLE001
        pass
    yield


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


def new_client() -> TestClient:
    return TestClient(app)


def csrf(client: TestClient) -> None:
    token = client.cookies.get("vb_csrf")
    if token:
        client.headers["X-CSRF-Token"] = token


def anon_client() -> TestClient:
    """Unauthenticated client that still holds a valid CSRF pair, so CSRF never masks a missing 401."""
    c = new_client()
    c.get("/api/auth/csrf")
    csrf(c)
    return c


def register(email: str, role: str, password: str = PASSWORD) -> TestClient:
    c = new_client()
    r = c.post("/api/auth/register", json={"email": email, "password": password, "role": role})
    assert r.status_code == 201, r.text
    csrf(c)
    return c


def make_admin(email: str = "admin@example.com") -> TestClient:
    s = SessionLocal()
    s.add(models.User(email=email, password_hash=hash_password(PASSWORD), role="admin"))
    s.commit()
    s.close()
    c = new_client()
    r = c.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    csrf(c)
    return c


def business_client(email="biz@example.com", **overrides):
    c = register(email, "business")
    r = c.put("/api/businesses/me", json={**BUSINESS, **overrides})
    assert r.status_code == 200, r.text
    return c, r.json()


def investor_client(email="inv@example.com", **overrides):
    c = register(email, "investor")
    r = c.put("/api/investors/me", json={**INVESTOR, **overrides})
    assert r.status_code == 200, r.text
    return c, r.json()


def set_badge(business_id: int, badge: str):
    s = SessionLocal()
    s.get(models.BusinessProfile, business_id).badge = badge
    s.commit()
    s.close()


def match(investor_id: int, business_id: int):
    s = SessionLocal()
    s.add(models.Recommendation(investor_id=investor_id, business_id=business_id, sector_sim=0.8, stage_match=1.0,
                                amount_compat=0.5, score=0.8))
    s.commit()
    s.close()


PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c63000100000500010d0a2db40000000049454e44ae426082")
