"""API-COVERAGE: endpoints added for SRS Ch.5 / FR-11, FR-12.4, FR-12.5, FR-8.5 plus cross-cutting conventions."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.database.models import AuditLog, ModerationRecord, User
from app.main import app
from app.reviews.models import ProfileReport
from tests.core.conftest import business_client, investor_client, make_admin, new_client, register


def _assert_envelope(r, status, code=None):
    assert r.status_code == status, r.text
    body = r.json()
    assert set(body) == {"error", "request_id"} and body["request_id"]
    assert {"code", "message", "details"} <= set(body["error"])
    if code:
        assert body["error"]["code"] == code


# ---------- investor "my reviews" ----------
def test_my_reviews_lists_own_ratings_with_status():
    _, bp = business_client()
    _, bp2 = business_client("b2@example.com", name="Second Synthetic Co")
    inv, _ = investor_client()
    other, _ = investor_client("i2@example.com")
    inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 4, "text": "Clear synthetic financials"})
    inv.post(f"/api/businesses/{bp2['id']}/reviews", json={"stars": 3})
    other.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 1, "text": "Other investor review"})
    r = inv.get("/api/investors/me/reviews")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2 and body["page"] == 1 and body["size"] == 20
    by_biz = {i["business_id"]: i for i in body["items"]}
    assert by_biz[bp["id"]]["stars"] == 4 and by_biz[bp["id"]]["review"]["status"] == "pending"
    assert by_biz[bp2["id"]]["review"] is None
    assert by_biz[bp["id"]]["business_name"] == bp["name"]
    # pagination
    p = inv.get("/api/investors/me/reviews", params={"page": 2, "size": 1}).json()
    assert p["total"] == 2 and len(p["items"]) == 1
    # approval reflected
    admin = make_admin()
    rid = by_biz[bp["id"]]["review"]["id"]
    admin.patch(f"/api/admin/moderation/{rid}", json={"action": "approve", "reason": "Meets guidelines"})
    again = {i["business_id"]: i for i in inv.get("/api/investors/me/reviews").json()["items"]}
    assert again[bp["id"]]["review"]["status"] == "approved"


def test_my_reviews_role_guard():
    biz, _ = business_client()
    _assert_envelope(biz.get("/api/investors/me/reviews"), 403, "forbidden")
    _assert_envelope(new_client().get("/api/investors/me/reviews"), 401)


def test_my_reviews_without_profile_is_empty():
    inv = register("noprof@example.com", "investor")
    assert inv.get("/api/investors/me/reviews").json() == {"items": [], "total": 0, "page": 1, "size": 20}


# ---------- profile reports (FR-12.4) ----------
def test_profile_report_flow(db):
    biz, bp = business_client()
    inv, ip = investor_client()
    _assert_envelope(inv.post("/api/reports", json={"target_type": "business", "target_id": bp["id"], "reason": "short"}), 422)
    _assert_envelope(inv.post("/api/reports", json={"target_type": "business", "target_id": 9999, "reason": "Suspicious synthetic data"}), 404)
    _assert_envelope(biz.post("/api/reports", json={"target_type": "business", "target_id": bp["id"], "reason": "Reporting myself here"}),
                     400, "self_report")
    r = inv.post("/api/reports", json={"target_type": "business", "target_id": bp["id"], "reason": "Figures look inconsistent"})
    assert r.status_code == 201 and r.json()["status"] == "open"
    rep_id = r.json()["id"]
    _assert_envelope(inv.post("/api/reports", json={"target_type": "business", "target_id": bp["id"], "reason": "Figures look inconsistent"}),
                     409, "duplicate_report")
    assert biz.post("/api/reports", json={"target_type": "investor", "target_id": ip["id"], "reason": "Unprofessional messages"}).status_code == 201

    _assert_envelope(inv.get("/api/admin/reports"), 403)
    admin = make_admin()
    q = admin.get("/api/admin/reports").json()
    assert q["total"] == 2
    _assert_envelope(admin.patch(f"/api/admin/reports/{rep_id}", json={"action": "uphold"}), 422)  # BR-12 reason required
    r = admin.patch(f"/api/admin/reports/{rep_id}", json={"action": "uphold", "reason": "Confirmed after review"})
    assert r.status_code == 200 and r.json()["status"] == "upheld" and r.json()["resolution_reason"] == "Confirmed after review"
    _assert_envelope(admin.patch(f"/api/admin/reports/{rep_id}", json={"action": "dismiss", "reason": "Second attempt"}), 409)
    _assert_envelope(admin.patch("/api/admin/reports/9999", json={"action": "dismiss", "reason": "No such report"}), 404)
    assert admin.get("/api/admin/reports").json()["total"] == 1
    assert admin.get("/api/admin/reports", params={"status": "upheld"}).json()["total"] == 1
    assert db.scalar(select(AuditLog).where(AuditLog.action == "admin.report_upheld")).details["reason"] == "Confirmed after review"
    assert db.scalar(select(ModerationRecord).where(ModerationRecord.target_type == "profile_report")) is not None
    assert inv.get("/api/notifications").json()["unread"] >= 1


def test_admin_cannot_file_report():
    _, bp = business_client()
    admin = make_admin()
    _assert_envelope(admin.post("/api/reports", json={"target_type": "business", "target_id": bp["id"], "reason": "Admin should moderate"}), 403)


# ---------- admin analytics time series (FR-12.5) ----------
def _backdate_user(db, email, days):
    u = db.scalar(select(User).where(User.email == email))
    u.created_at = datetime.now(timezone.utc) - timedelta(days=days)
    db.commit()


def test_admin_timeseries_counts_real_records(db):
    business_client()
    investor_client()
    business_client("old@example.com", name="Older Synthetic Co")
    _backdate_user(db, "old@example.com", 3)
    business_client("ancient@example.com", name="Ancient Synthetic Co")
    _backdate_user(db, "ancient@example.com", 400)  # outside any allowed period
    admin = make_admin()
    r = admin.get("/api/admin/analytics/timeseries", params={"period": 7, "bucket": "day"})
    assert r.status_code == 200, r.text
    ts = r.json()
    assert ts["bucket"] == "day" and len(ts["series"]["registrations"]) == 7
    # 4 users today (biz, inv, admin... + 0) : biz@, inv@, admin@ today; old@ 3 days ago
    assert ts["totals"]["registrations"] == 4
    assert ts["totals"]["business_registrations"] == 2 and ts["totals"]["investor_registrations"] == 1
    assert ts["series"]["registrations"][-1]["count"] == 3
    assert ts["series"]["registrations"][-4]["count"] == 1
    assert ts["totals"]["reviews"] == 0 and ts["totals"]["verifications"] == 0
    w = admin.get("/api/admin/analytics/timeseries", params={"period": 28, "bucket": "week"}).json()
    assert w["totals"]["registrations"] == 4 and all(p["count"] >= 0 for p in w["series"]["registrations"])
    assert sum(p["count"] for p in w["series"]["registrations"]) == 4


def test_admin_timeseries_counts_reviews_and_verifications():
    _, bp = business_client()
    inv, _ = investor_client()
    inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 5, "text": "Synthetic review text"})
    admin = make_admin()
    admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve", "reason_code": "documents_consistent", "reason": "Manual document check"})
    t = admin.get("/api/admin/analytics/timeseries").json()["totals"]
    assert t["reviews"] == 1 and t["verifications"] == 1


def test_admin_timeseries_validation_and_guard():
    inv, _ = investor_client()
    _assert_envelope(inv.get("/api/admin/analytics/timeseries"), 403)
    admin = make_admin()
    _assert_envelope(admin.get("/api/admin/analytics/timeseries", params={"bucket": "month"}), 422, "validation_error")
    _assert_envelope(admin.get("/api/admin/analytics/timeseries", params={"period": 0}), 422)


# ---------- notifications read / unread (FR-8.5) ----------
def test_notification_read_unread_cycle():
    biz, bp = business_client()
    admin = make_admin()
    admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve", "reason_code": "documents_consistent", "reason": "Manual document check"})
    n = biz.get("/api/notifications").json()
    nid = n["items"][0]["id"]
    assert n["unread"] == 1
    assert biz.patch(f"/api/notifications/{nid}/read").json()["is_read"] is True
    assert biz.get("/api/notifications/unread-count").json()["unread"] == 0
    assert biz.post(f"/api/notifications/{nid}/unread").json()["is_read"] is False
    assert biz.get("/api/notifications", params={"unread_only": True}).json()["total"] == 1
    assert biz.patch(f"/api/notifications/{nid}/unread").json()["is_read"] is False
    assert biz.post(f"/api/notifications/{nid}/read").json()["is_read"] is True
    other, _ = investor_client()
    _assert_envelope(other.patch(f"/api/notifications/{nid}/read"), 404)  # cannot touch others' notifications
    _assert_envelope(other.post(f"/api/notifications/{nid}/unread"), 404)


# ---------- conventions ----------
def test_error_envelope_for_framework_errors():
    c = new_client()
    _assert_envelope(c.get("/api/does-not-exist"), 404, "not_found")
    _assert_envelope(c.get("/api/auth/me"), 401)
    inv, _ = investor_client()
    _assert_envelope(inv.get("/api/businesses/abc"), 422, "validation_error")
    _assert_envelope(inv.delete("/api/auth/me"), 405, "method_not_allowed")


def test_pagination_bounds_enforced():
    inv, _ = investor_client()
    _assert_envelope(inv.get("/api/notifications", params={"size": 101}), 422)
    _assert_envelope(inv.get("/api/notifications", params={"page": 0}), 422)
    assert inv.get("/api/notifications", params={"size": 100}).json()["size"] == 100


SRS_TABLE_5_2 = [
    ("post", "/api/auth/register"), ("post", "/api/auth/login"), ("post", "/api/auth/forgot-password"),
    ("post", "/api/auth/reset-password"), ("get", "/api/auth/me"), ("put", "/api/businesses/me"),
    ("get", "/api/businesses/{business_id}"), ("put", "/api/businesses/me/financials/{year}"), ("get", "/api/businesses/me/versions"),
    ("put", "/api/investors/me"), ("get", "/api/investors/{investor_id}"), ("post", "/api/documents"), ("get", "/api/verification/status"),
    ("get", "/api/recommendations"), ("get", "/api/search"), ("get", "/api/conversations"), ("post", "/api/conversations"),
    ("get", "/api/conversations/{conv_id}/messages"), ("get", "/api/notifications"), ("get", "/api/businesses/{business_id}/analytics"),
    ("get", "/api/businesses/me/fundability-report"), ("get", "/api/businesses/{business_id}/charts/{chart_type}"),
    ("post", "/api/assistant/ask"), ("post", "/api/businesses/{business_id}/reviews"), ("get", "/api/businesses/{business_id}/reviews"),
    ("get", "/api/admin/audit-logs"), ("post", "/api/admin/verifications/{business_id}/override"), ("get", "/api/admin/alerts"),
    ("patch", "/api/admin/moderation/{review_id}"), ("get", "/api/admin/analytics"),
    # contract 7.1 + coverage additions
    ("post", "/api/auth/logout"), ("get", "/api/auth/csrf"), ("get", "/api/businesses/me"), ("get", "/api/investors/me"),
    ("patch", "/api/notifications/{notification_id}/read"), ("get", "/api/health"), ("get", "/api/investors/me/reviews"),
    ("post", "/api/reports"), ("get", "/api/admin/reports"), ("patch", "/api/admin/reports/{report_id}"),
    ("get", "/api/admin/analytics/timeseries"),
]


def test_every_catalogued_endpoint_is_registered_with_error_docs():
    paths = app.openapi()["paths"]
    missing = [(m, p) for m, p in SRS_TABLE_5_2 if m not in paths.get(p, {})]
    assert missing == []
    assert "ErrorEnvelope" in app.openapi()["components"]["schemas"]
    from app.messaging.api import router as messaging_router  # WS routes are not in OpenAPI
    assert "messaging" in app.state.loaded_modules
    assert any(getattr(r, "path", "") == "/ws/chat/{conv_id}" for r in messaging_router.routes), "API-19 WebSocket route missing"


def test_report_model_in_metadata():
    assert ProfileReport.__tablename__ == "profile_reports"
