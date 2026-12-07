"""Live MongoDB 7 test. Runs only when VB_TEST_MONGO_URL points at a real server (e.g. the vb-mongo container)."""
import os
import uuid

import pytest

from app.core.config import settings
from app.database import mongo

URL = os.environ.get("VB_TEST_MONGO_URL")
pytestmark = pytest.mark.skipif(not URL, reason="VB_TEST_MONGO_URL not set")


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setattr(settings, "mongo_url", URL)
    monkeypatch.setattr(settings, "mongo_db", f"vb_test_{uuid.uuid4().hex[:8]}")
    mongo.reset()
    db = mongo.get_db()
    assert db is not None
    yield db
    db.client.drop_database(db.name)
    mongo.reset()


def test_events_logs_audit_and_ttl(live):
    assert mongo.log_event("profile_view", 42, {"business_id": 7, "cnic": "35202-1234567-1"})
    assert mongo.log_app("WARNING", "venturebridge.test", "rejected request", "req-1")
    assert mongo.mirror_audit(1, "admin.override", "business", "7", {"reason": "evidence"})
    ev = live.analytics_events.find_one({"event": "profile_view"})
    assert ev["user_id"] == 42 and ev["properties"]["cnic"] == "[redacted]" and ev["ts"] is not None
    assert live.app_logs.count_documents({}) == 1 and live.audit_logs.count_documents({}) == 1
    ttl = {c: live[c].index_information()["ttl_ts"]["expireAfterSeconds"] for c in mongo.COLLECTIONS}
    assert ttl["app_logs"] == 90 * 86400 and ttl["audit_logs"] >= 365 * 86400
    assert mongo.status() == "ok"
    assert mongo.delete_user_events(42) == 1
    assert live.audit_logs.count_documents({}) == 1  # audit retained
