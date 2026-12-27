"""Rule checks, review workflow, labels, warning lists, re-checks and CNIC encryption. All names are fake."""
from __future__ import annotations

import pytest
from sqlalchemy import select, text

from app.database import models as m
from app.verification import checks, crypto, service
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import _fresh_db, business_client, db, investor_client, make_admin, new_client as anon_client  # noqa: F401
from tests.core.test_documents import NTN, TEXT, biz, doc, fake_ocr  # noqa: F401

CSV = "entity_name,list_type,source_url,list_date\n{}"
REASON = "Checked against the originals"


def row(name, kind="Fixture warning list", day="2026-12-01"):
    return f"{name},{kind},https://example.org/fake-list,{day}\n"


def import_list(admin, *names, expect=201):
    r = admin.post("/api/admin/warning-lists", files={"file": ("list.csv", CSV.format("".join(row(n) for n in names)).encode(), "text/csv")})
    assert r.status_code == expect, r.text
    return r.json()


def verified(biz_fixture):
    client, profile, upload, run = biz_fixture
    for t in ("registration", "tax", "cnic"):
        upload(t)
    assert run()["badge"] == "verified"
    return client, profile, upload, run


def results(db, business_id):
    db.expire_all()
    return {code: r.result for code, r in checks.current(db, business_id).items()}


def approve(admin, business_id, **kw):
    body = {"decision": "approve", "reason_code": "documents_consistent", "reason": REASON, **kw}
    return admin.post(f"/api/admin/verifications/{business_id}/override", json=body)


# ------------------------------------------------------------------ names
@pytest.mark.parametrize("a,b", [("Fixture Traders (Private) Limited", "FIXTURE TRADERS PVT. LTD."),
                                 ("Fixture Traders (SMC-Private) Limited", "Fixture Traders"),
                                 ("Fixture & Sons", "Fixture and Sons Ltd"), ("Traders Fixture", "Fixture Traders")])
def test_exact_names_after_normalising(a, b):
    assert checks.name_score(a, b) == 1.0


def test_near_match_is_above_the_threshold_and_a_different_company_is_not(monkeypatch):
    assert checks.threshold() == 0.85
    assert checks.name_score("Fixture Traders", "Fixtur Traders") >= 0.85
    assert checks.name_score("Fixture Traders", "Fixture Textile Mills") < 0.85
    monkeypatch.setenv("VERIFICATION_NAME_MATCH_THRESHOLD", "0.99")
    assert checks.name_score("Fixture Traders", "Fixtur Traders") < checks.threshold()


# ------------------------------------------------------------------ each check
def test_checks_start_not_run_and_pass_on_consistent_documents(biz, db):
    _, profile, upload, run = biz
    for t in ("registration", "tax", "cnic", "bank", "address", "income_tax"):
        upload(t)
    run()
    got = results(db, profile["id"])
    assert set(got) == set(checks.CHECKS)
    assert got["registration_secp"] == got["tax_status_fbr"] == got["warning_list"] == "not_checked"
    for code in ("cross_name", "cross_ntn", "cross_owner", "cross_address", "cross_account_title", "duplicate_cnic",
                 "duplicate_ntn", "duplicate_account", "duplicate_file"):
        assert got[code] == "pass", code
    for c in checks.current(db, profile["id"]).values():
        assert c.source and c.performed_at and c.performed_by is None


def test_account_title_is_not_applicable_without_a_bank_document(biz, db):
    _, profile, *_ = verified(biz)
    assert results(db, profile["id"])["cross_account_title"] == "not_applicable"


@pytest.mark.parametrize("doc_type,body,code", [
    ("income_tax", TEXT["income_tax"].replace("Synthetic Agritech Pvt Ltd", "Unrelated Mills"), "cross_name"),
    ("tax", TEXT["tax"].replace(NTN, "7654321-0"), "cross_ntn"),
    ("cnic", "Name: Somebody Else Entirely\nIdentity Number: 35202-1234567-1", "cross_owner"),
    ("address", "Electricity Bill\nAddress: 99 Harbour Street, Karachi\nDate 05-11-2026", "cross_address"),
    ("bank", "Example Bank Limited\nAccount Title: Unrelated Mills\nDate 01-11-2026", "cross_account_title"),
])
def test_cross_document_differences_are_flagged(biz, db, doc_type, body, code):
    _, profile, upload, run = biz
    upload("registration")
    upload(doc_type, body)
    run()
    assert results(db, profile["id"])[code] == "flag"
    assert db.get(m.BusinessProfile, profile["id"]).badge == "pending"


def test_duplicate_cnic_ntn_account_and_file_are_flagged_without_a_fraud_alert(biz, db):
    _, profile, upload, run = biz
    other, second = business_client("other@example.com", name="Second Fixture Co", registration_number="REG-0002",
                                    ntn_number=NTN, city="Lahore")
    upload("bank")
    upload("activity")
    run()
    for name in ("bank", "activity"):
        other.post("/api/documents", data={"doc_type": name},
                   files={"file": ("d.pdf", f"%PDF-1.4\n{TEXT[name]}".encode(), "application/pdf")})
    service.process_verification(db, second["id"])
    got = results(db, second["id"])
    assert got["duplicate_cnic"] == got["duplicate_ntn"] == got["duplicate_account"] == got["duplicate_file"] == "flag"
    alerts = [a.metric for a in db.scalars(select(m.FraudAlert)).all()]
    assert not any("check_" in a for a in alerts)
    stored = [d.digest for d in db.scalars(select(m.IdentifierDigest)).all()]
    assert stored and all(len(d) == 64 and "0012345678901234" not in d for d in stored)


@pytest.mark.parametrize("role", ["business name", "former name", "director"])
def test_warning_list_match_flags_holds_the_badge_and_leaves_the_score(biz, db, role):
    client, profile, *_ = verified(biz)
    score = db.get(m.BusinessProfile, profile["id"]).trust_score
    listed = "Synthetic Agritech (Private) Limited"
    if role != "business name":
        listed = "Old Fixture Ventures" if role == "former name" else "Fixture Director Person"
        key = "former_names" if role == "former name" else "directors"
        assert client.put("/api/verification/declarations", json={key: [listed]}).status_code == 200
    out = import_list(make_admin(), listed, "Completely Different Company")
    assert out["added"] == 2 and out["businesses_flagged"] == [profile["id"]]
    db.expire_all()
    b = db.get(m.BusinessProfile, profile["id"])
    assert (b.badge, b.trust_score) == ("pending", score)
    match = checks.current(db, b.id)["warning_list"].evidence["matches"][0]
    assert match["role"] == role and match["source_url"].startswith("https://example.org")
    review = client.get("/api/verification/review").json()
    assert "A name check needs review" in review["to_fix"][0]["message"] and listed not in str(review["to_fix"])


def test_similar_but_different_company_passes_and_reimport_is_idempotent(biz, db):
    _, profile, *_ = verified(biz)
    admin = make_admin()
    import_list(admin, "Synthetic Textile Mills")
    again = import_list(admin, "Synthetic Textile Mills")
    assert again["added"] == 0 and again["already_present"] == 1
    assert results(db, profile["id"])["warning_list"] == "pass"
    count = len(db.scalars(select(m.VerificationCheck)).all())
    service.process_verification(db, profile["id"])
    assert len(db.scalars(select(m.VerificationCheck)).all()) == count  # nothing changed, nothing added


@pytest.mark.parametrize("body", [b"name,url\nx,y", b"\xff\xfe\x00bad", CSV.format("").encode(),
                                  CSV.format("Fixture,List,ftp://x,2026-01-01\n").encode(),
                                  CSV.format("Fixture,List,https://x.org,01/02/2026\n").encode()])
def test_bad_warning_files_are_rejected(body):
    r = make_admin().post("/api/admin/warning-lists", files={"file": ("l.csv", body, "text/csv")})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_csv"


# ------------------------------------------------------------------ manual confirmations and labels
def test_manual_confirmation_needs_evidence_and_feeds_the_official_label(biz, db):
    client, profile, *_ = verified(biz)
    admin = make_admin()
    url = f"/api/admin/verifications/{profile['id']}/checks/registration_secp"
    assert admin.post(url, json={"status": "active"}).status_code == 422
    assert admin.post(url, json={"status": "active", "source_url": "https://www.secp.gov.pk/x"}).status_code == 422
    summary = client.get(f"/api/businesses/{profile['id']}/verification-summary").json()
    assert summary["documents_checked"]["met"] and summary["documents_checked"]["date"]
    assert summary["official_source"]["items"] == []
    r = admin.post(url, json={"status": "active", "source_url": "https://www.secp.gov.pk/x", "registration_number": "REG-0001"})
    assert r.status_code == 200 and r.json()["result"] == "pass" and r.json()["performed_by"]
    investor, _ = investor_client("inv@example.com")
    seen = investor.get(f"/api/businesses/{profile['id']}/verification-summary").json()
    assert [i["code"] for i in seen["official_source"]["items"]] == ["registration_secp"]
    assert "not a guarantee" in seen["disclaimer"]
    assert "35202" not in str(seen) and "REG-0001" not in str(seen) and "documents" not in seen


def test_confirmation_is_reopened_when_the_details_change(biz, db):
    client, profile, *_ = verified(biz)
    make_admin().post(f"/api/admin/verifications/{profile['id']}/checks/registration_secp",
                      json={"status": "active", "source_url": "https://www.secp.gov.pk/x", "registration_number": "REG-0001"})
    b = db.get(m.BusinessProfile, profile["id"])
    b.name = "Renamed Fixture Company"
    db.commit()
    service.process_verification(db, b.id)
    assert results(db, b.id)["registration_secp"] == "not_checked"


@pytest.mark.parametrize("status", ["inactive", "struck_off", "not_found"])
def test_bad_registry_result_flags_and_holds(biz, db, status):
    _, profile, *_ = verified(biz)
    make_admin().post(f"/api/admin/verifications/{profile['id']}/checks/registration_secp",
                      json={"status": status, "source_url": "https://www.secp.gov.pk/x", "registration_number": "REG-0001"})
    db.expire_all()
    assert db.get(m.BusinessProfile, profile["id"]).badge == "pending"


# ------------------------------------------------------------------ review workflow
def test_approval_needs_each_flag_overridden_with_a_reason(biz, db):
    _, profile, *_ = verified(biz)
    admin = make_admin()
    import_list(admin, "Synthetic Agritech")
    r = approve(admin, profile["id"])
    assert r.status_code == 409 and r.json()["error"]["code"] == "unresolved_flags"
    view = admin.get(f"/api/admin/verifications/{profile['id']}/checks").json()
    flag = next(c for c in view["checks"] if c["result"] == "flag")
    base = f"/api/admin/verifications/{profile['id']}/checks/{flag['id']}/override"
    assert admin.post(base, json={"reason": ""}).status_code == 422
    assert admin.post(base, json={"reason": "Different company with the same name"}).status_code == 200
    assert approve(admin, profile["id"]).json()["badge"] == "verified"
    service.process_verification(db, profile["id"])  # the override and the decision both stand
    db.expire_all()
    assert db.get(m.BusinessProfile, profile["id"]).badge == "verified"


def test_a_new_flag_after_approval_returns_the_business_to_review(biz, db):
    _, profile, *_ = verified(biz)
    admin = make_admin()
    assert approve(admin, profile["id"]).status_code == 200
    import_list(admin, "Synthetic Agritech")
    service.process_verification(db, profile["id"])
    db.expire_all()
    assert db.get(m.BusinessProfile, profile["id"]).badge == "pending"


def test_reason_codes_outcomes_and_internal_notes(biz, db):
    client, profile, *_ = verified(biz)
    admin = make_admin()
    assert approve(admin, profile["id"], reason_code="nonsense").status_code == 422
    r = admin.post(f"/api/admin/verifications/{profile['id']}/override",
                   json={"decision": "reject", "reason_code": "details_mismatch", "reason": "Names differ",
                         "internal_note": "SECRET-INTERNAL"})
    assert r.status_code == 200
    assert admin.post(f"/api/admin/verifications/{profile['id']}/complaint", json={"note": "Confirmed by investigation"}).status_code == 201
    mine = client.get("/api/verification/review").json()
    assert "SECRET-INTERNAL" not in str(mine) and "confirmed_fraud" not in str(mine) and "Names differ" in str(mine)
    outcomes = {d.outcome for d in db.scalars(select(m.VerificationDecision)).all()}
    assert outcomes == {"failed_verification", "confirmed_fraud"}


def test_one_appeal_with_new_evidence(biz, db):
    client, profile, upload, run = verified(biz)
    admin = make_admin()
    statement = {"statement": "The registration details were correct; a new document is attached."}
    assert client.post("/api/verification/appeal", json=statement).json()["error"]["code"] == "nothing_to_appeal"
    admin.post(f"/api/admin/verifications/{profile['id']}/override",
               json={"decision": "reject", "reason_code": "details_mismatch", "reason": "Names differ"})
    assert client.post("/api/verification/appeal", json=statement).json()["error"]["code"] == "new_evidence_required"
    upload("activity")
    assert client.post("/api/verification/appeal", json=statement).status_code == 201
    assert client.post("/api/verification/appeal", json=statement).json()["error"]["code"] == "already_appealed"
    r = admin.post(f"/api/admin/verifications/{profile['id']}/appeal", json={"status": "upheld", "response": "Still differs"})
    assert r.status_code == 200 and r.json()["status"] == "upheld"


def test_correction_keeps_both_values_and_updates_the_check(biz, db):
    _, profile, upload, run = biz
    upload("registration")
    tax = upload("tax", TEXT["tax"].replace(NTN, "7654321-0"))
    run()
    assert results(db, profile["id"])["cross_ntn"] == "flag"
    admin = make_admin()
    r = admin.post(f"/api/admin/documents/{tax}/corrections", json={"field": "ntn", "value": NTN})
    assert r.json() == {"field": "ntn", "original": "7654321-0", "corrected": NTN}
    assert results(db, profile["id"])["cross_ntn"] == "pass"
    assert admin.post(f"/api/admin/documents/{tax}/corrections", json={"field": "cnic", "value": "1"}).status_code == 422


# ------------------------------------------------------------------ files, concurrency, access, encryption
def test_missing_unreadable_and_unsupported_files(biz, db, monkeypatch):
    client, profile, upload, run = biz
    r = client.post("/api/documents", data={"doc_type": "tax"}, files={"file": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 415
    assert client.post("/api/documents", data={"doc_type": "tax"}, files={"file": ("e.pdf", b"", "application/pdf")}).status_code == 400
    upload("tax", "   ")
    status = run()
    assert doc(status, "tax")["verification_status"] == "resubmission_required"
    assert status["badge"] != "not_verified"  # unreadable is never a rejection
    assert results(db, profile["id"])["cross_name"] == "not_checked"


def test_a_newer_upload_discards_the_running_result(biz, db, monkeypatch):
    client, profile, upload, _ = biz
    upload("registration")
    real = service._process_document

    def replaced_meanwhile(session, document, profile_values):
        outcome = real(session, document, profile_values)
        upload("registration", TEXT["registration"] + "\nnewer copy")
        return outcome

    monkeypatch.setattr(service, "_process_document", replaced_meanwhile)
    assert service.process_verification(db, profile["id"]).get("superseded") is True
    db.expire_all()
    assert db.scalars(select(m.VerificationResult)).all() == []


def test_only_the_right_people_get_in(biz):
    client, profile, *_ = verified(biz)
    other, _ = business_client("other@example.com", name="Other Fixture", registration_number="REG-0003")
    investor, _ = investor_client("inv@example.com")
    admin_paths = [f"/api/admin/verifications/{profile['id']}/checks", "/api/admin/warning-lists"]
    for path in admin_paths:
        for user in (client, other, investor):
            assert user.get(path).status_code == 403
        assert anon_client().get(path).status_code == 401
    assert investor.get("/api/verification/review").status_code == 403
    assert other.get(f"/api/businesses/{profile['id']}/verification-summary").status_code == 403
    assert anon_client().get(f"/api/businesses/{profile['id']}/verification-summary").status_code == 401


def test_cnic_is_encrypted_at_rest_and_in_history_but_reads_normally(biz, db):
    client, profile, *_ = biz
    stored = db.execute(text("SELECT owner_cnic FROM business_profiles WHERE id = :i"), {"i": profile["id"]}).scalar()
    assert stored.startswith(crypto.PREFIX) and "35202" not in stored
    history = db.execute(text("SELECT snapshot FROM business_profile_versions")).scalar()
    assert "35202-1234567-1" not in str(history)
    assert client.get("/api/businesses/me").json()["owner_cnic"] == "35202-1234567-1"
    version = client.get("/api/businesses/me/versions").json()["items"][0]["id"]
    assert client.get(f"/api/businesses/me/versions/{version}").json()["snapshot"]["owner_cnic"] == "35202-1234567-1"
    evidence = make_admin().get(f"/api/admin/verifications/{profile['id']}").json()
    assert evidence["business"]["owner_cnic"] == "*****-*******-1"
    assert db.scalar(select(m.AuditLog).where(m.AuditLog.action == "admin.verification_viewed"))
