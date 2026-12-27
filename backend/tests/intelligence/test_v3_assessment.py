"""V3: extraction rules, figure checks, the anomaly artifact, the unified categories and the API."""
import hashlib
import io
from types import SimpleNamespace

import pytest

from app.analytics import dual
from app.assessment import credibility, extraction, service
from tests.security.conftest import *  # noqa: F401,F403
from tests.security.conftest import _fresh_db, anon_client, business_client, db, investor_client, make_admin, models  # noqa: F401

POSITION = """Statement of Financial Position
As at June 30, 2024
Note 2024 2023
Rupees in thousand
SHARE CAPITAL AND RESERVES
Issued, subscribed and paid-up capital 7 1,000,000 1,000,000
Reserves 8 3,000,000 2,500,000
4,000,000 3,500,000
NON-CURRENT LIABILITIES
Long term financing 9 1,000,000 1,100,000
CURRENT LIABILITIES
Trade and other payables 11 3,000,000 2,900,000
TOTAL EQUITY AND LIABILITIES 8,000,000 7,500,000
"""
PROFIT = """Statement of Profit or Loss
For the year ended June 30, 2024
Rupees in thousand
Revenue - net 20 10,000,000 9,000,000
Cost of sales 21 (7,000,000) (6,500,000)
Gross profit 3,000,000 2,500,000
Administrative expenses (900,000) (800,000)
Other income 100,000 90,000
Profit before taxation 1,400,000 1,200,000
Taxation (400,000) (350,000)
Profit for the year 1,000,000 850,000
Earnings per share - basic and diluted 10.00 8.50
"""
NOW = {"sales": 1e10, "total_assets": 8e9, "equity": 4e9, "profit_after_tax": 1e9, "profit_before_tax": 1.4e9}
BEFORE = {"sales": 9e9, "total_assets": 7.5e9, "equity": 3.5e9, "profit_after_tax": 8.5e8, "profit_before_tax": 1.2e9}


def pdf_bytes(*pages: str) -> bytes:
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    for page in pages:
        for i, line in enumerate(page.splitlines()):
            c.drawString(40, 800 - 14 * i, line)
        c.showPage()
    c.save()
    return buffer.getvalue()


def record(year, revenue, margin=10.0):
    return SimpleNamespace(year=year, revenue=revenue, profit_margin=margin)


def business(badge="not_verified"):
    return SimpleNamespace(id=1, badge=badge, name="Sample Foods Limited")


def statement(revenue=1e10, confidence="medium", name_found=True):
    figures = {item: {"value": v, "previous": p, "page": 2, "confidence": confidence, "unit": 1000}
               for item, v, p in (("revenue", revenue, 9e9), ("total_assets", 8e9, 7.5e9), ("total_equity", 4e9, 3.5e9),
                                  ("profit_after_tax", 1e9, 8.5e8), ("profit_before_tax", 1.4e9, 1.2e9))}
    return {"status": "extracted", "figures": figures, "missing": ["gross_profit"], "fiscal_year": 2024,
            "business_name_found": name_found, "sha256": "a" * 64, "filename": "s.pdf"}


def test_extraction_reads_figures_units_and_pages():
    result = extraction.extract(pdf_bytes("Sample Foods Limited annual report", POSITION, PROFIT))
    figures = {k: (v["value"], v["previous"], v["page"]) for k, v in result["figures"].items()}
    assert figures["revenue"] == (1e10, 9e9, 3)
    assert figures["profit_before_tax"] == (1.4e9, 1.2e9, 3)
    assert figures["profit_after_tax"] == (1e9, 8.5e8, 3)
    assert figures["total_assets"] == (8e9, 7.5e9, 2)
    assert figures["total_equity"] == (4e9, 3.5e9, 2)  # the unlabelled subtotal
    assert result["figures"]["revenue"]["verification"].startswith("extracted")


def test_unit_symbols_and_multi_year_tables():
    assert extraction.unit_of("Rs \u2018000") == 1000 and extraction.unit_of("Rs in million") == 1_000_000
    assert extraction.statement_kind("Six years at a glance\n" + PROFIT) is None


def test_ratios_and_consistency():
    values = credibility.ratios(NOW, BEFORE)
    assert values["equity_ratio"] == 0.5 and values["net_margin"] == 0.1
    assert values["sales_growth"] == pytest.approx(1 / 9)
    assert credibility.ratios({"sales": 5}, None)["equity_ratio"] is None
    assert credibility.consistency(NOW) == []
    codes = [f["code"] for f in credibility.consistency({**NOW, "equity": 9e9, "profit_after_tax": 2e10})]
    assert codes == ["equity_above_assets", "profit_above_sales", "profit_after_tax_above_before_tax"]


def test_anomaly_model_is_the_recorded_file_and_never_guesses(tmp_path):
    assert credibility.load() is not None
    assert credibility.anomaly(NOW, BEFORE)["status"] in ("typical", "unusual")
    assert credibility.anomaly({**NOW, "profit_after_tax": 8e9}, BEFORE)["status"] == "unusual"
    assert credibility.anomaly({"sales": 1.0}, None)["status"] == "not_assessed"
    assert credibility.anomaly(NOW, BEFORE, directory=tmp_path)["status"] == "model_unavailable"


def test_funding_model_gives_no_probability():
    funding = service.funding_potential()
    assert funding["status"] == "not_trainable" and funding["probability"] is None


def test_categories():
    def category(badge, records, doc, flags=(), verified=1):
        return service.build(business(badge), records, doc, list(flags), verified)["overall"]["category"]

    good = [record(2024, 1e10)]
    assert category("not_verified", [], None) == "unable_to_assess"
    assert category("not_verified", good, None) == "insufficient_evidence"
    assert category("verified", good, None) == "promising_needs_verification"
    assert category("verified", good, statement()) == "strong_evidence"
    assert category("verified", good, statement(name_found=False)) == "promising_needs_verification"
    assert category("verified", [record(2024, 3e10)], statement()) == "elevated_risk"
    assert category("verified", good, statement(), flags=["open alert"]) == "elevated_risk"
    # a weak reading is something to check, not a risk
    assert category("verified", [record(2024, 3e10)], statement(confidence="low")) == "promising_needs_verification"


def test_result_has_no_score_and_no_fraud_label():
    result = service.build(business(), [record(2024, 1e10)], statement(), [], 0)
    assert result["overall"]["confidence"] == "low"
    assert not {"score", "probability"} & set(result["overall"])
    assert result["business_credibility"]["fraud"].startswith("Not assessed")


def test_v1_and_v2_files_are_unchanged():
    from app.analytics import predictor

    for version, spec in dual.SPECS.items():
        meta_model, _ = predictor.load(version)
        assert meta_model is not None
        path = credibility.ARTIFACTS.parents[1] / f"funding_model_{version}.joblib"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == spec.sha256


# ------------------------------------------------------------------ through the API
def owner(email="v3@example.com", revenue="10000000000"):
    client, b = business_client(email)
    r = client.post("/api/businesses/me/financials", json={"year": 2024, "revenue": revenue, "profit_margin": "10"})
    assert r.status_code in (200, 201), r.text
    return client, b["id"], b["name"]


def upload(client, bid, data, year=2024, mime="application/pdf"):
    return client.post(f"/api/businesses/{bid}/v3-assessment", data={"fiscal_year": str(year)},
                       files={"file": ("statement.pdf", data, mime)})


def test_api_without_and_with_a_statement(db):
    client, bid, name = owner()
    before = client.get(f"/api/businesses/{bid}").json()
    v1 = client.get(f"/api/businesses/{bid}/analytics").json()["success_prob"]
    first = client.get(f"/api/businesses/{bid}/v3-assessment").json()
    assert first["overall"]["category"] == "insufficient_evidence" and first["experimental"] is True
    assert first["funding_potential"]["probability"] is None

    r = upload(client, bid, pdf_bytes(name, POSITION, PROFIT))
    assert r.status_code == 200, r.text
    second = r.json()
    assert second["document_reliability"]["statement"]["figures"]["revenue"]["page"] == 3
    assert second["business_credibility"]["declared_vs_statement"]["matches"]
    # the figures are remembered, and unchanged inputs add no history row
    again = client.get(f"/api/businesses/{bid}/v3-assessment").json()
    assert again["id"] == second["id"]
    assert len(client.get(f"/api/businesses/{bid}/v3-assessments").json()["items"]) == 2
    # nothing else moved
    after = client.get(f"/api/businesses/{bid}").json()
    assert (after.get("trust_score"), after.get("badge"), after.get("tier")) == (before.get("trust_score"), before.get("badge"), before.get("tier"))
    assert client.get(f"/api/businesses/{bid}/analytics").json()["success_prob"] == v1


def test_api_contradiction_raises_risk_without_calling_it_fraud():
    client, bid, name = owner(revenue="30000000000")
    result = upload(client, bid, pdf_bytes(name, POSITION, PROFIT)).json()
    assert result["overall"]["category"] == "elevated_risk"
    assert result["business_credibility"]["fraud"].startswith("Not assessed")


@pytest.mark.parametrize("data,status", [(b"", 400), (b"hello", 415), (b"%PDF-1.4 broken", 422)])
def test_api_rejects_bad_files(data, status):
    client, bid, _ = owner()
    assert upload(client, bid, data).status_code == status


def test_api_handles_a_pdf_with_no_text_and_bad_years():
    client, bid, _ = owner()
    result = upload(client, bid, pdf_bytes("")).json()
    assert result["document_reliability"]["statement"]["status"] in ("no_text_layer", "no_figures_found")
    assert result["overall"]["category"] != "elevated_risk"
    assert upload(client, bid, pdf_bytes(""), year=1900).status_code == 400


def test_api_access():
    client, bid, _ = owner()
    other, _ = business_client("other3@example.com", name="Other Co", registration_number="REG-0031")
    investor, _ = investor_client("inv3@example.com")
    path = f"/api/businesses/{bid}/v3-assessment"
    assert other.get(path).status_code == 403 and upload(other, bid, b"%PDF").status_code == 403
    assert investor.get(path).status_code == 403
    assert anon_client().get(path).status_code == 401
    assert make_admin().get(path).status_code == 200


def test_concurrent_extraction_is_safe():
    from concurrent.futures import ThreadPoolExecutor

    data = pdf_bytes("x", POSITION, PROFIT)
    with ThreadPoolExecutor(8) as pool:
        values = list(pool.map(lambda _: extraction.extract(data)["figures"]["revenue"]["value"], range(24)))
    assert values == [1e10] * 24


def test_command_line_assessment_stores_nothing(db):
    from scripts import assess_business as tool

    _, bp = business_client()
    before = db.query(models.V3Assessment).count() if hasattr(models, "V3Assessment") else None
    result = tool.run(db, bp["id"])
    assert result["overall"]["category"] and not db.new and not db.dirty
    from app.database.models import V3Assessment
    assert db.query(V3Assessment).count() == (before or 0)
