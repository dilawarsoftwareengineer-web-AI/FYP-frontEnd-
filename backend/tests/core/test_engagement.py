"""Engagement features + admin batch / re-upload. All data is synthetic, created in a throw-away SQLite database."""
from sqlalchemy import select

from app.database.models import (AuditLog, BusinessProfile, FraudAlert, Notification, Recommendation, Review, TrustScoreRecord,
                                 VerificationDocument)
from app.engagement.models import ReviewReport
from tests.core.conftest import business_client, investor_client, make_admin, set_badge


def _approved_review(db, business_id, investor_client_):
    r = investor_client_.post(f"/api/businesses/{business_id}/reviews", json={"stars": 3, "text": "Synthetic review text"}).json()
    rev = db.get(Review, r["review_id"])
    rev.status = "approved"
    db.commit()
    return rev.id


def test_interested_investors_signals_and_visibility(db):
    biz, bp = business_client()
    inv, ip = investor_client()
    hidden, hip = investor_client("hidden@example.com", visibility="hidden")
    quiet, qip = investor_client("quiet@example.com")
    # passive signals while the business is not verified: not listed (BR-7)
    inv.put(f"/api/investors/me/saved-businesses/{bp['id']}")
    db.add(Recommendation(investor_id=qip["id"], business_id=bp["id"], sector_sim=0.2, stage_match=0, amount_compat=0, score=0.3))
    db.commit()
    assert biz.get("/api/businesses/me/interested-investors").json()["total"] == 0
    # direct contact is always listed, even for a hidden investor
    assert hidden.post("/api/introductions", json={"business_id": bp["id"], "note": "hello"}).status_code in (200, 201)
    out = biz.get("/api/businesses/me/interested-investors").json()
    assert [i["investor_id"] for i in out["items"]] == [hip["id"]]
    assert out["items"][0]["signals"]["introduction"] == "pending"
    set_badge(bp["id"], "verified")
    ids = {i["investor_id"]: i for i in biz.get("/api/businesses/me/interested-investors").json()["items"]}
    assert set(ids) == {hip["id"], ip["id"]} and ids[ip["id"]]["signals"]["saved"] is True
    # below-threshold recommendation becomes visible when the threshold is lowered
    ids = {i["investor_id"] for i in biz.get("/api/businesses/me/interested-investors", params={"min_score": 0.25}).json()["items"]}
    assert qip["id"] in ids
    assert biz.get("/api/businesses/me/interested-investors", params={"min_score": 2}).status_code == 422


def test_saved_businesses_and_recommendation_feedback():
    _, bp = business_client()
    set_badge(bp["id"], "verified", 80)
    inv, _ = investor_client()
    assert inv.put("/api/investors/me/saved-businesses/999").status_code == 404
    assert inv.put(f"/api/investors/me/saved-businesses/{bp['id']}").json()["business_id"] == bp["id"]
    assert inv.put(f"/api/investors/me/saved-businesses/{bp['id']}").status_code == 200  # idempotent
    assert inv.get("/api/investors/me/saved-businesses").json()["total"] == 1
    assert inv.delete(f"/api/investors/me/saved-businesses/{bp['id']}").status_code == 204
    assert inv.get("/api/investors/me/saved-businesses").json()["total"] == 0

    recs = inv.get("/api/recommendations").json()
    assert recs["total"] == 1 and recs["items"][0]["feedback"] is None
    assert inv.put(f"/api/recommendations/{bp['id']}/feedback", json={"status": "bogus"}).status_code == 422
    assert inv.put(f"/api/recommendations/{bp['id']}/feedback", json={"status": "saved"}).json()["status"] == "saved"
    assert inv.get("/api/investors/me/saved-businesses").json()["total"] == 1
    assert inv.get("/api/recommendations").json()["items"][0]["feedback"] == "saved"
    inv.put(f"/api/recommendations/{bp['id']}/feedback", json={"status": "dismissed"})
    assert inv.get("/api/recommendations").json()["total"] == 0
    assert inv.get("/api/recommendations", params={"include_dismissed": True}).json()["items"][0]["feedback"] == "dismissed"
    assert inv.get("/api/investors/me/saved-businesses").json()["total"] == 0
    assert inv.get("/api/recommendations/feedback", params={"status": "dismissed"}).json()["total"] == 1
    assert inv.delete(f"/api/recommendations/{bp['id']}/feedback").status_code == 204
    assert inv.get("/api/recommendations").json()["total"] == 1


def test_notification_preferences_suppress_optional_types_only(db):
    biz, bp = business_client()
    inv, _ = investor_client()
    prefs = biz.get("/api/notifications/preferences").json()
    assert all(t["enabled"] for t in prefs["types"])
    assert biz.put("/api/notifications/preferences", json={"disabled_types": ["verification"]}).status_code == 422
    r = biz.put("/api/notifications/preferences", json={"disabled_types": ["introduction"]}).json()
    assert r["disabled_types"] == ["introduction"]
    inv.post("/api/introductions", json={"business_id": bp["id"], "note": "hi"})
    assert biz.get("/api/notifications").json()["total"] == 0
    admin = make_admin()
    admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve", "reason_code": "documents_consistent", "reason": "Checked by hand"})
    assert biz.get("/api/notifications").json()["total"] == 1  # verification is mandatory


def test_review_report_flow(db):
    biz, bp = business_client()
    inv, _ = investor_client()
    inv2, _ = investor_client("i2@example.com")
    other, _ = business_client("other@example.com", name="Other Co")
    rid = _approved_review(db, bp["id"], inv)
    assert inv.post(f"/api/reviews/{rid}/report", json={"reason": "This is my own review"}).status_code == 400
    assert other.post(f"/api/reviews/{rid}/report", json={"reason": "Not my business at all"}).status_code == 404
    assert biz.post(f"/api/reviews/{rid}/report", json={"reason": "short"}).status_code == 422
    r = biz.post(f"/api/reviews/{rid}/report", json={"reason": "Contains false claims about us"})
    assert r.status_code == 201
    assert biz.post(f"/api/reviews/{rid}/report", json={"reason": "Contains false claims about us"}).status_code == 409
    inv2.post(f"/api/reviews/{rid}/report", json={"reason": "Looks like spam to me"})
    admin = make_admin()
    queue = admin.get("/api/admin/review-reports").json()
    assert queue["total"] == 2
    rep_id = r.json()["id"]
    assert admin.patch(f"/api/admin/review-reports/{rep_id}", json={"action": "uphold"}).status_code == 422
    out = admin.patch(f"/api/admin/review-reports/{rep_id}", json={"action": "uphold", "reason": "False factual claims"}).json()
    assert out["status"] == "upheld" and out["review"]["status"] == "removed"
    assert admin.patch(f"/api/admin/review-reports/{rep_id}", json={"action": "dismiss", "reason": "again!!"}).status_code == 409
    assert db.scalar(select(AuditLog).where(AuditLog.action == "admin.review_report_upheld")).details["review_removed"] is True
    assert biz.get(f"/api/businesses/{bp['id']}/reviews").json()["total"] == 0


def test_request_reupload_sets_pending_and_notifies(db):
    biz, bp = business_client()
    _, other = business_client("o@example.com", name="Other")
    set_badge(bp["id"], "verified", 70)
    db.add(VerificationDocument(business_id=bp["id"], doc_type="tax", original_filename="t.pdf", storage_key="k-synthetic-1",
                                content_type="application/pdf", size_bytes=10, sha256="0" * 64, status="processed"))
    db.commit()
    doc_id = db.scalar(select(VerificationDocument.id))
    admin = make_admin()
    url = f"/api/admin/verifications/{bp['id']}/documents/{doc_id}/request-reupload"
    assert admin.post(url, json={"reason": ""}).status_code == 422
    assert admin.post(f"/api/admin/verifications/{other['id']}/documents/{doc_id}/request-reupload",
                      json={"reason_code": "unreadable", "reason": "Scan is blurred"}).status_code == 404
    r = admin.post(url, json={"reason_code": "unreadable", "reason": "Scan is blurred"})
    assert r.status_code == 200 and r.json()["badge"] == "pending"
    db.expire_all()
    assert db.get(BusinessProfile, bp["id"]).badge == "pending"
    assert db.scalar(select(TrustScoreRecord).where(TrustScoreRecord.source == "reupload")).reason == "Scan is blurred"
    assert db.scalar(select(AuditLog).where(AuditLog.action == "admin.reupload_requested"))
    n = biz.get("/api/notifications").json()["items"][0]
    assert "re-upload" in n["title"].lower() and n["body"] == "Scan is blurred"


def test_batch_actions_audit_each_item(db):
    _, b1 = business_client()
    _, b2 = business_client("b2@example.com", name="Second")
    admin = make_admin()
    r = admin.post("/api/admin/verifications/batch-override", json={"ids": [b1["id"], b2["id"]], "decision": "approve"})
    assert r.status_code == 422  # reason required
    r = admin.post("/api/admin/verifications/batch-override",
                   json={"ids": [b1["id"], b2["id"], 9999], "decision": "approve", "reason_code": "documents_consistent", "reason": "Manual document check"}).json()
    assert r["succeeded"] == [b1["id"], b2["id"]] and r["failed"][0]["id"] == 9999
    entries = db.scalars(select(AuditLog).where(AuditLog.action == "admin.verification_override")).all()
    assert len(entries) == 2 and all(e.details["batch_id"] == r["batch_id"] and e.details["reason"] for e in entries)
    assert db.scalar(select(AuditLog).where(AuditLog.action == "admin.batch_verification_override")).details["failed"] == [9999]

    users = admin.get("/api/admin/users", params={"role": "business"}).json()["items"]
    me = admin.get("/api/auth/me").json()
    r = admin.post("/api/admin/users/batch", json={"ids": [u["id"] for u in users] + [me["user_id"]], "is_active": False,
                                                   "reason": "Bulk policy test"}).json()
    assert len(r["succeeded"]) == 2 and r["failed"][0]["code"] == "self_action"

    for bid in (b1["id"], b2["id"]):
        db.add(FraudAlert(business_id=bid, metric="revenue", value=1.0, zscore=4.0, severity="high"))
    db.commit()
    alert_ids = list(db.scalars(select(FraudAlert.id)))
    r = admin.post("/api/admin/alerts/batch", json={"ids": alert_ids, "status": "dismissed", "reason": "Reviewed in bulk"}).json()
    assert sorted(r["succeeded"]) == sorted(alert_ids)
    assert len(db.scalars(select(AuditLog).where(AuditLog.action == "admin.alert_dismissed")).all()) == 2

    inv, _ = investor_client()
    inv.post(f"/api/businesses/{b1['id']}/reviews", json={"stars": 4, "text": "Synthetic one"})
    inv.post(f"/api/businesses/{b2['id']}/reviews", json={"stars": 2, "text": "Synthetic two"})
    rids = list(db.scalars(select(Review.id)))
    r = admin.post("/api/admin/moderation/batch", json={"ids": rids, "action": "approve", "reason": "Meets guidelines"}).json()
    assert sorted(r["succeeded"]) == sorted(rids)
    assert len(db.scalars(select(AuditLog).where(AuditLog.action == "admin.review_approved")).all()) == 2
    assert admin.post("/api/admin/moderation/batch", json={"ids": [], "action": "approve", "reason": "Empty list"}).status_code == 422


def test_compare_pdf():
    _, b1 = business_client()
    biz2, b2 = business_client("b2@example.com", name="Second")
    biz2.post("/api/businesses/me/financials", json={"year": 2024, "revenue": "1200000"})
    inv, _ = investor_client()
    assert inv.get("/api/compare/report", params={"ids": [b1["id"]]}).status_code == 422
    assert inv.get("/api/compare/report", params={"ids": [b1["id"], b1["id"]]}).status_code == 422
    assert inv.get("/api/compare/report", params={"ids": [b1["id"], 999]}).status_code == 404
    r = inv.get("/api/compare/report", params={"ids": [b1["id"], b2["id"]]})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert biz2.get("/api/compare/report", params={"ids": [b1["id"], b2["id"]]}).status_code == 403
