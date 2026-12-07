import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="vb-data-tests-")
# Honour an explicit PostgreSQL URL (VB_TEST_PG_URL); otherwise isolated SQLite.
os.environ.update({
    "ENVIRONMENT": "test",
    "DATABASE_URL": os.environ.get("VB_TEST_PG_URL") or f"sqlite:///{_TMP}/test.db".replace("\\", "/"),
    "BCRYPT_ROUNDS": "4",
    "STORAGE_DIR": os.path.join(_TMP, "storage"),
    "SMTP_HOST": "",
    "AUTH_RATE_LIMIT_PER_MINUTE": "1000",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.ratelimit import limiter  # noqa: E402
from app.database import models  # noqa: E402,F401
from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

try:  # register optional module tables so FK cascades are exercised too
    from app.jobs import models as _jobs  # noqa: F401
except Exception:  # noqa: BLE001
    pass

PASSWORD = "Str0ngPassw0rd"


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
    yield


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


def register(email: str, role: str) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/auth/register", json={"email": email, "password": PASSWORD, "role": role})
    assert r.status_code == 201, r.text
    tok = c.cookies.get("vb_csrf")
    if tok:
        c.headers["X-CSRF-Token"] = tok
    return c
