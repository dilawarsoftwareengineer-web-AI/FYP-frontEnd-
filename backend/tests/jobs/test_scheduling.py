"""Periodic scheduling, new job types, worker monitoring and event follow-ups."""
from __future__ import annotations

from sqlalchemy import select

from app.database import models
from app.database.session import SessionLocal
from app.jobs import scheduler, service
from app.jobs.models import BackgroundJob, PlatformSnapshot
from app.jobs.runner import Worker
from tests.jobs.conftest import *  # noqa: F401,F403
from tests.jobs.conftest import _fresh_db, db  # noqa: F401


def _jobs(kind=None):
    s = SessionLocal()
    rows = s.scalars(select(BackgroundJob).order_by(BackgroundJob.id)).all()
    s.close()
    return [j for j in rows if kind is None or j.kind == kind]


def _drain():
    while service.run_once(SessionLocal) is not None:
        pass


def test_periodic_jobs_are_created_once_per_slot(db):
    first = scheduler.enqueue_due(SessionLocal, now=1_000_000)
    assert scheduler.enqueue_due(SessionLocal, now=1_000_010) == first
    _drain()
    assert scheduler.enqueue_due(SessionLocal, now=1_000_020) == first  # finished, still the same slot
    assert len(_jobs()) == len(scheduler.SCHEDULE)
    assert all(j.status == "succeeded" for j in _jobs()), [j.last_error for j in _jobs()]
    scheduler.enqueue_due(SessionLocal, now=1_000_000 + 2 * 24 * 3600)
    assert len(_jobs()) == 2 * len(scheduler.SCHEDULE)


def test_financial_change_queues_prediction_refresh(db):
    c, bp = business_client()
    assert any(j.business_id == bp["id"] for j in _jobs("analytics_refresh"))
    _drain()
    assert _jobs("analytics_refresh")[-1].status == "succeeded"


def test_rollup_writes_one_snapshot_per_day(db):
    business_client()
    for _ in range(2):
        service.enqueue(db, "analytics_rollup", None)
        _drain()
    s = SessionLocal()
    rows = s.scalars(select(PlatformSnapshot)).all()
    s.close()
    assert len(rows) == 1 and rows[0].metrics["users_by_role"]["business"] == 1


def test_worker_heartbeat_and_admin_monitoring(db):
    Worker(SessionLocal, poll_interval=0.01, schedule=True).run(max_jobs=1)
    admin = make_admin()
    body = admin.get("/api/admin/jobs").json()
    assert body["workers"] and body["workers"][0]["alive"]
    assert {s["kind"] for s in body["schedule"]} == set(scheduler.SCHEDULE)
    assert admin.post("/api/admin/jobs/run/rank_all").status_code == 202
    assert admin.post("/api/admin/jobs/run/verification").status_code == 422


def test_business_sees_only_own_jobs_and_no_admin_routes(db):
    c1, bp1 = business_client()
    c2, bp2 = business_client(email="second@example.com")
    ids = {j["business_id"] for j in c1.get("/api/businesses/me/jobs").json()["items"]}
    assert ids == {bp1["id"]}
    other = next(j for j in _jobs() if j.business_id == bp2["id"])
    assert c1.get(f"/api/jobs/{other.id}").status_code == 404
    assert c1.post("/api/admin/jobs/run/rank_all").status_code == 403
    assert c1.get("/api/admin/platform-snapshots").status_code == 403
