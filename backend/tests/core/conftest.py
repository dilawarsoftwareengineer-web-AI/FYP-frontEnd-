import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="vb-core-tests-")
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
from app.database import models  # noqa: E402,F401
from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.security.passwords import hash_password  # noqa: E402

PASSWORD = "Str0ngPassw0rd"


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
    OUTBOX.clear()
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


BUSINESS = {"name": "Synthetic Agritech Pvt Ltd", "owner_name": "Test Owner", "owner_cnic": "35202-1234567-1",
            "registration_number": "REG-0001", "sector": "Agritech", "description": "Synthetic test business",
            "year_established": 2020, "funding_sought": "5000000.00", "business_type": "startup"}

INVESTOR = {"display_name": "Synthetic Capital", "organization": "Test Fund", "sectors": ["Agritech", "Fintech"],
            "stages": ["early", "growth"], "ticket_min": "1000000", "ticket_max": "10000000"}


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


def set_badge(business_id: int, badge: str, trust: int | None = None):
    s = SessionLocal()
    bp = s.get(models.BusinessProfile, business_id)
    bp.badge = badge
    if trust is not None:
        bp.trust_score = trust
    s.commit()
    s.close()
