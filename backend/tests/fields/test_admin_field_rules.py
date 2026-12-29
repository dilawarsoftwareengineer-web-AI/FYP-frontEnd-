"""The same checks as test_field_rules.py for reviewer decisions, moderation and chat requests.

Every decision needs a written reason (SRS BR-11/BR-12, spec section 5.3): trimmed, 5..2000 characters.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.core.config import settings
from app.database import models as m
from app.database.session import SessionLocal
from app.engagement.models import ReviewReport
from app.reviews.models import ProfileReport
from app.trust.models import AtlSnapshot, ReturnExemption
from tests.core.conftest import PASSWORD, business_client, investor_client, make_admin, new_client
from tests.fields.field_rules import NUL, OMIT, TOMORROW, enum, optional_text, required_text, s
from tests.fields.test_field_rules import fresh_db, label, mutate, refuse, shared_world

REASON = "Fixture reason text"
reason_rule = required_text(5, 2000)
note_rule = optional_text(2000)
code_rule = {"bad": [OMIT, None, "", "not_a_code", s(41)], "ok": []}
ids_rule = {"bad": [OMIT, None, [], ["x"], 1, list(range(1, 102))], "ok": []}
bool_rule = {"bad": [OMIT, None, "maybe", 5], "ok": []}

ADMIN_FIELDS: dict[str, dict[str, dict]] = {
    "OverrideIn": {"reason": reason_rule, "decision": enum("approve", "reject"), "reason_code": code_rule,
                   "internal_note": note_rule, "document_set": {"bad": [s(65), 5], "ok": []},
                   "seen_decision": {"bad": [-1, "abc", 1.5], "ok": []}},
    "DocumentReviewIn": {"reason": reason_rule, "decision": enum("approve", "reject", "resubmission"),
                         "reason_code": code_rule, "internal_note": note_rule},
    "ReuploadIn": {"reason": reason_rule, "reason_code": code_rule, "internal_note": note_rule},
    "EscalateIn": {"reason": reason_rule, "reason_code": code_rule, "internal_note": note_rule},
    "ModerationIn": {"reason": reason_rule, "action": enum("approve", "reject", "remove")},
    "AlertUpdateIn": {"reason": reason_rule, "status": enum("dismissed", "confirmed")},
    "UserUpdateIn": {"reason": reason_rule, "is_active": bool_rule},
    "BatchOverrideIn": {"reason": reason_rule, "ids": ids_rule, "decision": enum("approve", "reject"), "reason_code": code_rule},
    "BatchUserIn": {"reason": reason_rule, "ids": ids_rule, "is_active": bool_rule},
    "BatchAlertIn": {"reason": reason_rule, "ids": ids_rule, "status": enum("dismissed", "confirmed")},
    "BatchModerationIn": {"reason": reason_rule, "ids": ids_rule, "action": enum("approve", "reject", "remove")},
    "ReportActionIn": {"reason": reason_rule, "action": enum("uphold", "dismiss")},
    "ReviewReportActionIn": {"reason": reason_rule, "action": enum("uphold", "dismiss")},
    "ReasonIn": {"reason": reason_rule},
    "ComplaintIn": {"note": required_text(10, 2000)},
    "AppealDecisionIn": {"status": enum("granted", "upheld"), "response": required_text(5, 2000)},
    "CorrectionIn": {"field": {"bad": [OMIT, None, "", "badge", s(33)], "ok": []}, "value": required_text(1, 300)},
    "ManualCheckIn": {"status": {"bad": [OMIT, None, "", "nope", s(21)], "ok": []},
                      "source_url": {"bad": [s(301), NUL, "javascript:alert(1)"], "ok": []},
                      "registration_number": optional_text(64), "list_date": {"bad": ["abc", "2026-02-30", TOMORROW], "ok": []},
                      "note": optional_text(1000)},
    "CheckIn": {"kind": enum("secp_incorporation", "fbr_identity", "income_tax_atl", "return_acknowledgment"),
                "revision": {"bad": [OMIT, None, "", "abc", "0" * 64, "0" * 65], "ok": []},
                "outcome": enum("confirmed", "mismatch", "ambiguous", "not_found", "unavailable", "requested", "inactive"),
                "reason": required_text(5, 2000), "evidence_reference": optional_text(200),
                # both default to False: an unavailable source has nothing to match
                "identifier_matches": {"bad": [None, "maybe", 5], "ok": []}, "name_matches": {"bad": [None, "maybe", 5], "ok": []},
                "observed_at": {"bad": [OMIT, None, "abc", "2026-02-30", TOMORROW], "ok": []}},
    "ExemptionDecisionIn": {"decision": enum("approved", "rejected"), "reason": required_text(5, 1000),
                            "next_check": {"bad": ["abc", "2026-02-30", "2000-01-01"], "ok": []}},
    "ActivateIn": {"provenance_review": required_text(10, 2000), "allow_regression": {"bad": [None, "maybe", 5], "ok": [OMIT]}},
    "ConversationIn": {"counterpart_id": {"bad": [OMIT, None, "abc", 0, -1, 999999], "ok": []}},
    "IntroductionDecision": {"decision": enum("accept", "decline")},
    "MessageIn": {"e2e": {"bad": [OMIT, None, "text", {}], "ok": []},
                  "client_msg_id": {"bad": [s(65), 5, NUL], "ok": []}},
    "Envelope": {"ciphertext": {"bad": [OMIT, None, "", s(21401), "not base64!"], "ok": []},
                 "iv": {"bad": [OMIT, None, "", s(25), "not base64!"], "ok": []},
                 "sender_key": {"bad": [OMIT, None, "", s(201), "not base64!"], "ok": []},
                 "recipient_key": {"bad": [OMIT, None, "", s(201), "not base64!"], "ok": []}},
}
# ModerationIn/BatchModerationIn take "remove" as an action on an already published review.


def _add(*rows):
    session = SessionLocal()
    session.add_all(rows)
    session.commit()
    ids = [r.id if hasattr(r, "id") else None for r in rows]
    session.close()
    return ids


def world():
    biz, profile = business_client("biz@example.com")
    inv, investor = investor_client("inv@example.com")
    admin = make_admin()
    session = SessionLocal()
    session.get(m.BusinessProfile, profile["id"]).badge = "verified"
    inv_user = session.query(m.User).filter_by(email="inv@example.com").one().id
    biz_user = session.query(m.User).filter_by(email="biz@example.com").one().id
    session.commit()
    session.close()
    return {"biz": biz, "inv": inv, "admin": admin, "bid": profile["id"], "investor_id": investor["id"],
            "inv_user": inv_user, "biz_user": biz_user}


def _fake_ocr(monkeypatch):
    from app.verification import engine as ocr
    monkeypatch.setattr(ocr, "decode_to_images", lambda data, mime: [data])
    monkeypatch.setattr(ocr, "preprocess", lambda image: image)
    monkeypatch.setattr(ocr, "run_ocr", lambda images: ("Business Name: Synthetic Agritech Pvt Ltd", 0.95, "tesseract"))


def _document(w, monkeypatch):
    _fake_ocr(monkeypatch)
    r = w["biz"].post("/api/documents", data={"doc_type": "registration"},
                      files={"file": ("doc.pdf", b"%PDF-1.4\nfixture", "application/pdf")})
    assert r.status_code == 202, r.text
    return r.json()["document_id"]


def _rating(w, status="pending"):
    ids = _add(m.Rating(business_id=w["bid"], investor_id=w["investor_id"], stars=4))
    return _add(m.Review(rating_id=ids[0], business_id=w["bid"], investor_id=w["investor_id"],
                         stars=4, text="A written fixture review", status=status))[0]


TS2 = ("CheckIn", "ExemptionDecisionIn")


def build(schema: str, monkeypatch):
    """-> (client, method, url, a valid body)."""
    if schema in TS2:
        monkeypatch.setattr(settings, "trust_policy_ts2", "preview")
    w = world()
    admin, bid = w["admin"], w["bid"]
    reasoned = {"reason": REASON}
    if schema == "OverrideIn":
        return admin, "post", f"/api/admin/verifications/{bid}/override", {**reasoned, "decision": "reject", "reason_code": "details_mismatch"}
    if schema == "EscalateIn":
        return admin, "post", f"/api/admin/verifications/{bid}/escalate", {**reasoned, "reason_code": "second_opinion"}
    if schema in ("DocumentReviewIn", "ReuploadIn", "CorrectionIn"):
        doc = _document(w, monkeypatch)
        if schema == "DocumentReviewIn":
            return admin, "post", f"/api/admin/documents/{doc}/review", {**reasoned, "decision": "reject", "reason_code": "details_mismatch"}
        if schema == "ReuploadIn":
            return admin, "post", f"/api/admin/verifications/{bid}/documents/{doc}/request-reupload", {**reasoned, "reason_code": "unreadable"}
        return admin, "post", f"/api/admin/documents/{doc}/corrections", {"field": "name", "value": "Synthetic Agritech"}
    if schema in ("ModerationIn", "BatchModerationIn"):
        review = _rating(w)
        if schema == "ModerationIn":
            return admin, "patch", f"/api/admin/moderation/{review}", {**reasoned, "action": "approve"}
        return admin, "post", "/api/admin/moderation/batch", {**reasoned, "action": "approve", "ids": [review]}
    if schema in ("AlertUpdateIn", "BatchAlertIn"):
        alert = _add(m.FraudAlert(business_id=bid, metric="revenue"))[0]
        if schema == "AlertUpdateIn":
            return admin, "patch", f"/api/admin/alerts/{alert}", {**reasoned, "status": "dismissed"}
        return admin, "post", "/api/admin/alerts/batch", {**reasoned, "status": "dismissed", "ids": [alert]}
    if schema == "UserUpdateIn":
        return admin, "patch", f"/api/admin/users/{w['inv_user']}", {**reasoned, "is_active": False}
    if schema == "BatchUserIn":
        return admin, "post", "/api/admin/users/batch", {**reasoned, "is_active": False, "ids": [w["inv_user"]]}
    if schema == "BatchOverrideIn":
        return admin, "post", "/api/admin/verifications/batch-override", {**reasoned, "decision": "reject", "reason_code": "details_mismatch", "ids": [bid]}
    if schema == "ReportActionIn":
        report = _add(ProfileReport(reporter_id=w["inv_user"], target_type="business", target_id=bid, reason="Fixture report reason"))[0]
        return admin, "patch", f"/api/admin/reports/{report}", {**reasoned, "action": "dismiss"}
    if schema == "ReviewReportActionIn":
        review = _rating(w, "approved")
        report = _add(ReviewReport(review_id=review, reporter_id=w["biz_user"], reason="Fixture report reason"))[0]
        return admin, "patch", f"/api/admin/review-reports/{report}", {**reasoned, "action": "dismiss"}
    if schema == "ReasonIn":
        flag = _add(m.VerificationCheck(business_id=bid, code="warning_list", result="flag", source="fixture", subject_key="fixture"))[0]
        return admin, "post", f"/api/admin/verifications/{bid}/checks/{flag}/override", dict(reasoned)
    if schema == "ComplaintIn":
        return admin, "post", f"/api/admin/verifications/{bid}/complaint", {"note": "A fixture complaint note"}
    if schema == "AppealDecisionIn":
        _add(m.VerificationAppeal(business_id=bid, statement="Fixture appeal statement text", status="open"))
        return admin, "post", f"/api/admin/verifications/{bid}/appeal", {"status": "upheld", "response": "Fixture response"}
    if schema == "ManualCheckIn":
        return admin, "post", f"/api/admin/verifications/{bid}/checks/registration_secp", {
            "status": "active", "source_url": "https://eservices.secp.gov.pk/", "registration_number": "REG-0001"}
    if schema == "CheckIn":
        view = admin.get(f"/api/admin/official-checks/{bid}").json()
        revision = next(c["revision"] for c in view["checks"] if c["kind"] == "fbr_identity")
        return admin, "post", f"/api/admin/official-checks/{bid}", {
            "kind": "fbr_identity", "revision": revision, "outcome": "unavailable", "reason": REASON,
            "observed_at": date.today().isoformat()}
    if schema == "ExemptionDecisionIn":
        _add(ReturnExemption(business_id=bid, basis="Incorporated this year, no return period yet.", status="requested"))
        return admin, "post", f"/api/admin/official-checks/{bid}/exemption/decision", {"decision": "rejected", "reason": REASON}
    if schema == "ActivateIn":
        _add(AtlSnapshot(release_date=date.today(), sha256="0" * 64, parser_version="fixture", row_count=1,
                         acquisition_note="Synthetic fixture release", summary={}, imported_at=m.utcnow()))
        return admin, "post", "/api/admin/atl/1/activate", {"provenance_review": REASON}
    if schema == "ConversationIn":
        _add(m.Introduction(investor_id=w["investor_id"], business_id=bid, status="accepted"))
        return w["inv"], "post", "/api/conversations", {"counterpart_id": w["biz_user"]}
    if schema == "IntroductionDecision":
        intro = _add(m.Introduction(investor_id=w["investor_id"], business_id=bid, status="pending"))[0]
        return w["biz"], "post", f"/api/introductions/{intro}/respond", {"decision": "accept"}
    if schema in ("MessageIn", "Envelope"):
        _add(m.Introduction(investor_id=w["investor_id"], business_id=bid, status="accepted"))
        for client, fill in ((w["inv"], "B"), (w["biz"], "C")):
            r = client.put("/api/chat-keys/me", json={"public_key": fill * 90, "wrapped_key": fill * 90, "wrap_iv": "D" * 16,
                                                      "salt": "E" * 16, "iterations": 600_000})
            assert r.status_code == 200, r.text
        conv = w["inv"].post("/api/conversations", json={"counterpart_id": w["biz_user"]}).json()["conv_id"]
        envelope = {"ciphertext": "A" * 44, "iv": "D" * 16, "sender_key": "B" * 90, "recipient_key": "C" * 90}
        return w["inv"], "post", f"/api/conversations/{conv}/messages", {"e2e": envelope, "client_msg_id": "fixture-1"}
    raise KeyError(schema)


def cases() -> list:
    return [pytest.param(schema, field, value, id=f"{schema}.{field}-bad{i}-{label(value)}")
            for schema, fields in ADMIN_FIELDS.items() for field, rule in fields.items()
            for i, value in enumerate(rule["bad"])]


@pytest.mark.parametrize("schema,field,value", cases())
def test_invalid_value_is_refused_and_changes_nothing(schema, field, value, monkeypatch):
    base = "MessageIn" if schema == "Envelope" else schema
    if base in ("DocumentReviewIn", "ReuploadIn", "CorrectionIn"):
        _fake_ocr(monkeypatch)
    if base in TS2:
        monkeypatch.setattr(settings, "trust_policy_ts2", "preview")
    world = shared_world("admin:" + base, lambda: build(base, monkeypatch))
    body = world[3]
    body = {**body, "e2e": mutate(body["e2e"], field, value)} if schema == "Envelope" else mutate(body, field, value)
    allowed = {400, 409, 422}
    if field == "counterpart_id":
        allowed |= {403, 404}
    refuse(world, body, allowed)


@pytest.mark.parametrize("schema", sorted(k for k in ADMIN_FIELDS if k != "Envelope"))
def test_the_unmodified_request_succeeds(schema, monkeypatch):
    fresh_db()
    client, method, url, body = build(schema, monkeypatch)
    r = client.request(method.upper(), url, json=body)
    assert 200 <= r.status_code < 300, f"{r.status_code} {r.text[:400]}"


def _companions(base: str, field: str, value, body: dict, world) -> dict:
    """Other values an accepted choice requires (a matching reason code, a next-check date and so on)."""
    codes = {"approve": "documents_consistent", "reject": "details_mismatch", "resubmission": "unreadable"}
    if field == "decision" and "reason_code" in body:
        return {"reason_code": codes[value]}
    if base == "ExemptionDecisionIn" and value == "approved":
        return {"next_check": TOMORROW}
    if base == "ManualCheckIn" and field == "registration_number" and value in (OMIT, None, ""):
        return {"status": "not_found"}   # a registration SECP does not show has no number to record
    if base == "CheckIn":
        extra = {}
        if field == "kind":
            view = world[0].get(world[2]).json()
            extra["revision"] = next(c["revision"] for c in view["checks"] if c["kind"] == value)
        if value == "confirmed":
            extra.update(identifier_matches=True, name_matches=True, evidence_reference="Portal screen reference 1")
        return extra
    return {}


def accepted_cases() -> list:
    return [pytest.param(schema, field, value, id=f"{schema}.{field}-ok{i}-{label(value)}")
            for schema, fields in ADMIN_FIELDS.items() for field, rule in fields.items()
            for i, value in enumerate(rule["ok"])]


@pytest.mark.parametrize("schema,field,value", accepted_cases())
def test_boundary_and_valid_values_are_accepted(schema, field, value, monkeypatch):
    fresh_db()
    world = build(schema, monkeypatch)
    client, method, url, body = world
    if schema == "CheckIn" and value == "confirmed":   # confirming needs the details the business entered
        owner = new_client()
        assert owner.post("/api/auth/login", json={"email": "biz@example.com", "password": PASSWORD}).status_code == 200
        owner.headers[settings.csrf_header_name] = owner.cookies.get(settings.csrf_cookie_name) or ""
        r = owner.patch("/api/businesses/me/registration", json={"legal_form": "private_limited", "taxpayer_type": "company",
                                                               "legal_name": "Synthetic Agritech", "ntn_number": "1234567-8"})
        assert r.status_code == 200, r.text
        view = client.get(url).json()
        body = {**body, "revision": next(c["revision"] for c in view["checks"] if c["kind"] == "fbr_identity")}
    body = mutate(body, field, value)
    body = {**body, **_companions(schema, field, value, body, world)}
    r = client.request(method.upper(), url, json=body)
    assert 200 <= r.status_code < 300, f"{r.status_code} {r.text[:400]}"
