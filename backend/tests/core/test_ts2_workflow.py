"""Official checks, exemptions and the preview through the API. OCR is mocked; no registry is contacted."""
from __future__ import annotations

import base64
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.core.config import Settings, settings
from app.database.models import Notification
from app.trust import providers
from app.trust.models import Ts2Assessment
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import _fresh_db, business_client, db, make_admin  # noqa: F401
from tests.core.test_documents import NTN, biz, fake_ocr  # noqa: F401

SIX = ("registration", "cnic", "tax", "bank", "income_tax", "address")
TODAY = date.today().isoformat()
KEY = base64.b64encode(b"0" * 32).decode()  # a placeholder of the right shape


@pytest.fixture(autouse=True)
def preview(monkeypatch):
    monkeypatch.setattr(settings, "trust_policy_ts2", "preview")


@pytest.fixture()
def case(biz):
    owner, profile, upload, run = biz
    admin = make_admin()
    owner.patch("/api/businesses/me/registration", json={"legal_form": "private_limited", "taxpayer_type": "company"})
    url = f"/api/admin/official-checks/{profile['id']}"

    def check(kind, outcome="confirmed", **extra):
        revision = next(c for c in admin.get(url).json()["checks"] if c["kind"] == kind)["revision"]
        body = {"kind": kind, "revision": revision, "outcome": outcome, "reason": "Synthetic review",
                "evidence_reference": "TEST-REF-0001", "identifier_matches": True, "name_matches": True,
                "observed_at": TODAY, **extra}
        return admin.post(url, json=body)

    def approve(doc_type):
        document = upload(doc_type)
        run()
        r = admin.post(f"/api/admin/documents/{document}/review",
                       json={"decision": "approve", "reason_code": "documents_consistent", "reason": "Synthetic approval"})
        assert r.status_code == 200, r.text

    def mine():
        return owner.get("/api/businesses/me/verification").json()

    return owner, admin, profile, url, check, approve, mine


def test_documents_alone_never_verify_and_official_checks_complete_the_case(case, db):
    owner, _, _, _, check, approve, mine = case
    for t in SIX:
        approve(t)
    before = mine()["assessment"]
    # The NTN certificate earns nothing until FBR confirms the taxpayer.
    assert (before["d"], before["s"], before["badge"]) == (60, 0, "pending")
    assert check("fbr_identity").status_code == 201
    assert mine()["assessment"]["d"] == 75
    assert check("secp_incorporation").status_code == 201
    after = mine()["assessment"]
    assert (after["d"], after["s"], after["published"], after["badge"]) == (75, 10, 85, "verified")
    assert after["legacy"]["badge"] == owner.get("/api/verification/status").json()["badge"]
    assert db.query(Ts2Assessment).count() >= 3


def test_an_inactive_tax_list_entry_is_shown_but_changes_no_points(case):
    *_, check, approve, mine = case
    for t in SIX:
        approve(t)
    check("fbr_identity")
    check("secp_incorporation")
    check("income_tax_atl", "inactive", identifier_matches=False, name_matches=False, evidence_reference=None)
    out = mine()
    assert out["assessment"]["published"] == 85
    assert next(c for c in out["checks"] if c["kind"] == "income_tax_atl")["state"] == "inactive"


def test_changing_the_ntn_cancels_the_confirmation_and_tells_the_owner(case, db):
    owner, _, _, _, check, approve, mine = case
    approve("tax")
    check("fbr_identity")
    assert next(c for c in mine()["checks"] if c["kind"] == "fbr_identity")["state"] == "confirmed"
    r = owner.patch("/api/businesses/me/registration", json={"ntn_number": "0765432-1"})
    assert r.status_code == 200 and r.json()["ntn_number"] == "0765432-1"  # leading zero kept
    assert next(c for c in mine()["checks"] if c["kind"] == "fbr_identity")["state"] == "unchecked"
    assert db.scalar(select(Notification).where(Notification.title == "An official check has to be repeated"))


def test_stale_revision_incomplete_confirmation_and_bad_values_are_refused(case):
    owner, admin, _, url, check, _, _ = case
    revision = next(c for c in admin.get(url).json()["checks"] if c["kind"] == "fbr_identity")["revision"]
    owner.patch("/api/businesses/me/registration", json={"ntn_number": "7654321"})
    stale = admin.post(url, json={"kind": "fbr_identity", "revision": revision, "outcome": "confirmed", "reason": "Synthetic",
                                  "observed_at": TODAY, "evidence_reference": "TEST-REF", "identifier_matches": True,
                                  "name_matches": True})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "stale_identifiers"
    assert check("fbr_identity", name_matches=False).status_code == 422
    assert check("fbr_identity", evidence_reference="").status_code == 422
    assert check("fbr_identity", observed_at=(date.today() + timedelta(days=1)).isoformat()).status_code == 422
    assert owner.patch("/api/businesses/me/registration", json={"ntn_number": "12345"}).status_code == 422
    r = owner.patch("/api/businesses/me/registration", json={"taxpayer_type": "individual", "ntn_number": NTN})
    assert r.status_code == 422


def test_a_proprietor_is_identified_by_a_masked_cnic(case):
    owner, admin, _, url, *_ = case
    r = owner.patch("/api/businesses/me/registration", json={"taxpayer_type": "individual", "legal_form": "sole_proprietor"})
    assert r.json()["ntn_number"] is None and r.json()["masked_cnic"] == "*****-*******-1"
    body = admin.get(url).text
    assert "35202-1234567" not in body


def test_exemption_needs_a_request_a_reason_and_a_future_date(case):
    owner, admin, _, url, check, approve, mine = case
    for t in ("registration", "cnic", "tax", "bank", "address", "activity"):
        approve(t)
    check("fbr_identity")
    check("secp_incorporation")
    assert mine()["assessment"]["badge"] == "pending"
    assert owner.post("/api/businesses/me/return-exemption",
                      json={"basis": "Incorporated this year; no tax period has closed"}).status_code == 201
    assert admin.post(f"{url}/exemption/decision", json={"decision": "approved", "reason": "Checked"}).status_code == 422
    later = (date.today() + timedelta(days=200)).isoformat()
    assert admin.post(f"{url}/exemption/decision",
                      json={"decision": "approved", "reason": "New company", "next_check": later}).status_code == 200
    out = mine()["assessment"]
    assert (out["d"], out["published"], out["badge"]) == (72, 82, "verified")


def test_automatic_lookup_is_unavailable_and_a_bad_response_is_never_a_match(case, monkeypatch):
    _, admin, _, url, *_ = case
    r = admin.post(f"{url}/secp_incorporation/lookup")
    assert r.status_code == 409 and r.json()["error"]["code"] == "provider_unavailable"

    class Broken:
        mode = "test_fixture"

        def lookup(self, identifiers):
            return {"status": 200}

    monkeypatch.setitem(providers.PROVIDERS, "secp_incorporation", Broken())
    out = admin.post(f"{url}/secp_incorporation/lookup")
    assert out.status_code == 200 and out.json()["s"] == 0


def test_switched_off_the_preview_records_nothing_and_production_refuses_it(case, monkeypatch):
    _, admin, _, url, check, _, mine = case
    monkeypatch.setattr(settings, "trust_policy_ts2", "off")
    assert mine()["assessment"] is None
    assert check("fbr_identity").json()["error"]["code"] == "ts2_disabled"
    with pytest.raises(ValueError, match="TRUST_POLICY_TS2"):
        Settings(environment="production", trust_policy_ts2="preview", secret_key="x" * 40,
                 message_encryption_key=KEY, storage_encryption_key=KEY, cookie_secure=True,
                 cors_origins="https://example.test")


def test_comparison_command_reports_the_difference_and_writes_nothing(case, db):
    from scripts import compare_trust_policies as tool

    _, _, profile, _, _, approve, _ = case
    for t in ("registration", "cnic", "tax"):
        approve(t)
    stored = db.query(Ts2Assessment).count()
    report = tool.compare(db)
    row = next(r for r in report["businesses"] if r["business_id"] == profile["id"])
    assert (row["live_score"] == 100 or row["live_badge"] == "verified") and row["ts2_badge"] == "pending" and row["ts2_score"] == 15
    assert report["summary"]["would_lose_verified"] == 1 and row["reasons"]
    assert db.query(Ts2Assessment).count() == stored and not db.new and not db.dirty
