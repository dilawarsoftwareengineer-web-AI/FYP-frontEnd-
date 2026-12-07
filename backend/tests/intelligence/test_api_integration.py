"""End-to-end tests of the intelligence routers through the real FastAPI app on a temp SQLite DB."""
import os
import tempfile

import pytest

pytest.importorskip("app.main")
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import app.database.models as m  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.database.session import Base, get_db, make_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.security.tokens import create_access_token  # noqa: E402


@pytest.fixture()
def env(monkeypatch, tmp_path):
    for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "ASSISTANT_PROVIDER"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(settings, "storage_dir", str(tmp_path / "store"))
    eng = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    Base.metadata.create_all(eng)
    S = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)
    import app.verification.api as vapi
    monkeypatch.setattr(vapi, "session_factory", S)
    app = create_app()

    def _db():
        db = S()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = _db
    db = S()
    users = {r: m.User(email=f"{r}@t.io", password_hash="x", role=r) for r in ("business", "investor", "admin")}
    other = m.User(email="b2@t.io", password_hash="x", role="business")
    db.add_all([*users.values(), other]); db.flush()
    b = m.BusinessProfile(user_id=users["business"].id, name="Indus Agro", owner_cnic="35202-1234567-1", sector="agritech",
                          year_established=2019, funding_sought=5_000_000, business_type="startup", badge="verified", trust_score=82)
    b2 = m.BusinessProfile(user_id=other.id, name="Pay Fast", owner_cnic="35202-7654321-1", sector="fintech payments",
                           year_established=2015, funding_sought=50_000_000, business_type="established", badge="pending")
    db.add_all([b, b2]); db.flush()
    for y, rev, cash, exp in ((2023, 10_000_000, 2_000_000, 200_000), (2024, 15_000_000, 1_200_000, 100_000)):
        db.add(m.FinancialRecord(business_id=b.id, year=y, revenue=rev, profit_margin=12, growth_rate=50, customers=100 * (y - 2021),
                                 prior_funding=1_000_000, monthly_expenses=exp, cash_balance=cash))
    inv = m.InvestorProfile(user_id=users["investor"].id, display_name="Angel", stages=["early"], ticket_min=1_000_000,
                            ticket_max=10_000_000, interest_text="agritech farming")
    db.add(inv); db.flush()
    db.add(m.InvestorSector(investor_id=inv.id, sector="agritech"))
    db.commit()
    client = TestClient(app)
    client.cookies.set(settings.csrf_cookie_name, "csrf123")

    def as_(role, user=None):
        u = user or users[role]
        tok, _ = create_access_token(u.id, u.role, u.token_version)
        return {"Authorization": f"Bearer {tok}", settings.csrf_header_name: "csrf123"}
    yield client, as_, b, b2, S, other


def test_recommendations_only_verified(env):
    c, as_, b, b2, *_ = env
    r = c.get("/api/recommendations", headers=as_("investor"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1 and body["items"][0]["business_id"] == b.id
    item = body["items"][0]
    assert item["stage_match"] == 1.0 and item["amount_compat"] == 1.0 and item["sector_sim"] > 0
    assert c.get("/api/recommendations", headers=as_("business")).status_code == 403


def test_analytics_and_tier(env):
    c, as_, b, b2, S, other = env
    r = c.get(f"/api/businesses/{b.id}/analytics", headers=as_("business"))
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["runway"] == 12.0 and a["burn_rate"] == 100000.0
    assert a["expected_roi"] == "Not available"
    assert 0 <= a["health_score"] <= 100
    if a["model"]["available"]:
        assert a["risk"] in ("Low", "Moderate", "High") and 0 <= a["success_prob"] <= 1
    assert c.get(f"/api/businesses/{b2.id}/analytics", headers=as_("business")).status_code == 403
    assert c.get("/api/businesses/9999/analytics", headers=as_("investor")).status_code == 404
    r = c.post(f"/api/businesses/{b.id}/tier/recompute", headers=as_("admin"))
    assert r.status_code == 200, r.text
    # R=0.3, G=1 (CAGR 50%), Ag=1, Tr=0.82, Q=0.5 -> 0.687 with 2 years of data -> Tier 2
    assert r.json()["tier"] == "tier_2" and r.json()["score"] == pytest.approx(0.687)
    t = c.get(f"/api/businesses/{b.id}/tier", headers=as_("investor")).json()
    assert t["history"] and t["history"][0]["reasons"]


def test_charts_and_report(env):
    c, as_, b, *_ = env
    r = c.get(f"/api/businesses/{b.id}/charts/burn", headers=as_("investor"))
    assert r.status_code == 200 and r.json()["series"][2]["points"][1]["y"] == 12.0
    assert c.get(f"/api/businesses/{b.id}/charts/nope", headers=as_("investor")).status_code == 404
    png = c.get(f"/api/businesses/{b.id}/charts/revenue?format=png", headers=as_("investor"))
    assert png.status_code == 200 and png.content.startswith(b"\x89PNG")
    pdf = c.get("/api/businesses/me/fundability-report", headers=as_("business"))
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_assistant_without_key(env):
    c, as_, *_ = env
    r = c.post("/api/assistant/ask", json={"question": "What is my runway?"}, headers=as_("business"))
    assert r.status_code == 503 and r.json()["error"]["code"] == "assistant_unavailable"
    assert c.post("/api/assistant/ask", json={"question": ""}, headers=as_("business")).status_code == 422


def test_upload_without_ocr_engine_never_verifies(env, monkeypatch):
    c, as_, b, b2, S, other = env
    from app.verification import engine
    monkeypatch.setattr(engine, "tesseract_available", lambda: False)
    monkeypatch.setattr(engine, "easyocr_available", lambda: False)
    import cv2
    import numpy as np
    ok, buf = cv2.imencode(".png", np.full((40, 40, 3), 255, np.uint8))
    h = as_("business", other)
    for t in ("registration", "tax", "cnic"):
        r = c.post("/api/documents", data={"doc_type": t}, files={"file": ("d.png", buf.tobytes(), "image/png")}, headers=h)
        assert r.status_code == 202, r.text
    bad = c.post("/api/documents", data={"doc_type": "tax"}, files={"file": ("x.png", b"MZ\x90", "image/png")}, headers=h)
    assert bad.status_code == 415
    # Verification is queued on the durable job table when the jobs module is installed; drain it like the worker would.
    from app.jobs import service as jobs_service
    while jobs_service.run_once(S) is not None:
        pass
    st = c.get("/api/verification/status", headers=h).json()
    assert st["badge"] != "verified" and all(d["status"] == "failed" for d in st["documents"])
    assert st["trust_score"] == 0
