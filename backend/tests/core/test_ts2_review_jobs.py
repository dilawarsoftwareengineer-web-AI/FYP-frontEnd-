"""TS-2 disputes and background re-evaluation: a second reviewer, appeals and the re-assessment job."""
from __future__ import annotations

from sqlalchemy import select

from app.core.config import settings
from app.database.models import BusinessProfile, FraudAlert, utcnow
from app.database.session import SessionLocal
from app.jobs import scheduler, service as jobs
from app.jobs.models import BackgroundJob
from app.trust import service as trust
from app.trust.models import Ts2Assessment
from tests.core.conftest import make_admin
from tests.core.test_ts2_workflow import *  # noqa: F401,F403
from tests.core.test_ts2_workflow import SIX


def _queued(db):
    db.expire_all()
    return db.scalars(select(BackgroundJob).where(BackgroundJob.kind == "ts2_reassess",
                                                  BackgroundJob.status == "queued")).all()


def _drain():
    while jobs.run_once(SessionLocal, kinds=("ts2_reassess",)):
        pass


def _falsify(db, business_id, actor_id):
    alert = FraudAlert(business_id=business_id, metric="verification:registration", value=1.0, severity="high",
                       status="confirmed", details={}, resolved_by=actor_id, resolved_at=utcnow(),
                       resolution_reason="Synthetic forgery")
    db.add(alert)
    db.commit()
    return alert.id


def test_a_change_queues_one_reassessment_and_the_job_records_it(case, db):
    owner, _, profile, _, _, approve, _ = case
    _drain()
    for t in SIX:
        approve(t)
    queued = _queued(db)
    assert [j.business_id for j in queued] == [profile["id"]]  # many triggers, one waiting job
    before = len(db.scalars(select(Ts2Assessment)).all())
    _drain()
    db.expire_all()
    rows = db.scalars(select(Ts2Assessment).order_by(Ts2Assessment.id)).all()
    assert len(rows) == before + 1 and rows[-1].trigger == "background"
    trust.schedule(db, profile["id"])
    _drain()
    assert len(db.scalars(select(Ts2Assessment)).all()) == len(rows)  # same result, nothing stored twice


def test_the_daily_sweep_exists_only_while_the_preview_is_on(case, db, monkeypatch):
    _drain()
    scheduler.enqueue_due(SessionLocal, now=5_000_000)
    assert [j.business_id for j in _queued(db)] == [None]
    _drain()
    monkeypatch.setattr(settings, "trust_policy_ts2", "off")
    scheduler.enqueue_due(SessionLocal, now=9_000_000)
    trust.schedule(db, None)
    assert _queued(db) == []


def test_a_falsification_is_appealed_to_a_second_reviewer(case, db):
    owner, admin, profile, upload_url, _, approve, mine = case
    from app.database.models import User

    first = db.scalar(select(User.id).where(User.role == "admin"))
    approve("registration")
    alert = _falsify(db, profile["id"], first)
    assert mine()["assessment"]["published"] == 0
    early = owner.post("/api/verification/appeal", json={"statement": "The document is genuine, please look again."})
    assert early.status_code == 409 and early.json()["error"]["code"] == "new_evidence_required"
    approve("registration")
    filed = owner.post("/api/verification/appeal", json={"statement": "The document is genuine, please look again."})
    assert filed.status_code == 201, filed.text

    second = make_admin("second-reviewer@example.com")
    body = {"status": "granted", "response": "The registry copy matches the upload."}
    url = f"/api/admin/verifications/{profile['id']}/appeal"
    refused = admin.post(url, json=body)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "second_reviewer_required"
    granted = second.post(url, json=body)
    assert granted.status_code == 200, granted.text
    db.expire_all()
    assert db.get(FraudAlert, alert).status == "dismissed"
    assert mine()["assessment"]["published"] != 0


def test_with_the_preview_off_a_confirmed_flag_is_not_appealable(case, db, monkeypatch):
    owner, _, profile, _, _, approve, _ = case
    from app.database.models import User

    _falsify(db, profile["id"], db.scalar(select(User.id).where(User.role == "admin")))
    approve("registration")
    monkeypatch.setattr(settings, "trust_policy_ts2", "off")
    refused = owner.post("/api/verification/appeal", json={"statement": "Please look at this again, thank you."})
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "nothing_to_appeal"
