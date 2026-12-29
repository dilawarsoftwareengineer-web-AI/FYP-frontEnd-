"""Authorization matrix: enumerates EVERY route registered on the FastAPI app.

* test_policy_covers_every_route  - a new route without a declared policy fails the build.
* test_unauthenticated_*          - every non-public route must answer 401 without a session.
* test_wrong_role_*               - every role-restricted route must answer 403 to other roles.
* test_idor_*                     - resources owned by another user must not be readable/writable.
"""
from __future__ import annotations

import re

import pytest
from fastapi.routing import APIRoute, APIWebSocketRoute
from sqlalchemy import select
from starlette.websockets import WebSocketDisconnect

from app.database import models
from app.database.session import SessionLocal
from app.main import app
from tests.security.conftest import (anon_client, business_client, investor_client, make_admin, match, new_client,
                                     register)

ROLES = ("business", "investor", "admin")
PUBLIC = "public"
ANY = frozenset(ROLES)
B, I, A = frozenset({"business"}), frozenset({"investor"}), frozenset({"admin"})

# The declared policy (spec). Keys are (METHOD, path template). Derived from SRS roles + CONTRACT.md.
POLICY: dict[tuple[str, str], object] = {
    ("GET", "/api/health"): PUBLIC,
    ("GET", "/api/auth/csrf"): PUBLIC,
    ("POST", "/api/auth/register"): PUBLIC,
    ("POST", "/api/auth/login"): PUBLIC,
    ("POST", "/api/auth/logout"): PUBLIC,
    ("POST", "/api/auth/forgot-password"): PUBLIC,
    ("POST", "/api/auth/reset-password"): PUBLIC,
    ("GET", "/api/auth/me"): ANY,
    ("POST", "/api/auth/change-password"): ANY,
    ("GET", "/api/businesses/me"): B,
    ("PUT", "/api/businesses/me"): B,
    ("GET", "/api/businesses/me/versions"): B,
    ("GET", "/api/businesses/me/versions/{version_id}"): B,
    ("GET", "/api/businesses/me/financials"): B,
    ("POST", "/api/businesses/me/financials"): B,
    ("PUT", "/api/businesses/me/financials/{year}"): B,
    ("DELETE", "/api/businesses/me/financials/{year}"): B,
    ("GET", "/api/businesses/me/fundability-report"): B,
    ("GET", "/api/businesses/{business_id}"): ANY,
    ("GET", "/api/investors/me"): I,
    ("PUT", "/api/investors/me"): I,
    ("GET", "/api/investors/me/portfolio"): I,
    ("POST", "/api/investors/me/portfolio"): I,
    ("PUT", "/api/investors/me/portfolio/{entry_id}"): I,
    ("DELETE", "/api/investors/me/portfolio/{entry_id}"): I,
    ("GET", "/api/investors/{investor_id}"): ANY,
    ("GET", "/api/search"): ANY,
    ("GET", "/api/sectors"): ANY,
    ("POST", "/api/introductions"): I,
    ("GET", "/api/introductions"): B | I,
    ("POST", "/api/introductions/{intro_id}/respond"): B,
    ("GET", "/api/chat-keys/me"): B | I,
    ("PUT", "/api/chat-keys/me"): B | I,
    ("GET", "/api/conversations"): B | I,
    ("POST", "/api/conversations"): B | I,
    ("GET", "/api/conversations/{conv_id}/messages"): ANY,
    ("POST", "/api/conversations/{conv_id}/read"): ANY,
    ("POST", "/api/conversations/{conv_id}/messages"): ANY,
    ("GET", "/api/notifications"): ANY,
    ("GET", "/api/notifications/unread-count"): ANY,
    ("POST", "/api/notifications/{notification_id}/read"): ANY,
    ("POST", "/api/notifications/read-all"): ANY,
    ("PATCH", "/api/notifications/{notification_id}/read"): ANY,
    ("POST", "/api/notifications/{notification_id}/unread"): ANY,
    ("PATCH", "/api/notifications/{notification_id}/unread"): ANY,
    ("GET", "/api/investors/me/reviews"): I,
    ("POST", "/api/reports"): B | I,
    ("GET", "/api/admin/reports"): A,
    ("PATCH", "/api/admin/reports/{report_id}"): A,
    ("GET", "/api/admin/analytics/timeseries"): A,
    ("POST", "/api/account/deletion"): ANY,
    ("POST", "/api/account/documents/purge"): B,
    ("GET", "/api/admin/privacy/deletion-requests"): A,
    ("POST", "/api/businesses/me/fundability-report/jobs"): B,
    ("GET", "/api/jobs/{job_id}"): B | A,
    ("GET", "/api/jobs/{job_id}/report"): B | A,
    ("GET", "/api/admin/jobs"): A,
    ("POST", "/api/admin/jobs/{job_id}/retry"): A,
    ("POST", "/api/businesses/{business_id}/reviews"): I,
    ("GET", "/api/businesses/{business_id}/reviews"): ANY,
    ("GET", "/api/admin/users"): A,
    ("PATCH", "/api/admin/users/{user_id}"): A,
    ("GET", "/api/admin/verifications"): A,
    ("GET", "/api/admin/verifications/{business_id}"): A,
    ("GET", "/api/admin/businesses/{business_id}/versions"): A,
    ("GET", "/api/businesses/me/verification"): B,
    ("PATCH", "/api/businesses/me/registration"): B,
    ("POST", "/api/businesses/me/return-exemption"): B,
    ("GET", "/api/admin/official-checks/{business_id}"): A,
    ("POST", "/api/admin/official-checks/{business_id}"): A,
    ("POST", "/api/admin/official-checks/{business_id}/{kind}/lookup"): A,
    ("POST", "/api/admin/official-checks/{business_id}/exemption/decision"): A,
    ("GET", "/api/admin/documents/{document_id}/file"): A,
    ("GET", "/api/admin/atl"): A,
    ("POST", "/api/admin/atl/imports"): A,
    ("POST", "/api/admin/atl/{snapshot_id}/activate"): A,
    ("DELETE", "/api/admin/atl/{snapshot_id}"): A,
    ("POST", "/api/admin/verifications/{business_id}/override"): A,
    ("POST", "/api/admin/verifications/{business_id}/escalate"): A,
    ("GET", "/api/admin/alerts"): A,
    ("PATCH", "/api/admin/alerts/{alert_id}"): A,
    ("GET", "/api/admin/moderation"): A,
    ("PATCH", "/api/admin/moderation/{review_id}"): A,
    ("GET", "/api/admin/audit-logs"): A,
    ("GET", "/api/admin/analytics"): A,
    ("POST", "/api/documents"): B,
    ("GET", "/api/verification/status"): B,
    ("POST", "/api/verification/recompute"): B,
    ("PUT", "/api/verification/details"): B,
    ("GET", "/api/verification/review"): B,
    ("PUT", "/api/verification/declarations"): B,
    ("POST", "/api/verification/appeal"): B,
    ("GET", "/api/businesses/{business_id}/verification-summary"): ANY,
    ("GET", "/api/admin/verifications/{business_id}/checks"): A,
    ("POST", "/api/admin/verifications/{business_id}/checks/{code}"): A,
    ("POST", "/api/admin/verifications/{business_id}/checks/{check_id}/override"): A,
    ("POST", "/api/admin/documents/{document_id}/corrections"): A,
    ("POST", "/api/admin/verifications/{business_id}/appeal"): A,
    ("POST", "/api/admin/verifications/{business_id}/complaint"): A,
    ("GET", "/api/admin/warning-lists"): A,
    ("POST", "/api/admin/warning-lists"): A,
    ("GET", "/api/verification/history"): B,
    ("GET", "/api/documents/{document_id}/file"): B,
    ("DELETE", "/api/documents/{document_id}"): B,
    ("POST", "/api/admin/documents/{document_id}/review"): A,
    ("GET", "/api/recommendations"): I,
    ("GET", "/api/businesses/{business_id}/tier"): ANY,
    ("POST", "/api/businesses/{business_id}/tier/recompute"): A,
    ("GET", "/api/businesses/{business_id}/analytics"): ANY,
    ("GET", "/api/analytics/model"): ANY,
    ("GET", "/api/businesses/{business_id}/predictions"): ANY,
    ("GET", "/api/businesses/{business_id}/assessment"): B | A,
    ("GET", "/api/businesses/{business_id}/assessments"): B | A,
    ("GET", "/api/businesses/{business_id}/v3-assessment"): B | A,
    ("POST", "/api/businesses/{business_id}/v3-assessment"): B | A,
    ("GET", "/api/businesses/{business_id}/v3-assessments"): B | A,
    ("GET", "/api/admin/models"): A,
    ("GET", "/api/admin/model-comparisons"): A,
    ("GET", "/api/businesses/{business_id}/charts/{chart_type}"): ANY,
    ("GET", "/api/assistant/status"): ANY,
    ("POST", "/api/assistant/ask"): ANY,
    ("GET", "/api/assistant/conversations"): ANY,
    ("POST", "/api/assistant/conversations"): ANY,
    ("DELETE", "/api/assistant/conversations/{conversation_id}"): ANY,
    ("GET", "/api/assistant/conversations/{conversation_id}/messages"): ANY,
    ("POST", "/api/assistant/conversations/{conversation_id}/messages"): ANY,
    ("POST", "/api/assistant/messages/{message_id}/retry"): ANY,
    ("POST", "/api/assistant/messages/{message_id}/stop"): ANY,
    ("GET", "/api/rankings"): I | A,
    ("GET", "/api/businesses/me/jobs"): B,
    ("POST", "/api/admin/jobs/run/{kind}"): A,
    ("GET", "/api/admin/platform-snapshots"): A,
    # engagement module + admin batch / re-upload
    ("GET", "/api/businesses/me/interested-investors"): B,
    ("GET", "/api/investors/me/saved-businesses"): I,
    ("PUT", "/api/investors/me/saved-businesses/{business_id}"): I,
    ("DELETE", "/api/investors/me/saved-businesses/{business_id}"): I,
    ("GET", "/api/recommendations/feedback"): I,
    ("PUT", "/api/recommendations/{business_id}/feedback"): I,
    ("DELETE", "/api/recommendations/{business_id}/feedback"): I,
    ("GET", "/api/notifications/preferences"): ANY,
    ("PUT", "/api/notifications/preferences"): ANY,
    ("POST", "/api/reviews/{review_id}/report"): B | I,
    ("GET", "/api/admin/review-reports"): A,
    ("PATCH", "/api/admin/review-reports/{report_id}"): A,
    ("GET", "/api/compare/report"): I,
    ("POST", "/api/admin/verifications/{business_id}/documents/{document_id}/request-reupload"): A,
    ("POST", "/api/admin/verifications/batch-override"): A,
    ("POST", "/api/admin/users/batch"): A,
    ("POST", "/api/admin/alerts/batch"): A,
    ("POST", "/api/admin/moderation/batch"): A,
}
WS_POLICY = {"/ws/chat/{conv_id}": "participants"}


def _walk(routes, prefix=""):
    """Flatten routes, including FastAPI>=0.16x lazily-included routers."""
    for r in routes:
        if hasattr(r, "original_router"):
            ctx = getattr(r, "include_context", None)
            yield from _walk(r.original_router.routes, prefix + (getattr(ctx, "prefix", "") or ""))
        elif isinstance(r, APIRoute):
            for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
                yield ("http", m, prefix + r.path)
        elif isinstance(r, APIWebSocketRoute):
            yield ("ws", "WS", prefix + r.path)
        elif hasattr(r, "routes") and hasattr(r, "path"):  # Mount
            yield from _walk(r.routes, prefix + r.path)


ALL = list(_walk(app.routes))
HTTP = sorted({(m, p) for k, m, p in ALL if k == "http" and p.startswith("/api")})
WS = sorted({p for k, _, p in ALL if k == "ws"})


def _concrete(path: str) -> str:
    path = path.replace("{chart_type}", "revenue").replace("{year}", "2023")
    return re.sub(r"\{[^}]+\}", "1", path)


def _send(client, method, path, **kw):
    return client.request(method, _concrete(path), **kw)


def test_route_enumeration_found_routes():
    # Guard against the walker silently finding nothing (would make the matrix vacuous).
    assert len(HTTP) >= 60, HTTP
    assert WS, "WebSocket chat route not found"


def test_policy_covers_every_route():
    missing = [r for r in HTTP if r not in POLICY]
    stale = [k for k in POLICY if k not in HTTP]
    assert not missing, f"routes without a declared authorization policy: {missing}"
    assert not stale, f"policy entries for routes that no longer exist: {stale}"
    assert set(WS) == set(WS_POLICY)


PROTECTED = [r for r in HTTP if POLICY.get(r) not in (PUBLIC, None)]


@pytest.mark.parametrize("method,path", PROTECTED, ids=[f"{m} {p}" for m, p in PROTECTED])
def test_unauthenticated_is_401(method, path):
    r = _send(anon_client(), method, path, json={})
    assert r.status_code == 401, f"{method} {path} -> {r.status_code} {r.text[:200]}"


@pytest.mark.parametrize("method,path", PROTECTED, ids=[f"{m} {p}" for m, p in PROTECTED])
def test_garbage_bearer_is_401(method, path):
    c = anon_client()
    r = _send(c, method, path, json={}, headers={"Authorization": "Bearer not.a.jwt"})
    assert r.status_code == 401


WRONG_ROLE = [(m, p, role) for (m, p) in PROTECTED for role in ROLES if role not in POLICY[(m, p)]]


@pytest.fixture
def role_clients():
    return {"business": register("b@example.com", "business"), "investor": register("i@example.com", "investor"),
            "admin": make_admin()}


@pytest.mark.parametrize("method,path,role", WRONG_ROLE, ids=[f"{r}:{m} {p}" for m, p, r in WRONG_ROLE])
def test_wrong_role_is_403(method, path, role, role_clients):
    r = _send(role_clients[role], method, path, json={})
    assert r.status_code == 403, f"{role} {method} {path} -> {r.status_code} {r.text[:200]}"


def test_public_routes_reachable_without_session():
    c = anon_client()
    for (m, p), pol in POLICY.items():
        if pol is PUBLIC and m == "GET":
            assert c.get(p).status_code == 200, p


# ----------------------------------------------------------------- IDOR (other owner)
@pytest.fixture
def world():
    """Two businesses, two investors, an admin; B-side objects owned by the *second* of each."""
    biz_a, bp_a = business_client("biza@example.com")
    biz_b, bp_b = business_client("bizb@example.com", name="Other Synthetic Co", registration_number="REG-0002")
    inv_a, ip_a = investor_client("inva@example.com")
    inv_b, ip_b = investor_client("invb@example.com", display_name="Other Synthetic Fund")
    # versions for B
    biz_b.put("/api/businesses/me", json={**{k: v for k, v in bp_b.items() if False}, "name": "Other Synthetic Co 2",
                                          "owner_name": "Test Owner", "owner_cnic": "35202-1234567-1",
                                          "registration_number": "REG-0002", "sector": "Agritech",
                                          "description": "Synthetic", "year_established": 2020,
                                          "funding_sought": "5000000.00", "business_type": "startup"})
    assert biz_b.post("/api/businesses/me/financials", json={"year": 2023, "revenue": "1000"}).status_code in (200, 201)
    entry = inv_b.post("/api/investors/me/portfolio", json={"company": "Synthetic Holding"})
    assert entry.status_code in (200, 201), entry.text
    intro = inv_b.post("/api/introductions", json={"business_id": bp_b["id"], "note": "hi"})
    assert intro.status_code == 201, intro.text
    match(ip_b["id"], bp_b["id"])
    conv = inv_b.post("/api/conversations", json={"counterpart_id": bp_b["user_id"]})
    assert conv.status_code == 201, conv.text
    s = SessionLocal()
    version_id = s.scalar(select(models.BusinessProfileVersion.id).where(models.BusinessProfileVersion.business_id == bp_b["id"]))
    notif_id = s.scalar(select(models.Notification.id).where(models.Notification.user_id == bp_b["user_id"]))
    s.close()
    return dict(biz_a=biz_a, bp_a=bp_a, biz_b=biz_b, bp_b=bp_b, inv_a=inv_a, ip_a=ip_a, inv_b=inv_b, ip_b=ip_b,
                entry_id=entry.json()["id"], intro_id=intro.json()["id"], conv_id=conv.json()["conv_id"],
                version_id=version_id, notif_id=notif_id)


def test_idor_business_cannot_read_other_business(world):
    w, bid = world, world["bp_b"]["id"]
    for path in (f"/api/businesses/{bid}", f"/api/businesses/{bid}/analytics", f"/api/businesses/{bid}/charts/revenue",
                 f"/api/businesses/{bid}/tier", f"/api/businesses/{bid}/reviews",
                 f"/api/businesses/{bid}/assessment", f"/api/businesses/{bid}/assessments",
                 f"/api/businesses/{bid}/v3-assessment", f"/api/businesses/{bid}/v3-assessments"):
        r = w["biz_a"].get(path)
        assert r.status_code in (403, 404), f"{path} -> {r.status_code}"


def test_idor_profile_version_of_other_business(world):
    assert world["version_id"], "fixture failed to create a version"
    r = world["biz_a"].get(f"/api/businesses/me/versions/{world['version_id']}")
    assert r.status_code == 404


def test_idor_portfolio_entry_of_other_investor(world):
    eid = world["entry_id"]
    assert world["inv_a"].put(f"/api/investors/me/portfolio/{eid}", json={"company": "Hijack"}).status_code == 404
    assert world["inv_a"].delete(f"/api/investors/me/portfolio/{eid}").status_code == 404
    assert world["inv_b"].get("/api/investors/me/portfolio").json()


def test_idor_respond_to_other_business_introduction(world):
    r = world["biz_a"].post(f"/api/introductions/{world['intro_id']}/respond", json={"decision": "accept"})
    assert r.status_code == 404


def test_idor_conversation_non_participant(world):
    cid = world["conv_id"]
    for c in (world["inv_a"], world["biz_a"]):
        assert c.get(f"/api/conversations/{cid}/messages").status_code == 403
        assert c.post(f"/api/conversations/{cid}/messages", json={"e2e": {"ciphertext": "a" * 40, "iv": "a" * 16, "sender_key": "a", "recipient_key": "a"}}).status_code == 403
        assert c.post(f"/api/conversations/{cid}/read").status_code == 403


def test_idor_notification_of_other_user(world):
    assert world["notif_id"], "fixture failed to create a notification"
    assert world["biz_a"].post(f"/api/notifications/{world['notif_id']}/read").status_code == 404


def test_idor_business_cannot_view_investor_unless_verified(world):
    r = world["biz_a"].get(f"/api/investors/{world['ip_b']['id']}")
    assert r.status_code == 403


def test_investor_view_of_business_hides_private_fields(world):
    r = world["inv_a"].get(f"/api/businesses/{world['bp_b']['id']}")
    assert r.status_code == 200
    body = r.json()
    assert body.get("owner_cnic") != "35202-1234567-1", "unmasked CNIC leaked to non-owner investor"
    assert "registration_number" not in body and "owner_name" not in body


def test_idor_investor_full_profile_not_exposed_to_other_investor(world):
    r = world["inv_a"].get(f"/api/investors/{world['ip_b']['id']}")
    assert r.status_code in (200, 403)
    if r.status_code == 200:
        assert "portfolio" not in r.json() or not r.json()["portfolio"]


# ----------------------------------------------------------------- WebSocket
def test_ws_without_auth_closed_4401(world):
    c = new_client()
    with pytest.raises(WebSocketDisconnect) as exc:
        with c.websocket_connect(f"/ws/chat/{world['conv_id']}") as ws:
            ws.receive_text()
    assert exc.value.code == 4401


def test_ws_tampered_cookie_closed_4401(world):
    c = new_client()
    c.cookies.set("vb_session", "eyJhbGciOiJIUzI1NiJ9.e30.invalid")
    with pytest.raises(WebSocketDisconnect) as exc:
        with c.websocket_connect(f"/ws/chat/{world['conv_id']}") as ws:
            ws.receive_text()
    assert exc.value.code == 4401


def test_ws_non_participant_closed_4403(world):
    with pytest.raises(WebSocketDisconnect) as exc:
        with world["inv_a"].websocket_connect(f"/ws/chat/{world['conv_id']}") as ws:
            ws.receive_text()
    assert exc.value.code == 4403


def test_ws_foreign_origin_closed_4403(world):
    with pytest.raises(WebSocketDisconnect) as exc:
        with world["inv_b"].websocket_connect(f"/ws/chat/{world['conv_id']}", headers={"Origin": "https://evil.example"}) as ws:
            ws.receive_text()
    assert exc.value.code == 4403
