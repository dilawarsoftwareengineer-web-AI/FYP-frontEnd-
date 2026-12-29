"""Verification queue: order and filter by how long and why a submission is waiting."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.database.models import VerificationDocument
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import _fresh_db, db, make_admin  # noqa: F401
from tests.core.test_documents import biz, fake_ocr  # noqa: F401

QUEUE = "/api/admin/verifications?badge=awaiting"


def test_queue_filters_by_waiting_time_and_reason(biz, db):
    admin = make_admin()
    client, _, upload, run = biz
    client.put("/api/verification/details", json={"ntn_number": None})
    upload("tax")  # no NTN to compare with: the business has to act
    run()

    total = lambda query="": admin.get(f"{QUEUE}{query}").json()["total"]  # noqa: E731
    assert total() == 1
    assert total("&reason=owner_action") == 1
    assert total("&reason=admin_review") == 0
    assert total("&reason=unreadable") == 0
    assert total("&waiting_days=3") == 0

    for d in db.scalars(select(VerificationDocument)).all():
        d.uploaded_at = datetime.now(timezone.utc) - timedelta(days=5)
    db.commit()
    assert total("&waiting_days=3") == 1
    item = admin.get(f"{QUEUE}&sort=waiting").json()["items"][0]
    assert item["waiting_since"] and item["documents_awaiting"] == 1
    assert admin.get(f"{QUEUE}&reason=anything").status_code == 422
    assert admin.get(f"{QUEUE}&waiting_days=-1").status_code == 422


def test_escalation_marks_the_case_without_changing_the_badge_or_telling_the_owner(biz, db):
    admin = make_admin()
    client, profile, upload, run = biz
    upload("registration")
    before = run()["badge"]
    url = f"/api/admin/verifications/{profile['id']}/escalate"
    assert admin.post(url, json={"reason_code": "nonsense", "reason": "Look again"}).status_code == 422
    assert client.post(url, json={"reason_code": "second_opinion", "reason": "Look again"}).status_code == 403
    r = admin.post(url, json={"reason_code": "second_opinion", "reason": "Look again"})
    assert r.status_code == 200 and r.json()["badge"] == before
    assert admin.get("/api/admin/verifications?badge=escalated").json()["total"] == 1
    assert "Look again" not in client.get("/api/verification/review").text
