import io

from sqlalchemy import select

from app.database.models import AuditLog, FraudAlert, VerificationDocument
from app.storage import service as storage
from tests.core.conftest import business_client, investor_client, make_admin


def test_rating_replace_and_moderation_flow():
    _, bp = business_client()
    inv, _ = investor_client()
    inv2, _ = investor_client("i2@example.com")
    biz2, _ = business_client("b2@example.com", name="Another Co")
    assert inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 6}).status_code == 422
    assert biz2.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 4}).status_code == 403
    r = inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 2, "text": "Good synthetic team"}).json()
    assert r["status"] == "pending"
    r = inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 4}).json()
    assert r["replaced"] and r["rating_count"] == 1
    inv2.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 5})
    listing = inv.get(f"/api/businesses/{bp['id']}/reviews").json()
    assert listing["average"] == 4.5 and listing["total"] == 0  # pending review hidden

    admin = make_admin()
    queue = admin.get("/api/admin/moderation").json()
    assert queue["total"] == 1
    rid = queue["items"][0]["id"]
    assert admin.patch(f"/api/admin/moderation/{rid}", json={"action": "approve"}).status_code == 422  # reason required
    assert admin.patch(f"/api/admin/moderation/{rid}", json={"action": "approve", "reason": "Meets guidelines"}).status_code == 200
    assert inv.get(f"/api/businesses/{bp['id']}/reviews").json()["total"] == 1


def test_verification_override_requires_reason_and_audits(db):
    biz, bp = business_client()
    admin = make_admin()
    r = admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve", "reason_code": "documents_consistent", "reason": ""})
    assert r.status_code == 422
    r = admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve", "reason_code": "documents_consistent", "reason": "Documents checked manually"})
    assert r.status_code == 200 and r.json()["badge"] == "verified"
    entry = db.scalar(select(AuditLog).where(AuditLog.action == "admin.verification_override"))
    assert entry.details["reason"] == "Documents checked manually" and entry.actor_id is not None
    logs = admin.get("/api/admin/audit-logs", params={"action": "admin."}).json()
    assert logs["total"] >= 1
    assert biz.get("/api/notifications").json()["unread"] >= 1


def test_admin_analytics_matches_counts():
    business_client()
    investor_client()
    admin = make_admin()
    a = admin.get("/api/admin/analytics", params={"period": 30}).json()
    assert a["user_growth"]["total"] == {"business": 1, "investor": 1, "admin": 1}
    assert a["verification_throughput"]["badges"]["not_verified"] == 1
    assert a["match_conversion"]["conversations_total"] == 0


def test_admin_users_and_alerts(db):
    biz, bp = business_client()
    admin = make_admin()
    users = admin.get("/api/admin/users", params={"role": "business"}).json()
    assert users["total"] == 1
    uid = users["items"][0]["id"]
    assert admin.patch(f"/api/admin/users/{uid}", json={"is_active": False, "reason": "Policy violation test"}).status_code == 200
    assert biz.get("/api/auth/me").status_code == 401
    db.add(FraudAlert(business_id=bp["id"], metric="revenue", value=1e9, zscore=4.2, severity="high"))
    db.commit()
    alerts = admin.get("/api/admin/alerts", params={"status": "open"}).json()
    assert alerts["total"] == 1
    r = admin.patch(f"/api/admin/alerts/{alerts['items'][0]['id']}", json={"status": "dismissed", "reason": "Verified with owner"})
    assert r.json()["status"] == "dismissed"


def test_encrypted_storage_and_admin_download(db):
    _, bp = business_client()
    pdf = b"%PDF-1.4\n synthetic test document \n%%EOF"
    stored = storage.save_upload(pdf, "doc.pdf")
    raw = (storage._root() / f"{stored.storage_key}.bin").read_bytes()
    assert b"synthetic test document" not in raw
    assert storage.read_bytes(stored.storage_key) == pdf
    db.add(VerificationDocument(business_id=bp["id"], doc_type="registration", original_filename="doc.pdf", storage_key=stored.storage_key,
                                content_type=stored.content_type, size_bytes=stored.size_bytes, sha256=stored.sha256))
    db.commit()
    doc_id = db.scalar(select(VerificationDocument.id))
    admin = make_admin()
    r = admin.get(f"/api/admin/documents/{doc_id}/file")
    # An administrator never receives the stored file: it is redacted, or withheld when that cannot be done.
    assert r.status_code == 409 and r.json()["error"]["code"] == "redaction_unavailable"
    assert b"synthetic test document" not in r.content
    assert db.scalar(select(AuditLog).where(AuditLog.action == "admin.document_withheld"))


def test_upload_validation():
    import pytest
    from app.core.errors import AppError
    with pytest.raises(AppError) as e:
        storage.validate_upload(b"MZ\x90\x00 not allowed", "evil.exe")
    assert e.value.status_code == 415
    with pytest.raises(AppError) as e:
        storage.validate_upload(b"%PDF-1.4", "fake.png")
    assert e.value.status_code == 415
    with pytest.raises(AppError) as e:
        storage.validate_upload(b"%PDF-" + b"0" * (11 * 1024 * 1024), "big.pdf")
    assert e.value.status_code == 413
