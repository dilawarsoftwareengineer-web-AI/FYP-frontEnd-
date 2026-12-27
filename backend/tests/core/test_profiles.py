from tests.core.conftest import BUSINESS, business_client, investor_client, make_admin, register, set_badge


def test_business_profile_validation():
    c = register("v@example.com", "business")
    bad = {**BUSINESS, "owner_cnic": "123", "funding_sought": "0"}
    r = c.put("/api/businesses/me", json=bad)
    assert r.status_code == 422
    fields = {d["field"] for d in r.json()["error"]["details"]}
    assert {"owner_cnic", "funding_sought"} <= fields
    r = c.put("/api/businesses/me", json={k: v for k, v in BUSINESS.items() if k != "name"})
    assert r.status_code == 422


def test_business_profile_versions_and_audit():
    c, bp = business_client()
    assert bp["badge"] == "not_verified" and bp["owner_cnic"] == "35202-1234567-1"
    c.put("/api/businesses/me", json={**BUSINESS, "sector": "Fintech"})
    c.put("/api/businesses/me", json={**BUSINESS, "sector": "Healthtech", "funding_sought": "6000000"})
    versions = c.get("/api/businesses/me/versions").json()["items"]
    assert len(versions) == 3
    assert set(versions[0]["changed_fields"]) == {"sector", "funding_sought"}
    first = c.get(f"/api/businesses/me/versions/{versions[-1]['id']}").json()
    assert first["read_only"] and first["snapshot"]["sector"] == "Agritech"
    assert c.get("/api/businesses/me").json()["sector"] == "Healthtech"


def test_financial_records_duplicate_year_and_decimal():
    c, _ = business_client()
    rec = {"year": 2022, "revenue": "1200000.50", "profit_margin": "12.5", "growth_rate": "30", "customers": 100,
           "monthly_expenses": "100000", "cash_balance": "1200000"}
    r = c.post("/api/businesses/me/financials", json=rec)
    assert r.status_code == 201, r.text
    assert r.json()["revenue"] == "1200000.50" and r.json()["currency"] == "PKR"
    assert c.post("/api/businesses/me/financials", json=rec).status_code == 409
    assert c.post("/api/businesses/me/financials", json={**rec, "year": 2023, "revenue": "-5"}).status_code == 422
    assert c.post("/api/businesses/me/financials", json={**rec, "year": 2010}).status_code == 422  # before establishment
    r = c.put("/api/businesses/me/financials/2023", json={"revenue": "2000000", "growth_rate": "66.67"})
    assert r.status_code == 200
    items = c.get("/api/businesses/me/financials").json()["items"]
    assert [i["year"] for i in items] == [2022, 2023]
    assert c.delete("/api/businesses/me/financials/2023").status_code == 204


def test_startup_only_fields_rejected_for_established():
    c, _ = business_client(business_type="established", year_established=2010)
    r = c.put("/api/businesses/me/financials/2022", json={"revenue": "100", "monthly_expenses": "5"})
    assert r.status_code == 422


def test_business_view_permissions_and_cnic_masking():
    _, bp = business_client()
    other, _ = business_client("other@example.com", name="Other Synthetic Co")
    assert other.get(f"/api/businesses/{bp['id']}").status_code == 403
    inv, _ = investor_client()
    view = inv.get(f"/api/businesses/{bp['id']}").json()
    assert "owner_cnic" not in view and "registration_number" not in view
    assert make_admin().get(f"/api/businesses/{bp['id']}").json()["owner_cnic"] == "*****-*******-1"


def test_investor_profile_validation_and_portfolio():
    c = register("i@example.com", "investor")
    r = c.put("/api/investors/me", json={"display_name": "X Capital", "sectors": ["Agritech"], "stages": ["early"],
                                         "ticket_min": "500", "ticket_max": "100"})
    assert r.status_code == 422
    c2, ip = investor_client("i2@example.com")
    assert ip["portfolio"] == [] and set(ip["sectors"]) == {"Agritech", "Fintech"}
    r = c2.post("/api/investors/me/portfolio", json={"company": "Synthetic Co", "amount": "2500000", "roi": "15.5"})
    assert r.status_code == 201
    assert c2.get("/api/investors/me").json()["portfolio"][0]["company"] == "Synthetic Co"
    r = c2.put("/api/investors/me", json={"display_name": "X Capital", "sectors": ["Healthtech"], "stages": ["growth"],
                                          "ticket_min": "100", "ticket_max": "500"})
    assert r.json()["sectors"] == ["Healthtech"]


def test_investor_visibility_br7():
    _, ip = investor_client()
    biz, bp = business_client()
    assert biz.get(f"/api/investors/{ip['id']}").status_code == 403
    set_badge(bp["id"], "pending")
    assert biz.get(f"/api/investors/{ip['id']}").status_code == 403
    set_badge(bp["id"], "verified", 80)
    r = biz.get(f"/api/investors/{ip['id']}")
    assert r.status_code == 200 and "visibility" not in r.json()
    # hidden profiles are not visible even to verified businesses
    inv2, ip2 = investor_client("hidden@example.com", visibility="hidden")
    assert biz.get(f"/api/investors/{ip2['id']}").status_code == 403
    other_inv, _ = investor_client("third@example.com")
    assert other_inv.get(f"/api/investors/{ip['id']}").status_code == 403


def test_financial_save_runs_anomaly_scan_fr_12_3():
    """FR-12.3/FR-6.5: saving financial data triggers the Algorithm 6 scan (YoY revenue > 300 %)."""
    from sqlalchemy import select

    from app.database.models import FraudAlert
    from app.database.session import SessionLocal

    c, _ = business_client()
    base = {"profit_margin": "10", "growth_rate": "10", "customers": 10,
            "monthly_expenses": "100000", "cash_balance": "1200000"}
    assert c.post("/api/businesses/me/financials", json={**base, "year": 2022, "revenue": "100000"}).status_code == 201
    with SessionLocal() as s:
        assert s.scalars(select(FraudAlert)).all() == []
    assert c.post("/api/businesses/me/financials", json={**base, "year": 2023, "revenue": "1000000"}).status_code == 201
    with SessionLocal() as s:
        alerts = s.scalars(select(FraudAlert)).all()
        assert [a.metric for a in alerts] == ["revenue_yoy_change"]
