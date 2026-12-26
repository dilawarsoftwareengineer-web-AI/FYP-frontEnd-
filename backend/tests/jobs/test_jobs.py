import threading
import time

import pytest
from sqlalchemy import select

from app.database import models
from app.database.session import SessionLocal
from app.jobs import service
from app.jobs.models import BackgroundJob
from app.jobs.runner import InProcessRunner, Worker
from tests.core.conftest import business_client, make_admin


@pytest.fixture
def biz():
    c, bp = business_client()
    # setting up a business queues follow-up refresh jobs; start each test with an empty queue
    s = SessionLocal()
    s.query(BackgroundJob).delete()
    s.commit()
    s.close()
    return c, bp


@pytest.fixture
def handlers(monkeypatch):
    h = dict(service.HANDLERS)
    monkeypatch.setattr(service, "HANDLERS", h)
    monkeypatch.setattr(service, "BACKOFF_BASE_SECONDS", 0)
    return h


def _job(job_id):
    s = SessionLocal()
    j = s.get(BackgroundJob, job_id)
    s.expunge(j)
    s.close()
    return j


def _badge(business_id):
    s = SessionLocal()
    b = s.get(models.BusinessProfile, business_id).badge
    s.close()
    return b


def test_enqueue_deduplicates_queued_jobs(db, biz):
    _, bp = biz
    a = service.enqueue_verification(db, bp["id"])
    b = service.enqueue_verification(db, bp["id"])
    assert a.id == b.id
    r = service.enqueue_report(db, bp["id"])
    assert r.id != a.id
    assert len(db.scalars(select(BackgroundJob)).all()) == 2


def test_idempotency_key_returns_same_job(db, biz):
    _, bp = biz
    a = service.enqueue_report(db, bp["id"], idempotency_key="upload-42")
    s2 = SessionLocal()
    b = service.enqueue_report(s2, bp["id"], idempotency_key="upload-42")
    s2.close()
    assert a.id == b.id


def test_new_job_can_queue_while_one_runs(db, biz, handlers):
    _, bp = biz
    a = service.enqueue_verification(db, bp["id"])
    claimed = service.claim_next(db)
    assert claimed.id == a.id and claimed.status == "running"
    b = service.enqueue_verification(db, bp["id"])
    assert b.id != a.id
    assert service.claim_next(db, who="w2").id == b.id
    assert service.claim_next(db, who="w3") is None  # nothing left; no double claim


def test_concurrent_claims_never_double_run(biz):
    _, bp = biz
    s = SessionLocal()
    service.enqueue_report(s, bp["id"])
    s.close()
    got = []

    def claim():
        x = SessionLocal()
        try:
            j = service.claim_next(x)
            if j:
                got.append(j.id)
        except Exception:  # sqlite lock contention counts as "did not claim"
            pass
        finally:
            x.close()

    ts = [threading.Thread(target=claim) for _ in range(5)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(got) == 1


def test_retries_then_failed(db, biz, handlers):
    _, bp = biz
    calls = []

    def boom(hs, job):
        calls.append(job.attempts)
        raise RuntimeError("transient OCR engine error")

    handlers["verification"] = boom
    j = service.enqueue_verification(db, bp["id"], max_attempts=3)
    for _ in range(3):
        assert service.run_once(SessionLocal) is not None
    assert service.run_once(SessionLocal) is None
    final = _job(j.id)
    assert final.status == "failed" and final.attempts == 3 and "transient OCR" in final.last_error
    assert calls == [1, 2, 3]
    assert _badge(bp["id"]) != "Verified"


def test_permanent_error_fails_immediately(db, biz, handlers):
    _, bp = biz

    def perm(hs, job):
        raise service.PermanentJobError("profile incomplete")

    handlers["report"] = perm
    j = service.enqueue_report(db, bp["id"])
    service.run_once(SessionLocal)
    assert _job(j.id).status == "failed" and _job(j.id).attempts == 1


def test_failed_handler_cannot_mark_verified(db, biz, handlers):
    _, bp = biz

    def half_done(hs, job):
        b = hs.get(models.BusinessProfile, job.business_id)
        b.badge = "Verified"
        hs.flush()
        raise RuntimeError("crash after setting badge")

    handlers["verification"] = half_done
    j = service.enqueue_verification(db, bp["id"], max_attempts=1)
    service.run_once(SessionLocal)
    assert _job(j.id).status == "failed"
    assert _badge(bp["id"]) != "Verified"


def test_timed_out_job_late_commit_is_refused(db, biz, handlers):
    _, bp = biz
    release = threading.Event()
    outcome = {}

    def slow(hs, job):
        b = hs.get(models.BusinessProfile, job.business_id)
        b.badge = "Verified"
        release.wait(10)
        try:
            hs.commit()
            outcome["committed"] = True
        except service.JobAborted:
            outcome["aborted"] = True
            raise
        return {}

    handlers["verification"] = slow
    j = service.enqueue_verification(db, bp["id"], max_attempts=1)
    s = SessionLocal()
    claimed = service.claim_next(s)
    s.close()
    status = service.execute(SessionLocal, claimed, timeout=0.5)
    assert status == "failed" and "timeout" in _job(j.id).last_error
    release.set()
    for _ in range(50):
        if outcome:
            break
        time.sleep(0.1)
    assert outcome == {"aborted": True}
    assert _badge(bp["id"]) != "Verified"


def test_success_records_result(db, biz, handlers):
    _, bp = biz
    handlers["verification"] = lambda hs, job: {"trust_score": 10, "badge": "Unverified", "tier": None}
    j = service.enqueue_verification(db, bp["id"])
    service.run_once(SessionLocal)
    f = _job(j.id)
    assert f.status == "succeeded" and f.result["trust_score"] == 10 and f.lock_token is None


def test_real_verification_handler_without_documents_does_not_verify(db, biz):
    """Uses the real verification pipeline: no uploaded documents must never produce Verified."""
    _, bp = biz
    j = service.enqueue_verification(db, bp["id"])
    service.run_once(SessionLocal)
    f = _job(j.id)
    assert f.status in ("succeeded", "failed", "queued")
    assert _badge(bp["id"]) != "Verified"


def test_stale_running_job_is_reclaimed(db, biz, handlers, monkeypatch):
    _, bp = biz
    monkeypatch.setattr(service, "STALE_GRACE_SECONDS", 0)
    j = service.enqueue_verification(db, bp["id"], timeout_seconds=1, max_attempts=2)
    service.claim_next(db)
    time.sleep(1.2)
    s = SessionLocal()
    assert service.reclaim_stale(s) == 1
    s.close()
    f = _job(j.id)
    assert f.status == "queued" and "stale" in f.last_error


def test_worker_graceful_stop_and_inprocess_runner(db, biz, handlers):
    _, bp = biz
    started, release = threading.Event(), threading.Event()

    def slow(hs, job):
        started.set()
        release.wait(5)
        return {"ok": True}

    handlers["report"] = slow
    j = service.enqueue_report(db, bp["id"])
    r = InProcessRunner(SessionLocal, poll_interval=0.05)
    r.start()
    assert started.wait(5)
    r.worker.request_stop()
    release.set()
    r.stop(timeout=5)
    assert not r.thread.is_alive()
    assert _job(j.id).status == "succeeded"  # current job finished before stopping
    w = Worker(SessionLocal, poll_interval=0.01)
    w.request_stop()
    assert w.run() == 0


def test_admin_failed_job_visibility_and_retry(db, biz, handlers):
    biz_client, bp = biz

    def boom(hs, job):
        raise service.PermanentJobError("OCR failed: unreadable document")

    handlers["verification"] = boom
    j = service.enqueue_verification(db, bp["id"])
    service.run_once(SessionLocal)
    admin = make_admin()
    assert biz_client.get("/api/admin/jobs").status_code == 403
    r = admin.get("/api/admin/jobs", params={"status": "failed"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1 and body["counts"]["failed"] == 1
    assert body["items"][0]["last_error"].startswith("PermanentJobError")
    assert "storage_key" not in body["items"][0]["result"]
    r = admin.post(f"/api/admin/jobs/{j.id}/retry")
    assert r.status_code == 202 and r.json()["status"] == "queued" and r.json()["id"] != j.id
    assert admin.post(f"/api/admin/jobs/{r.json()['id']}/retry").status_code == 409
    # owner can see own job status
    assert biz_client.get(f"/api/jobs/{j.id}").json()["status"] == "failed"


def test_worker_cli_once(db, biz, handlers):
    from app.jobs import worker
    _, bp = biz
    handlers["report"] = lambda hs, job: {"ok": True}
    j = service.enqueue_report(db, bp["id"])
    assert worker.main(["--once"]) == 0
    assert _job(j.id).status == "succeeded"
