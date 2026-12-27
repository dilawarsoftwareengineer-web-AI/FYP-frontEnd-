"""Six-section document submission. OCR is replaced by the text inside each test file, so these tests
cover upload rules, comparison, statuses, review and access - not Tesseract itself."""
from __future__ import annotations

import pytest

from app.database import models as m
from app.verification import documents, service
from tests.core.conftest import *  # noqa: F401,F403
from tests.core.conftest import _fresh_db, business_client, db, make_admin  # noqa: F401
from app.verification import engine as ocr

NTN = "1234567-8"
TEXT = {
    "registration": "CERTIFICATE\nBusiness Name: Synthetic Agritech Pvt Ltd\nOwner Name: Test Owner\nRegistration No: REG-0001",
    "tax": f"Taxpayer Name: Synthetic Agritech Pvt Ltd\nNTN: {NTN}\nOwner Name: Test Owner\nCNIC: 35202-1234567-1",
    "cnic": "Name: Test Owner\nIdentity Number: 35202-1234567-1",
    "cnic_back": "35202-1234567-1",
    "income_tax": f"Taxpayer Name: Synthetic Agritech Pvt Ltd\nNTN: {NTN}\nTax Year: 2026\nDate 01-10-2026",
    "bank": "Example Bank Limited\nAccount Title: Synthetic Agritech Pvt Ltd\nAccount No: 0012 3456 7890 1234\nDate 01-11-2026",
    "address": "Electricity Bill\nCustomer Name: Synthetic Agritech\nAddress: 12 Canal Road, Gulberg, Lahore\nDate 05-11-2026",
    "activity": "INVOICE\nSynthetic Agritech Pvt Ltd\nSeed supply\nDate 02-12-2026",
}


@pytest.fixture(autouse=True)
def fake_ocr(monkeypatch):
    monkeypatch.setattr(ocr, "decode_to_images", lambda data, mime: [data])
    monkeypatch.setattr(ocr, "preprocess", lambda image: image)
    monkeypatch.setattr(ocr, "run_ocr", lambda images: (images[0].split(b"\n", 1)[1].decode(), 0.95, "tesseract"))


@pytest.fixture()
def biz(db):
    client, profile = business_client(city="Lahore", ntn_number=NTN, business_address="12 Canal Road, Gulberg")

    def upload(doc_type, text=None, name="doc.pdf"):
        r = client.post("/api/documents", data={"doc_type": doc_type},
                        files={"file": (name, f"%PDF-1.4\n{text if text is not None else TEXT[doc_type]}".encode(), "application/pdf")})
        assert r.status_code == 202, r.text
        return r.json()["document_id"]

    def run():
        service.process_verification(db, profile["id"])
        db.expire_all()
        return client.get("/api/verification/status").json()

    return client, profile, upload, run


def doc(status, doc_type):
    return next(i["document"] for s in status["sections"] for i in s["items"] if i["doc_type"] == doc_type)


def test_sections_list_six_requested_categories_plus_registration(biz):
    client, *_ = biz
    keys = [s["key"] for s in client.get("/api/verification/status").json()["sections"]]
    assert keys == ["ntn", "income_tax", "bank", "address", "activity", "cnic", "registration"]


def test_every_category_uploads_extracts_and_masks(biz):
    _, _, upload, run = biz
    for t in documents.ALL_DOC_TYPES:
        upload(t)
    s = run()
    for t in documents.ALL_DOC_TYPES:
        assert doc(s, t)["verification_status"] == "verified", (t, doc(s, t))
    assert doc(s, "tax")["extracted"]["ntn"] == NTN
    assert doc(s, "bank")["extracted"]["account"] == "************1234"
    assert doc(s, "cnic")["extracted"]["cnic"] == "*****-*******-1"
    assert "35202-1234567" not in str(s["sections"]) and "3456 7890" not in str(s["sections"])
    assert s["badge"] == "verified"


def test_supporting_documents_do_not_change_the_trust_score(biz):
    _, _, upload, run = biz
    for t in ocr.DOC_TYPES:
        upload(t)
    before = run()
    for t in documents.SUPPORTING_TYPES:
        upload(t)
    after = run()
    assert (after["trust_score"], after["badge"]) == (before["trust_score"], before["badge"])


def test_supporting_documents_alone_give_no_score(biz):
    _, _, upload, run = biz
    for t in ("bank", "address", "activity"):
        upload(t)
    s = run()
    assert s["trust_score"] is None and s["badge"] == "not_verified" and s["missing"] == ["registration", "tax", "cnic"]


@pytest.mark.parametrize("doc_type,text,code", [
    ("tax", TEXT["tax"].replace(NTN, "7654321-0"), "ntn_mismatch"),
    ("income_tax", TEXT["income_tax"].replace("Synthetic Agritech Pvt Ltd", "Zenith Motors"), "name_mismatch"),
    ("bank", TEXT["bank"].replace("Synthetic Agritech Pvt Ltd", "Zenith Motors"), "holder_mismatch"),
    ("address", TEXT["address"].replace("12 Canal Road, Gulberg, Lahore", "9 Harbour Street, Karachi"), "address_mismatch"),
])
def test_mismatches_are_flagged_and_hold_the_badge(biz, doc_type, text, code):
    _, _, upload, run = biz
    for t in ocr.DOC_TYPES:
        upload(t)
    upload(doc_type, text)
    s = run()
    assert code in [f["code"] for f in doc(s, doc_type)["findings"]]
    assert doc(s, doc_type)["verification_status"] == "under_review"
    assert s["badge"] == "pending" and s["under_review"]


def test_incomplete_and_unreadable_documents(biz):
    _, _, upload, run = biz
    upload("activity", "Some unrelated page")
    upload("bank", "")
    s = run()
    assert {"business_name_not_found", "date_missing"} <= {f["code"] for f in doc(s, "activity")["findings"]}
    assert doc(s, "bank")["verification_status"] == "resubmission_required"


def test_unsupported_formats_and_unknown_category(biz):
    client, *_ = biz
    r = client.post("/api/documents", data={"doc_type": "bank"}, files={"file": ("a.gif", b"GIF89a....", "image/gif")})
    assert r.status_code == 415
    r = client.post("/api/documents", data={"doc_type": "passport"}, files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 400


def test_preview_remove_and_privacy(biz):
    client, _, upload, run = biz
    scored, extra = upload("cnic"), upload("activity")
    flagged = upload("address", TEXT["address"].replace("12 Canal Road, Gulberg, Lahore", "9 Harbour Street, Karachi"))
    run()
    r = client.get(f"/api/documents/{extra}/file")
    assert r.status_code == 200 and r.content.startswith(b"%PDF") and r.headers["cache-control"] == "no-store"
    other, _ = business_client("other@example.com")
    assert other.get(f"/api/documents/{extra}/file").status_code == 404
    assert other.delete(f"/api/documents/{extra}").status_code == 404
    assert client.delete(f"/api/documents/{scored}").status_code == 409
    assert client.delete(f"/api/documents/{flagged}").status_code == 409  # evidence cannot be withdrawn
    assert client.delete(f"/api/documents/{extra}").status_code == 204
    s = client.get("/api/verification/status").json()
    assert doc(s, "activity") is None
    assert "removed" in [e["status"] for e in client.get("/api/verification/history").json()["items"]]


def test_admin_review_resubmission_and_history(biz, db):
    client, profile, upload, run = biz
    for t in ocr.DOC_TYPES:
        upload(t)
    tax = upload("income_tax")
    assert run()["badge"] == "verified"
    admin = make_admin()
    url = f"/api/admin/documents/{tax}/review"
    assert client.post(url, json={"decision": "approve", "reason_code": "documents_consistent", "reason": "looks right"}).status_code == 403
    r = admin.post(url, json={"decision": "resubmission", "reason_code": "unreadable", "reason": "page two is missing"})
    assert r.status_code == 200 and r.json()["badge"] == "verified"  # a supporting document does not move the badge
    s = client.get("/api/verification/status").json()
    assert doc(s, "income_tax")["verification_status"] == "resubmission_required"
    assert doc(s, "income_tax")["review_reason"] == "page two is missing"
    scored = doc(s, "tax")["document_id"]
    r = admin.post(f"/api/admin/documents/{scored}/review", json={"decision": "reject", "reason_code": "details_mismatch", "reason": "not the certificate"})
    assert r.json()["badge"] == "pending"
    upload("income_tax", name="again.pdf")
    assert doc(run(), "income_tax")["verification_status"] == "verified"
    statuses = [e["status"] for e in client.get("/api/verification/history").json()["items"]]
    assert {"uploaded", "processed", "resubmission_required", "rejected"} <= set(statuses)
    evidence = admin.get(f"/api/admin/verifications/{profile['id']}").json()
    assert any(d["review_status"] == "rejected" for d in evidence["documents"])


def test_details_validation_and_profile_update_keeps_them(biz, db):
    client, profile, *_ = biz
    assert client.put("/api/verification/details", json={"ntn_number": "12AB"}).status_code == 422
    r = client.put("/api/verification/details", json={"income_tax_exception": "Registered this year; no return due yet"})
    assert r.status_code == 200 and r.json()["ntn_number"] == NTN
    from tests.core.conftest import BUSINESS

    assert client.put("/api/businesses/me", json={**BUSINESS, "description": "changed"}).status_code == 200
    db.expire_all()
    b = db.get(m.BusinessProfile, profile["id"])
    assert b.ntn_number == NTN and b.business_address == "12 Canal Road, Gulberg"
