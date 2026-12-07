"""DATA-LAYER tests: constraints, Decimal money, privacy deletion, retention, Mongo fallback, startup checks."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings, settings
from app.core.startup import StartupConfigError, validate_runtime
from app.database import mongo
from app.database.models import (AccountDeletionRequest, AuditLog, BusinessProfile, FinancialRecord, Message,
                                 Conversation, InvestorProfile, Prediction, Review, User, VerificationDocument)
from app.security import privacy
from app.storage import service as storage

from .conftest import PASSWORD, register


def _business(db, email="biz@example.com") -> BusinessProfile:
    user = db.scalar(select(User).where(User.email == email))
    b = BusinessProfile(user_id=user.id, name="Synthetic Test Co", owner_cnic="35202-1234567-1", sector="Software",
                        year_established=2020, funding_sought=Decimal("1500000.50"), business_type="startup")
    db.add(b)
    db.commit()
    return b


def _doc(db, b: BusinessProfile, doc_type="cnic") -> VerificationDocument:
    key = storage.store_bytes(b"%PDF-1.4 synthetic test bytes")
    ocr = storage.store_bytes(b"synthetic ocr text")
    d = VerificationDocument(business_id=b.id, doc_type=doc_type, original_filename="x.pdf", storage_key=key,
                             content_type="application/pdf", size_bytes=10, sha256="0" * 64, status="processed",
                             ocr_text_ref=ocr)
    db.add(d)
    db.commit()
    return d


# ------------------------------------------------------------------ constraints / types
@pytest.mark.parametrize("bad", [
    lambda b: Review(business_id=b.id, investor_id=None, stars=6, text="x"),
    lambda b: Prediction(business_id=b.id, health_score=101),
    lambda b: Prediction(business_id=b.id, success_prob=1.5),
    lambda b: FinancialRecord(business_id=b.id, year=2024, revenue=Decimal("-1")),
])
def test_check_constraints_enforced(db, bad):
    register("biz@example.com", "business")
    b = _business(db)
    db.add(bad(b))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_unique_business_year_and_decimal_roundtrip(db):
    register("biz@example.com", "business")
    b = _business(db)
    db.add(FinancialRecord(business_id=b.id, year=2024, revenue=Decimal("12345678901234.56")))
    db.commit()
    db.expire_all()
    rec = db.scalar(select(FinancialRecord).where(FinancialRecord.business_id == b.id))
    assert isinstance(rec.revenue, Decimal) and rec.revenue == Decimal("12345678901234.56")
    assert db.get(BusinessProfile, b.id).funding_sought == Decimal("1500000.50")
    db.add(FinancialRecord(business_id=b.id, year=2024, revenue=Decimal("1")))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


# ------------------------------------------------------------------ privacy deletion
def test_account_deletion_removes_documents_files_and_user(db):
    c = register("biz@example.com", "business")
    b = _business(db)
    d = _doc(db, b)
    keys = [d.storage_key, d.ocr_text_ref]
    bid = b.id
    assert all(storage._path(k).exists() for k in keys)

    assert c.post("/api/account/deletion", json={"password": "wrong-password"}).status_code == 400
    r = c.post("/api/account/deletion", json={"password": PASSWORD})
    assert r.status_code == 202, r.text
    body = r.json()
    assert body["status"] == "completed"
    due = datetime.fromisoformat(body["due_by"])
    req = datetime.fromisoformat(body["requested_at"])
    assert due - req == timedelta(days=settings.deletion_grace_days) and settings.deletion_grace_days <= 30

    db.expire_all()
    assert db.scalar(select(User).where(User.email == "biz@example.com")) is None
    assert db.get(BusinessProfile, bid) is None
    assert db.scalars(select(VerificationDocument)).all() == []
    assert not any(storage._path(k).exists() for k in keys)
    # Session is dead: the account no longer exists.
    assert c.get("/api/auth/me").status_code == 401
    # Audit evidence retained without personal data.
    actions = [a.action for a in db.scalars(select(AuditLog))]
    assert "privacy.deletion_requested" in actions and "privacy.account_deleted" in actions


def test_deletion_cascades_messages_and_profile(db):
    register("biz@example.com", "business")
    register("inv@example.com", "investor")
    b = _business(db)
    inv_user = db.scalar(select(User).where(User.email == "inv@example.com"))
    ip = InvestorProfile(user_id=inv_user.id, display_name="Synthetic Investor", ticket_min=Decimal("0"),
                         ticket_max=Decimal("100"), stages=[])
    db.add(ip)
    db.commit()
    conv = Conversation(investor_id=ip.id, business_id=b.id)
    db.add(conv)
    db.commit()
    db.add(Message(conversation_id=conv.id, sender_id=inv_user.id, ciphertext=b"x", nonce=b"y"))
    db.commit()
    ip_id, b_id = ip.id, b.id
    req = privacy.request_account_deletion(db, inv_user)
    req_id = req.id
    out = privacy.process_deletion_requests(db)
    assert out == {"pending": 1, "completed": 1, "overdue_at_start": 0, "failed": 0}
    db.expire_all()
    assert db.get(InvestorProfile, ip_id) is None
    assert db.scalars(select(Message)).all() == []
    assert db.get(AccountDeletionRequest, req_id).status == "completed"
    assert db.get(BusinessProfile, b_id) is not None  # the other party is untouched


def test_business_document_purge_resets_badge(db):
    c = register("biz@example.com", "business")
    b = _business(db)
    b.badge, b.trust_score = "verified", 88
    db.commit()
    d = _doc(db, b)
    doc_key, bid = d.storage_key, b.id
    r = c.post("/api/account/documents/purge", json={"password": PASSWORD})
    assert r.status_code == 200, r.text
    assert r.json()["documents"] == 1 and r.json()["files"] == 2
    db.expire_all()
    b = db.get(BusinessProfile, bid)
    assert b.badge == "not_verified" and b.trust_score is None
    assert not storage._path(doc_key).exists()


def test_investor_cannot_purge_documents():
    c = register("inv@example.com", "investor")
    assert c.post("/api/account/documents/purge", json={"password": PASSWORD}).status_code == 403


def test_retention_purges_old_audit_and_orphans(db, tmp_path):
    old = datetime.now(timezone.utc) - timedelta(days=settings.audit_log_retention_days + 1)
    db.add(AuditLog(action="old", entity="x", details={}, created_at=old))
    db.add(AuditLog(action="new", entity="x", details={}))
    db.commit()
    orphan = storage.store_bytes(b"orphan")
    out = privacy.run_retention(db, sweep_min_age_hours=0)
    assert out["audit_logs_purged"] == 1
    assert out["orphan_files_removed"] >= 1
    assert not storage._path(orphan).exists()
    assert [a.action for a in db.scalars(select(AuditLog))] == ["new"]


def test_purge_command_dry_run(capsys):
    from scripts import purge_data
    assert purge_data.main(["--dry-run"]) == 0
    assert '"pending_deletion_requests": 0' in capsys.readouterr().out


# ------------------------------------------------------------------ MongoDB fallback
def test_mongo_absent_is_graceful(monkeypatch):
    monkeypatch.setattr(settings, "mongo_url", None)
    mongo.reset()
    assert mongo.log_event("profile_view", 1) is False
    assert mongo.status() == "disabled"


def test_mongo_unreachable_is_graceful(monkeypatch):
    monkeypatch.setattr(settings, "mongo_url", "mongodb://127.0.0.1:1/?directConnection=true")
    monkeypatch.setattr(settings, "mongo_timeout_ms", 300)
    mongo.reset()
    try:
        assert mongo.log_event("profile_view", 1) is False
        assert mongo.status() == "unavailable"
    finally:
        mongo.reset()


def test_scrub_removes_sensitive_keys():
    out = mongo._scrub({"owner_cnic": "35202-1234567-1", "nested": {"password": "p", "ok": 1}})
    assert out == {"owner_cnic": "[redacted]", "nested": {"password": "[redacted]", "ok": 1}}


# ------------------------------------------------------------------ startup validation
def test_startup_rejects_sqlite_in_production(tmp_path):
    import base64, os
    k = base64.b64encode(os.urandom(32)).decode()
    cfg = Settings(environment="production", secret_key="x" * 40, message_encryption_key=k, storage_encryption_key=k,
                   cookie_secure=True, database_url="sqlite:///x.db", storage_dir=str(tmp_path), _env_file=None)
    with pytest.raises(StartupConfigError):
        validate_runtime(cfg)
    ok = cfg.model_copy(update={"database_url": "postgresql+psycopg://u:p@h/db"})
    validate_runtime(ok)


@pytest.mark.parametrize("kw", [{"deletion_grace_days": 31}, {"audit_log_retention_days": 30},
                                {"mongo_url": "http://x"}, {"database_url": "mysql://x"}])
def test_settings_validation(kw):
    with pytest.raises(ValueError):
        Settings(_env_file=None, **kw)


def test_health_reports_mongo():
    from fastapi.testclient import TestClient
    from app.main import app
    body = TestClient(app).get("/api/health").json()
    assert body["database"] == "ok" and body["mongodb"] in ("disabled", "ok", "unavailable")
