"""Scope-document behaviour checks, one or more per feature id (M01-FE01 .. M12-FE05).

Expected numbers are worked out by hand in the comments, never by calling the function under test.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.core.ratelimit import limiter
from app.database import models as m
from app.database.session import SessionLocal
from app.recommendation import scoring
from tests.core.conftest import (_fresh_db, business_client, investor_client, make_admin, new_client,  # noqa: F401
                                 register)

THIS_YEAR = date.today().year


def _set(model, ident, **values):
    s = SessionLocal()
    row = s.get(model, ident)
    for k, v in values.items():
        setattr(row, k, v)
    s.commit()
    s.close()


def _fin(client, year, revenue, **extra):
    r = client.post("/api/businesses/me/financials", json={"year": year, "revenue": str(revenue), **extra})
    assert r.status_code == 201, r.text


def _business(n: int, **profile):
    """Business number n with a unique email and CNIC."""
    limiter.reset()
    return business_client(f"b{n}@example.com", owner_cnic=f"35202-{n:07d}-1", **profile)


def _points(client, business_id, chart):
    r = client.get(f"/api/businesses/{business_id}/charts/{chart}")
    assert r.status_code == 200, r.text
    return {s["name"]: [(p["x"], p["y"]) for p in s["points"]] for s in r.json()["series"]}


# ---------------------------------------------------------------- M02 charts, M09 runway, M10
def test_m02_fe04_charts_keep_year_order_and_never_fill_a_missing_year():
    biz, p = business_client(year_established=2018)
    _fin(biz, 2022, 125, growth_rate="25")
    _fin(biz, 2019, 100)                      # entered later, and 2020-2021 are missing
    assert _points(biz, p["id"], "revenue")["Revenue (PKR)"] == [(2019, 100.0), (2022, 125.0)]
    assert _points(biz, p["id"], "growth")["Revenue growth (%)"] == [(2019, None), (2022, 25.0)]


@pytest.mark.parametrize("revenue,margin,profit", [("1000", "20", 200.0), ("1000", "-15", -150.0), ("0", "20", 0.0)])
def test_m10_fe02_profit_keeps_its_sign_and_zero_revenue_is_not_missing(revenue, margin, profit):
    biz, p = business_client()
    _fin(biz, THIS_YEAR, revenue, profit_margin=margin)
    got = _points(biz, p["id"], "profit")
    assert got["Estimated profit (PKR)"] == [(THIS_YEAR, profit)]
    assert got["Profit margin (%)"] == [(THIS_YEAR, float(margin))]


def test_m09_fe05_and_m10_fe03_runway_is_cash_over_monthly_spend():
    biz, p = business_client()                                   # a startup
    _fin(biz, THIS_YEAR - 1, 0, cash_balance="1200000", monthly_expenses="100000")   # 1,200,000 / 100,000 = 12
    _fin(biz, THIS_YEAR, 0, cash_balance="500000", monthly_expenses="0")             # no burn: not applicable
    assert _points(biz, p["id"], "burn")["Runway (months)"] == [(THIS_YEAR - 1, 12.0), (THIS_YEAR, None)]


def test_m09_fe05_established_business_has_no_burn_values():
    biz, p = business_client(business_type="established")
    r = biz.post("/api/businesses/me/financials", json={"year": THIS_YEAR, "revenue": "10", "cash_balance": "5"})
    assert r.status_code == 422, r.text


def test_m02_fe03_switching_to_established_clears_only_the_startup_fields():
    biz, p = business_client()
    _fin(biz, THIS_YEAR, 500, cash_balance="900", monthly_expenses="100", customers=7)
    from tests.core.conftest import BUSINESS
    r = biz.put("/api/businesses/me", json={**BUSINESS, "business_type": "established"})
    assert r.status_code == 200, r.text
    (rec,) = biz.get("/api/businesses/me/financials").json()["items"]
    assert rec["customers"] == 7 and float(rec["revenue"]) == 500
    assert not rec.get("cash_balance") and not rec.get("monthly_expenses")


def test_m02_fe05_two_edits_give_three_readable_snapshots():
    from tests.core.conftest import BUSINESS
    biz, _ = business_client()
    for city in ("Lahore", "Karachi"):
        assert biz.put("/api/businesses/me", json={**BUSINESS, "city": city}).status_code == 200
    items = biz.get("/api/businesses/me/versions").json()["items"]
    assert [v["version_number"] for v in items] == [3, 2, 1]
    cities = [biz.get(f"/api/businesses/me/versions/{v['id']}").json()["snapshot"].get("city") for v in items]
    assert cities == ["Karachi", "Lahore", None]


# ---------------------------------------------------------------- M03 investor profile
def test_m03_fe02_portfolio_may_be_empty_or_hold_several_entries_owned_by_one_investor():
    inv, _ = investor_client()
    assert inv.get("/api/investors/me").json()["portfolio"] == []
    for company, amount, roi in (("First Co", "1000", "12.5"), ("Second Co", None, None)):
        r = inv.post("/api/investors/me/portfolio", json={"company": company, "amount": amount, "roi": roi})
        assert r.status_code == 201, r.text
    rows = inv.get("/api/investors/me").json()["portfolio"]
    assert [(x["company"], x["amount"] and float(x["amount"]), x["roi"]) for x in rows] == [
        ("First Co", 1000.0, 12.5), ("Second Co", None, None)]
    other, _ = investor_client("other@example.com")
    assert other.delete(f"/api/investors/me/portfolio/{rows[0]['id']}").status_code in (403, 404)
    assert len(inv.get("/api/investors/me").json()["portfolio"]) == 2


# ---------------------------------------------------------------- M05 recommendation
def test_m05_fe01_and_fe02_sector_similarity_known_outcomes():
    sims = scoring.sector_similarities("solar irrigation pumps", ["solar irrigation pumps", "dental clinic software", ""])
    assert sims[0] == pytest.approx(1.0) and sims[1] == 0.0 and sims[2] == 0.0
    assert scoring.sector_similarities("", ["", ""]) == [0.0, 0.0]
    assert scoring.sector_similarities("anything", []) == []


def test_m05_fe03_composite_is_point_eight_for_the_documented_example(monkeypatch):
    # 0.5*0.8 + 0.3*1 + 0.2*0.5 = 0.80; amount 1.5x the ceiling gives A = 1 - 0.5/1 = 0.5
    monkeypatch.setattr(scoring, "sector_similarities", lambda text, texts: [0.8] * len(texts))
    cands = [scoring.Candidate(2, "x", "early", 150.0, 70), scoring.Candidate(1, "x", "early", 150.0, 90),
             scoring.Candidate(3, "x", "early", 150.0, 90)]
    rows = scoring.rank("x", ["early"], 50.0, 100.0, cands)
    assert [r["score"] for r in rows] == [0.8, 0.8, 0.8]
    assert [r["business_id"] for r in rows] == [1, 3, 2]     # higher Trust Score first, then lower id


def test_m03_fe03_and_m05_fe04_new_sectors_change_only_that_investors_feed():
    _, farm = _business(1, name="Crop Yield Co", sector="Agritech", description="crop irrigation sensors")
    _, bank = _business(2, name="Ledger Pay", sector="Fintech", description="payment ledger software")
    for p in (farm, bank):
        _set(m.BusinessProfile, p["id"], badge="verified")
    mine, _ = investor_client("mine@example.com", sectors=["Agritech"], interest_text="")
    theirs, _ = investor_client("theirs@example.com", sectors=["Agritech"], interest_text="")
    feed = lambda c: [x["business_id"] for x in c.get("/api/recommendations").json()["items"]]  # noqa: E731
    assert feed(mine) == [farm["id"], bank["id"]] and feed(theirs) == [farm["id"], bank["id"]]
    from tests.core.conftest import INVESTOR
    assert mine.put("/api/investors/me", json={**INVESTOR, "sectors": ["Fintech"], "interest_text": ""}).status_code == 200
    assert feed(mine) == [bank["id"], farm["id"]]
    assert feed(theirs) == [farm["id"], bank["id"]]


# ---------------------------------------------------------------- M07 search
@pytest.fixture()
def catalogue():
    """Three businesses with known values: (name, sector, revenue, growth, trust, badge, tier)."""
    rows = [("Alpha Farms", "Agritech", 100, "10", 40, "verified", "tier_3"),
            ("Beta Farms", "Agritech", 200, "20", 90, "verified", "tier_2"),
            ("Gamma Pay", "Fintech", 300, "30", 60, "pending", None)]
    ids = {}
    for n, (name, sector, revenue, growth, trust, badge, tier) in enumerate(rows, 1):
        client, p = _business(n, name=name, sector=sector, description="")
        _fin(client, THIS_YEAR, revenue, growth_rate=growth)
        _set(m.BusinessProfile, p["id"], badge=badge, trust_score=trust, tier=tier)
        ids[name.split()[0]] = p["id"]
    inv, _ = investor_client()

    def names(**params):
        r = inv.get("/api/search", params=params)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["total"] >= len(body["items"])
        return [x["name"].split()[0] for x in body["items"]]

    return names


@pytest.mark.parametrize("params,expected", [
    ({"q": "farm"}, {"Alpha", "Beta"}), ({"q": "FINTECH"}, {"Gamma"}), ({"q": "zzz"}, set()), ({"q": "%"}, set()),
    ({"sector": "agritech"}, {"Alpha", "Beta"}), ({"tier": "tier_2"}, {"Beta"}),
    ({"verified": "pending"}, {"Gamma"}), ({"business_type": "established"}, set()),
    ({"min_revenue": 200}, {"Beta", "Gamma"}), ({"max_revenue": 200}, {"Alpha", "Beta"}),
    ({"min_revenue": "200.01"}, {"Gamma"}), ({"min_growth": 20}, {"Beta", "Gamma"}), ({"max_growth": 20}, {"Alpha", "Beta"}),
    ({"q": "farm", "min_revenue": 150, "verified": "verified"}, {"Beta"}),
])
def test_m07_fe01_to_fe03_filters_and_their_intersections(catalogue, params, expected):
    assert set(catalogue(**params)) == expected


@pytest.mark.parametrize("sort,ascending", [("revenue", ["Alpha", "Beta", "Gamma"]),
                                            ("trust_score", ["Alpha", "Gamma", "Beta"]),
                                            ("date", ["Alpha", "Beta", "Gamma"])])
def test_m07_fe04_sort_both_ways_and_pagination_is_complete(catalogue, sort, ascending):
    assert catalogue(sort=sort, order="asc") == ascending
    assert catalogue(sort=sort, order="desc") == ascending[::-1]
    assert [catalogue(sort=sort, order="asc", page=p, size=1)[0] for p in (1, 2, 3)] == ascending


def test_m07_fe02_reversed_revenue_limits_are_refused(catalogue):
    inv, _ = investor_client("x@example.com")
    assert inv.get("/api/search", params={"min_revenue": 2, "max_revenue": 1}).status_code == 422


# ---------------------------------------------------------------- M10 comparison, M11 ratings
def test_m10_fe04_and_fe05_comparison_takes_two_to_five_distinct_businesses():
    ids = [_business(n, name=f"Company {n}")[1]["id"] for n in range(1, 7)]
    for i in ids:
        _set(m.BusinessProfile, i, badge="verified")
    inv, _ = investor_client()
    get = lambda chosen: inv.get("/api/compare/report", params=[("ids", i) for i in chosen])  # noqa: E731
    for count in (2, 3, 5):
        r = get(ids[:count])
        assert r.status_code == 200 and r.content.startswith(b"%PDF"), count
    assert get(ids[:1]).status_code == 422
    assert get(ids[:6]).status_code == 422
    assert get([ids[0], ids[0]]).status_code == 422
    import io

    import pypdfium2
    pdf = pypdfium2.PdfDocument(io.BytesIO(get(ids[:2]).content))
    text = " ".join(pdf[i].get_textpage().get_text_range() for i in range(len(pdf)))
    assert "Company 1" in text and "Company 2" in text and "Company 3" not in text


def test_m11_fe01_and_fe03_mean_of_five_four_three_and_replacement():
    biz, p = business_client()
    _set(m.BusinessProfile, p["id"], badge="verified")
    investors = []
    for n, stars in enumerate((5, 4, 3), 1):
        limiter.reset()
        inv, _ = investor_client(f"i{n}@example.com")
        inv.get(f"/api/businesses/{p['id']}")
        r = inv.post(f"/api/businesses/{p['id']}/reviews", json={"stars": stars})
        assert r.status_code == 201, r.text
        investors.append(inv)
    assert (r.json()["average_rating"], r.json()["rating_count"]) == (4.0, 3)
    r = investors[2].post(f"/api/businesses/{p['id']}/reviews", json={"stars": 5})      # 5, 4, 5 -> 4.67
    assert r.json()["replaced"] and r.json()["rating_count"] == 3
    assert r.json()["average_rating"] == pytest.approx(14 / 3, abs=0.01)
    assert biz.post(f"/api/businesses/{p['id']}/reviews", json={"stars": 5}).status_code == 403


# ---------------------------------------------------------------- M12 audit and analytics
def test_m12_fe01_a_decision_is_not_kept_when_it_cannot_be_logged(monkeypatch):
    _, p = business_client()
    admin = make_admin()

    def broken(*args, **kwargs):
        raise RuntimeError("audit store unavailable")

    monkeypatch.setattr("app.admin.api.audit", broken)
    from fastapi.testclient import TestClient

    from app.main import app
    quiet = TestClient(app, raise_server_exceptions=False, cookies=admin.cookies, headers=admin.headers)
    r = quiet.post(f"/api/admin/verifications/{p['id']}/override",
                   json={"decision": "reject", "reason": "Fixture reason", "reason_code": "details_mismatch"})
    assert r.status_code == 500
    s = SessionLocal()
    assert s.get(m.BusinessProfile, p["id"]).badge == "not_verified"
    assert s.query(m.VerificationDecision).count() == 0
    assert s.query(m.TrustScoreRecord).filter_by(source="override").count() == 0
    s.close()


def test_m12_fe05_analytics_counts_match_the_fixture_and_handle_nothing_to_divide():
    admin = make_admin()
    empty = admin.get("/api/admin/analytics", params={"period": 30}).json()
    assert empty["match_conversion"]["rate"] is None
    assert empty["user_growth"]["total"] == {"business": 0, "investor": 0, "admin": 1}
    register("b@example.com", "business")
    register("i@example.com", "investor")
    register("j@example.com", "investor")
    got = admin.get("/api/admin/analytics", params={"period": 30}).json()
    assert got["user_growth"]["new_in_period"] == {"business": 1, "investor": 2, "admin": 1}
    assert new_client().get("/api/admin/analytics").status_code == 401
    biz, _ = business_client("c@example.com")
    assert biz.get("/api/admin/analytics").status_code == 403
    for period in (0, 366):
        assert admin.get("/api/admin/analytics", params={"period": period}).status_code == 422


def test_m12_fe02_a_second_reviewer_cannot_overwrite_a_decision_they_never_saw():
    """Both reviewers open the case before either decides. The second decision must be refused."""
    _, p = business_client()
    first, second = make_admin("one@example.com"), make_admin("two@example.com")
    url = f"/api/admin/verifications/{p['id']}"
    seen = second.get(url).json()
    decide = lambda who, verdict, code, view: who.post(f"{url}/override", json={  # noqa: E731
        "decision": verdict, "reason": "Fixture reason", "reason_code": code, "document_set": view["document_set"],
        "seen_decision": view["decision_revision"]})
    assert decide(first, "approve", "documents_consistent", first.get(url).json()).status_code == 200
    r = decide(second, "reject", "details_mismatch", seen)
    assert r.status_code == 409 and r.json()["error"]["code"] == "stale_decision", r.text
    assert first.get(url).json()["business"]["badge"] == "verified"
    # After a refresh the second reviewer has seen it and may decide.
    assert decide(second, "reject", "details_mismatch", second.get(url).json()).status_code == 200


@pytest.mark.parametrize("cash,runway,warns", [("1200000", 12.0, False), ("600000", 6.0, False), ("500000", 5.0, True)])
def test_m10_fe03_runway_warning_starts_below_six_months(cash, runway, warns):
    biz, p = business_client()
    _fin(biz, THIS_YEAR, 1000, cash_balance=cash, monthly_expenses="100000")
    r = biz.get(f"/api/businesses/{p['id']}/analytics")
    assert r.status_code == 200, r.text
    got = r.json()
    assert (got["runway"], got["runway_warning"], got["burn_rate"]) == (runway, warns, 100000.0)


@pytest.mark.parametrize("years", [(2025,), (2023, 2024, 2025)])
def test_m10_fe05_chart_images_show_whole_years_and_runway_on_its_own_axis(years, monkeypatch):
    """D009: the exported chart labelled years like 2023.25 and drew months on the rupee axis."""
    from types import SimpleNamespace

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from app.visualization import service

    records = [SimpleNamespace(year=y, monthly_expenses=200_000, cash_balance=900_000) for y in years]
    drawn = []
    monkeypatch.setattr(plt, "close", drawn.append)
    assert service.chart_png(service.chart_data(records, "burn")).startswith(b"\x89PNG")
    fig = drawn[0]
    fig.canvas.draw()
    money, months = fig.axes
    labels = [t.get_text() for t in money.get_xticklabels()]
    assert all(label.isdigit() for label in labels) and len(set(labels)) == len(labels), labels
    assert [list(line.get_ydata()) for line in months.get_lines()] == [[4.5] * len(years)]   # 900,000 / 200,000
    assert len(money.get_lines()) == 2
    monkeypatch.undo()
    plt.close(fig)
