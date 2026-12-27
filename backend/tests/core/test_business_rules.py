"""Server-side enforcement of SRS business rules BR-1..BR-16, exercised through the HTTP API.

Formula-level checks for BR-4/5/6/13/14 also live in tests/intelligence (owned by INTELLIGENCE); these tests verify the
rules are enforced at the API boundary.
"""
from sqlalchemy import delete, select

from app.database.models import AuditLog, Recommendation, User
from app.database.session import SessionLocal
from app.main import app
from tests.core.conftest import PASSWORD, business_client, investor_client, make_admin, new_client, register, set_badge

FIN = {"year": 2022, "revenue": "1200000", "profit_margin": "12.5", "growth_rate": "30", "customers": 100,
       "monthly_expenses": "100000", "cash_balance": "1200000"}


def test_br1_single_role_and_role_isolation():
    c = new_client()
    assert c.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD, "role": "admin"}).status_code == 422
    biz, _ = business_client()
    inv, _ = investor_client()
    assert biz.put("/api/investors/me", json={"display_name": "x"}).status_code == 403
    assert inv.put("/api/businesses/me/financials/2022", json={"revenue": "1"}).status_code == 403
    for client in (biz, inv):
        assert client.get("/api/admin/users").status_code == 403
    assert biz.get("/api/auth/me").json()["role"] == "business"


def test_br2_bcrypt_and_single_use_reset(db):
    register("r@example.com", "business")
    u = db.scalar(select(User).where(User.email == "r@example.com"))
    assert u.password_hash.startswith("$2") and PASSWORD not in u.password_hash
    r = new_client().post("/api/auth/reset-password", json={"token": "not-a-real-token", "new_password": "An0therStrongPass"})
    assert r.status_code == 400


def test_br3_profile_fields_required_before_documents():
    c = register("nb@example.com", "business")
    r = c.post("/api/documents", data={"doc_type": "cnic"}, files={"file": ("x.png", b"\x89PNG\r\n\x1a\n" + b"0" * 64, "image/png")})
    assert r.status_code == 409 and r.json()["error"]["code"] == "profile_required"
    for missing in ("name", "owner_cnic", "sector", "year_established"):
        body = {"name": "Synthetic Co", "owner_cnic": "35202-1234567-1", "sector": "Agritech", "year_established": 2020,
                "funding_sought": "100000", "business_type": "startup"}
        body.pop(missing)
        assert c.put("/api/businesses/me", json=body).status_code == 422, missing


def test_br4_trust_score_and_badge_domain():
    biz, bp = business_client()
    s = biz.get("/api/verification/status").json()
    assert s["badge"] == "not_verified" and s["trust_score"] is None  # no valid documents -> Not Verified
    admin = make_admin()
    r = admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "reject", "reason_code": "details_mismatch", "reason": "Documents unreadable"})
    assert r.json()["badge"] == "not_verified"
    assert s["badge"] in {"verified", "pending", "not_verified"}


def test_br5_recommendations_investor_only_and_verified_only():
    biz, bp = business_client()
    inv, _ = investor_client()
    assert biz.get("/api/recommendations").status_code == 403
    r = inv.get("/api/recommendations")
    assert r.status_code == 200
    body = r.json()
    items = body["items"] if isinstance(body, dict) else body
    assert all(i.get("business_id") != bp["id"] for i in items)  # unverified business never recommended


def test_br6_unverified_business_is_unranked():
    inv, _ = investor_client()
    _, bp = business_client()
    t = inv.get(f"/api/businesses/{bp['id']}/tier").json()
    assert t["tier"] is None and t["badge"] == "not_verified"


def test_br7_investor_profile_only_for_verified_business():
    _, ip = investor_client()
    biz, bp = business_client()
    assert biz.get(f"/api/investors/{ip['id']}").status_code == 403
    set_badge(bp["id"], "verified", 80)
    assert biz.get(f"/api/investors/{ip['id']}").status_code == 200


def test_br8_conversation_requires_match():
    inv, ip = investor_client()
    biz, bp = business_client()
    s = SessionLocal()
    s.execute(delete(Recommendation))
    s.commit()
    s.close()
    r = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]})
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_matched"


def test_br9_only_investors_rate_and_reviews_hidden_until_approved():
    biz, bp = business_client()
    other, _ = business_client("o@example.com", name="Other Synthetic Co")
    inv, _ = investor_client()
    admin = make_admin()
    assert other.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 5}).status_code == 403
    assert admin.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 5}).status_code == 403
    assert inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 0}).status_code == 422
    inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 5, "text": "Synthetic review text"})
    assert biz.get(f"/api/businesses/{bp['id']}/reviews").json()["total"] == 0


def test_br10_rating_changes_aggregate_used_by_tiering():
    _, bp = business_client()
    inv, _ = investor_client()
    r = inv.post(f"/api/businesses/{bp['id']}/reviews", json={"stars": 3}).json()
    assert r["average_rating"] == 3.0 and r["rating_count"] == 1
    t = inv.get(f"/api/businesses/{bp['id']}/tier").json()
    assert t["history"], "tier recomputation must run after a rating (BR-10)"


def test_br11_fundability_report_business_only():
    inv, _ = investor_client()
    assert inv.get("/api/businesses/me/fundability-report").status_code == 403


def test_br12_edits_overrides_moderation_audited(db):
    biz, bp = business_client()
    biz.put("/api/businesses/me", json={**{k: bp[k] for k in ("name", "sector", "year_established", "business_type")},
                                        "owner_cnic": "35202-1234567-1", "funding_sought": "6000000"})
    admin = make_admin()
    assert admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve"}).status_code == 422
    admin.post(f"/api/admin/verifications/{bp['id']}/override", json={"decision": "approve", "reason_code": "documents_consistent", "reason": "Checked manually"})
    actions = set(db.scalars(select(AuditLog.action)).all())
    assert {"business.profile_created", "business.profile_updated", "admin.verification_override"} <= actions
    for e in db.scalars(select(AuditLog).where(AuditLog.action.like("admin.%"))).all():
        assert e.actor_id is not None and e.created_at is not None and e.details.get("reason")


def test_br13_br14_analytics_domains():
    biz, bp = business_client()
    biz.post("/api/businesses/me/financials", json=FIN)
    biz.post("/api/businesses/me/financials", json={**FIN, "year": 2023, "revenue": "1500000", "customers": 140})
    a = biz.get(f"/api/businesses/{bp['id']}/analytics").json()
    assert a["status"] == "ok", a
    assert 0 <= float(a["success_prob"]) <= 1 and 0 <= a["success_percent"] <= 100
    assert a["success_percent"] == round(a["success_prob"] * 100)
    risk = a["risk"]["category"] if isinstance(a["risk"], dict) else a["risk"]
    assert risk in {"Low", "Moderate", "High"}
    hs = a["health_score"]["score"] if isinstance(a["health_score"], dict) else a["health_score"]
    assert hs is None or 0 <= float(hs) <= 100


def test_br15_assistant_requires_auth():
    assert new_client().post("/api/assistant/ask", json={"question": "hello"}).status_code in (401, 403)


def test_br16_no_payment_or_fund_transfer_endpoints():
    paths = " ".join(app.openapi()["paths"]).lower()
    for word in ("payment", "pay/", "checkout", "transfer", "wallet", "invoice", "charge"):
        assert word not in paths, word
