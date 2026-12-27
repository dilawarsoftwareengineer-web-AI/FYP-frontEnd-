"""Upload validation, mass assignment and stored-XSS handling."""
from __future__ import annotations

import os

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.database import models
from tests.security.conftest import (PNG_1PX, STORAGE_DIR, business_client, investor_client, make_admin, match, new_client,
                                     register)


# ------------------------------------------------------------------ uploads
from tests.messaging.e2e_helpers import chat_pair

def _upload(c, data, name="doc.png", ctype="image/png", doc_type=None):
    from app.verification import engine
    doc_type = doc_type or engine.DOC_TYPES[0]
    return c.post("/api/documents", data={"doc_type": doc_type}, files={"file": (name, data, ctype)})


def test_upload_wrong_magic_bytes_rejected():
    c, _ = business_client()
    r = _upload(c, b"#!/bin/sh\necho pwned\n" * 10, name="cnic.png", ctype="image/png")
    assert r.status_code == 415


def test_upload_html_disguised_as_pdf_rejected():
    c, _ = business_client()
    r = _upload(c, b"<html><script>alert(1)</script></html>", name="x.pdf", ctype="application/pdf")
    assert r.status_code == 415


def test_upload_declared_type_mismatch_rejected():
    c, _ = business_client()
    assert _upload(c, PNG_1PX, name="x.pdf", ctype="application/pdf").status_code == 415


def test_upload_oversized_rejected(monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    c, _ = business_client()
    big = PNG_1PX + b"\0" * (1024 * 1024)
    assert _upload(c, big).status_code == 413


def test_upload_empty_rejected():
    c, _ = business_client()
    assert _upload(c, b"").status_code in (400, 422)


def test_upload_invalid_doc_type_rejected():
    c, _ = business_client()
    assert _upload(c, PNG_1PX, doc_type="../../etc").status_code == 400


@pytest.mark.parametrize("name", ["../../../../evil.png", "..\\..\\..\\evil.png", "/etc/passwd", "C:\\Windows\\evil.png",
                                  "evil\x00.png", "a" * 1000 + ".png"])
def test_upload_path_traversal_filename_cannot_escape_storage(name, db):
    c, _ = business_client()
    before = set(os.listdir(os.path.dirname(STORAGE_DIR)))
    r = _upload(c, PNG_1PX, name=name)
    assert r.status_code in (202, 400, 422), r.text
    after = set(os.listdir(os.path.dirname(STORAGE_DIR)))
    assert before == after or after - before <= {os.path.basename(STORAGE_DIR)}, after - before
    if r.status_code == 202:
        doc = db.get(models.VerificationDocument, r.json()["document_id"])
        assert "/" not in doc.storage_key and "\\" not in doc.storage_key and ".." not in doc.storage_key
        assert len(doc.original_filename) <= 255
        stored = os.path.realpath(os.path.join(STORAGE_DIR, doc.storage_key))
        assert stored.startswith(os.path.realpath(STORAGE_DIR))


def test_admin_download_does_not_echo_user_filename(monkeypatch):
    from app.verification import redact
    monkeypatch.setattr(redact, "redacted_png", lambda *a: PNG_1PX)
    c, _ = business_client()
    r = _upload(c, PNG_1PX, name='x"; filename="evil.html')
    assert r.status_code == 202
    admin = make_admin()
    d = admin.get(f"/api/admin/documents/{r.json()['document_id']}/file")
    assert d.status_code == 200
    assert "evil" not in d.headers["content-disposition"]
    assert d.headers["content-type"].startswith("image/png")
    assert d.headers.get("x-content-type-options") == "nosniff"


# ------------------------------------------------------------------ mass assignment
ESCALATION = {"role": "admin", "user_id": 999, "id": 999, "tier": "Tier 1", "badge": "verified", "trust_score": 100,
              "average_rating": 5, "rating_count": 99, "is_active": True, "token_version": 0}


def test_business_profile_update_ignores_privileged_fields(db):
    c, bp = business_client()
    from tests.security.conftest import BUSINESS
    r = c.put("/api/businesses/me", json={**BUSINESS, **ESCALATION})
    assert r.status_code in (200, 422)
    row = db.get(models.BusinessProfile, bp["id"])
    db.refresh(row)
    assert row.badge != "verified" and row.trust_score != 100 and row.tier != "Tier 1"
    assert row.user_id == bp["user_id"] and row.rating_count == 0
    me = c.get("/api/auth/me").json()
    assert me["role"] == "business"


def test_investor_profile_update_ignores_privileged_fields(db):
    c, ip = investor_client()
    from tests.security.conftest import INVESTOR
    r = c.put("/api/investors/me", json={**INVESTOR, **ESCALATION})
    assert r.status_code in (200, 422)
    row = db.get(models.InvestorProfile, ip["id"])
    db.refresh(row)
    assert row.user_id == ip["user_id"]
    assert c.get("/api/auth/me").json()["role"] == "investor"


def test_register_cannot_self_assign_admin():
    r = new_client().post("/api/auth/register", json={"email": "x@example.com", "password": "Str0ngPassw0rd", "role": "admin"})
    assert r.status_code == 422


def test_financial_record_cannot_target_other_business(db):
    a, bp_a = business_client("a@example.com")
    b, bp_b = business_client("b@example.com", registration_number="REG-0002")
    r = a.post("/api/businesses/me/financials", json={"year": 2023, "revenue": "1", "business_id": bp_b["id"], "id": 1})
    assert r.status_code in (200, 201, 422)
    rows = db.scalars(select(models.FinancialRecord).where(models.FinancialRecord.business_id == bp_b["id"])).all()
    assert rows == []


def test_admin_user_patch_cannot_change_role(db):
    admin = make_admin()
    register("u@example.com", "business")
    uid = db.scalar(select(models.User.id).where(models.User.email == "u@example.com"))
    r = admin.patch(f"/api/admin/users/{uid}", json={"is_active": True, "reason": "routine check", "role": "admin"})
    assert r.status_code in (200, 422)
    db.expire_all()
    assert db.get(models.User, uid).role == "business"


def test_review_cannot_self_approve(db):
    inv, _ = investor_client()
    _, bp = business_client()
    r = inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 5, "text": "Great", "status": "approved"})
    assert r.status_code == 201
    review = db.get(models.Review, r.json()["review_id"])
    assert review.status == "pending"


# ------------------------------------------------------------------ XSS payloads
XSS = '<script>alert(document.cookie)</script><img src=x onerror=alert(1)>'


def _assert_safe_json(resp):
    assert resp.headers["content-type"].startswith("application/json")
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert "default-src 'none'" in resp.headers.get("content-security-policy", "")


def test_review_xss_payload_is_returned_only_as_json_data():
    inv, _ = investor_client()
    biz, bp = business_client()
    r = inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 4, "text": XSS})
    assert r.status_code == 201
    admin = make_admin()
    mod = admin.get("/api/admin/moderation")
    _assert_safe_json(mod)
    assert admin.patch(f"/api/admin/moderation/{r.json()['review_id']}",
                       json={"action": "approve", "reason": "test approval"}).status_code == 200
    lst = inv.get(f"/api/businesses/{bp['id']}/reviews")
    _assert_safe_json(lst)
    texts = [i.get("text") for i in lst.json()["items"]]
    assert texts and all(t is not None for t in texts)


def test_message_xss_payload_is_returned_only_as_json_data():
    inv, ip = investor_client()
    biz, bp = business_client()
    match(ip["id"], bp["id"])
    cid = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]}).json()["conv_id"]
    me, reader = chat_pair(inv, biz, cid)
    assert me.send(XSS).status_code == 201
    r = biz.get(f"/api/conversations/{cid}/messages")
    _assert_safe_json(r)
    assert reader.open(r.json()["items"][0]) == XSS


def test_profile_xss_in_name_is_returned_only_as_json_data():
    c, bp = business_client(name=XSS[:100])
    r = c.get(f"/api/businesses/{bp['id']}")
    _assert_safe_json(r)


def test_review_text_length_bounded():
    inv, _ = investor_client()
    _, bp = business_client()
    assert inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 4, "text": "x" * 5000}).status_code == 422


def test_message_body_length_bounded():
    inv, ip = investor_client()
    biz, bp = business_client()
    match(ip["id"], bp["id"])
    cid = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]}).json()["conv_id"]
    me, _ = chat_pair(inv, biz, cid)
    assert me.send("x" * 100_000).status_code in (413, 422)


def test_error_responses_do_not_leak_stack_traces():
    c = new_client()
    r = c.post("/api/auth/login", content=b"{not json", headers={"content-type": "application/json"})
    assert r.status_code in (400, 422)
    assert "Traceback" not in r.text and 'File "' not in r.text
