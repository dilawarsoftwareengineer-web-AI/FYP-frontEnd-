from tests.core.conftest import business_client, investor_client, set_badge


def _setup():
    a, bpa = business_client("a@example.com", name="Alpha Agri Foods", sector="Agritech")
    a.put("/api/businesses/me/financials/2023", json={"revenue": "5000000", "growth_rate": "40"})
    b, bpb = business_client("b@example.com", name="Beta Pay", sector="Fintech", year_established=2015, business_type="established")
    b.put("/api/businesses/me/financials/2022", json={"revenue": "90000000", "growth_rate": "5"})
    b.put("/api/businesses/me/financials/2023", json={"revenue": "20000000", "growth_rate": "10"})
    c, bpc = business_client("c@example.com", name="Gamma Health", sector="Healthtech")
    set_badge(bpb["id"], "verified", 85)
    inv, _ = investor_client()
    return inv, bpa, bpb, bpc


def test_search_filters_and_sort():
    inv, bpa, bpb, bpc = _setup()
    r = inv.get("/api/search", params={"q": "agri"}).json()
    assert r["total"] == 1 and r["items"][0]["id"] == bpa["id"]
    assert inv.get("/api/search", params={"q": "zzz-nothing"}).json()["total"] == 0
    assert inv.get("/api/search", params={"sector": "fintech"}).json()["items"][0]["id"] == bpb["id"]
    assert inv.get("/api/search", params={"verified": "verified"}).json()["total"] == 1
    # latest-year revenue is used (Beta's 2023 = 20M, not 2022's 90M)
    r = inv.get("/api/search", params={"min_revenue": "10000000"}).json()
    assert [i["id"] for i in r["items"]] == [bpb["id"]]
    r = inv.get("/api/search", params={"min_revenue": "1000000", "min_growth": "20"}).json()
    assert [i["id"] for i in r["items"]] == [bpa["id"]]
    r = inv.get("/api/search", params={"sort": "revenue", "order": "desc"}).json()
    assert [i["id"] for i in r["items"]][:2] == [bpb["id"], bpa["id"]]
    r = inv.get("/api/search", params={"size": 2, "page": 2, "sort": "name", "order": "asc"}).json()
    assert r["total"] == 3 and len(r["items"]) == 1 and r["page"] == 2
    assert inv.get("/api/search", params={"min_revenue": "10", "max_revenue": "1"}).status_code == 422
    assert inv.get("/api/search", params={"q": "%"}).json()["total"] == 0  # wildcard escaped


def test_investor_search_visibility():
    investor_client("v1@example.com", display_name="Visible Ventures")
    investor_client("v2@example.com", display_name="Hidden Holdings", visibility="hidden")
    biz, bp = business_client("bz@example.com")
    assert biz.get("/api/search", params={"type": "investors"}).status_code == 403
    assert biz.get("/api/search").status_code == 403
    set_badge(bp["id"], "verified", 90)
    r = biz.get("/api/search", params={"type": "investors", "q": "ventures"}).json()
    assert r["total"] == 1
    assert biz.get("/api/search", params={"type": "investors"}).json()["total"] == 1
