"""Sends every rule in field_rules.py through the real API.

A refused write must answer 400/409/422 (or 401/403/404 where the value itself names the target or the
credential) and leave every table unchanged apart from the audit log.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.ratelimit import limiter
from app.database import models as m
from app.database.session import Base, SessionLocal, engine
from app.main import app
from tests.core.conftest import (BUSINESS, INVESTOR, OUTBOX, PASSWORD, business_client, csrf, investor_client,
                                 make_admin, new_client)
from tests.fields.field_rules import FIELDS, OMIT

FINANCIAL = {"year": 2022, "revenue": "1000.00"}
CHAT_KEY = {"public_key": "B" * 90, "wrapped_key": "C" * 90, "wrap_iv": "D" * 16, "salt": "E" * 16, "iterations": 600_000}


def _verified_match():
    biz, profile = business_client("biz@example.com")
    inv, _ = investor_client("inv@example.com")
    s = SessionLocal()
    s.get(m.BusinessProfile, profile["id"]).badge = "verified"
    s.commit()
    s.close()
    return biz, inv, profile["id"]


# schema -> (builder returning (client, method, url, valid body), statuses that also count as a refusal)
def _register():
    return new_client(), "post", "/api/auth/register", {"email": "new@example.com", "password": PASSWORD, "role": "business"}


def _login():
    business_client("login@example.com")
    return new_client(), "post", "/api/auth/login", {"email": "login@example.com", "password": PASSWORD}


def _forgot():
    return new_client(), "post", "/api/auth/forgot-password", {"email": "nobody@example.com"}


def _reset():
    return new_client(), "post", "/api/auth/reset-password", {"token": "x" * 43, "new_password": "An0therPassw0rd"}


def _change():
    biz, _ = business_client()
    return biz, "post", "/api/auth/change-password", {"current_password": PASSWORD, "new_password": "An0therPassw0rd"}


def _profile():
    biz, _ = business_client()
    return biz, "put", "/api/businesses/me", dict(BUSINESS, name="Synthetic Agritech Two")


def _financial():
    biz, _ = business_client()
    return biz, "post", "/api/businesses/me/financials", dict(FINANCIAL)


def _investor():
    inv, _ = investor_client()
    return inv, "put", "/api/investors/me", dict(INVESTOR, display_name="Synthetic Capital Two")


def _portfolio():
    inv, _ = investor_client()
    return inv, "post", "/api/investors/me/portfolio", {"company": "Synthetic Holding"}


def _registration():
    biz, _ = business_client()
    return biz, "patch", "/api/businesses/me/registration", {"legal_form": "private_limited", "legal_name": "Synthetic Agritech"}


def _details():
    biz, _ = business_client()
    return biz, "put", "/api/verification/details", {"ntn_number": "1234567-8"}


def _declarations():
    biz, _ = business_client()
    return biz, "put", "/api/verification/declarations", {"former_names": ["Earlier Name"]}


def _ask():
    biz, _ = business_client()
    return biz, "post", "/api/assistant/ask", {"question": "What is my current verification status?"}


def _review():
    biz, inv, bid = _verified_match()
    inv.get(f"/api/businesses/{bid}")          # a recorded view, so the investor has interacted
    inv.post("/api/introductions", json={"business_id": bid})
    s = SessionLocal()
    intro = s.scalar(select(m.Introduction))
    s.close()
    assert biz.post(f"/api/introductions/{intro.id}/respond", json={"decision": "accept"}).status_code == 200
    return inv, "post", f"/api/businesses/{bid}/reviews", {"stars": 4}


def _report():
    biz, inv, bid = _verified_match()
    return inv, "post", "/api/reports", {"target_type": "business", "target_id": bid, "reason": "Fixture report reason"}


def _review_report():
    client, method, url, body = _review()
    r = client.post(url, json={"stars": 4, "text": "A written fixture review"})
    assert r.status_code == 201, r.text
    admin = make_admin()
    s = SessionLocal()
    rating = s.scalar(select(m.Review))
    s.close()
    s = SessionLocal()
    rating = s.scalar(select(m.Review))
    s.close()
    r = admin.patch(f"/api/admin/moderation/{rating.id}", json={"action": "approve", "reason": "Fixture approval"})
    assert r.status_code == 200, r.text
    s = SessionLocal()
    review_id = s.scalar(select(m.Review)).id
    owner = s.scalar(select(m.User).where(m.User.email == "biz@example.com")).email
    s.close()
    reporter = new_client()
    assert reporter.post("/api/auth/login", json={"email": owner, "password": PASSWORD}).status_code == 200
    csrf(reporter)
    return reporter, "post", f"/api/reviews/{review_id}/report", {"reason": "Fixture report reason"}


def _feedback():
    biz, inv, bid = _verified_match()
    return inv, "put", f"/api/recommendations/{bid}/feedback", {"status": "saved"}


def _preferences():
    biz, _ = business_client()
    return biz, "put", "/api/notifications/preferences", {"disabled_types": ["message"]}


def _introduction():
    biz, inv, bid = _verified_match()
    return inv, "post", "/api/introductions", {"business_id": bid}


def _confirm():
    biz, _ = business_client()
    return biz, "post", "/api/account/documents/purge", {"password": PASSWORD}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _appeal():
    biz, profile = business_client()
    s = SessionLocal()
    bp = s.get(m.BusinessProfile, profile["id"])
    bp.badge = "not_verified"
    s.add(m.VerificationDecision(business_id=bp.id, decision="reject", actor_id=None, note="Fixture rejection",
                                 reason_code="details_mismatch", outcome="failed_verification"))
    s.commit()
    # An appeal needs evidence uploaded after the rejection.
    s.add(m.VerificationDocument(business_id=bp.id, doc_type="registration", original_filename="new.pdf", size_bytes=1,
                                 storage_key="fixture-key", content_type="application/pdf", sha256="0" * 64,
                                 uploaded_at=utcnow() + timedelta(minutes=1)))
    s.commit()
    s.close()
    return biz, "post", "/api/verification/appeal", {"statement": "These fixture documents are correct."}


def _exemption():
    biz, _ = business_client()
    return biz, "post", "/api/businesses/me/return-exemption", {"basis": "Incorporated this year, no return period yet."}


def _chat_key():
    biz, _ = business_client()
    return biz, "put", "/api/chat-keys/me", dict(CHAT_KEY)


BUILDERS = {
    "RegisterIn": _register, "LoginIn": _login, "ForgotIn": _forgot, "ResetIn": _reset,
    "ChangePasswordIn": _change, "BusinessProfileIn": _profile, "FinancialCreateIn": _financial,
    "InvestorProfileIn": _investor, "PortfolioIn": _portfolio, "RegistrationIn": _registration,
    "VerificationDetailsIn": _details, "DeclarationsIn": _declarations, "AskIn": _ask, "ReviewIn": _review,
    "ReportIn": _report, "ReviewReportIn": _review_report, "FeedbackIn": _feedback,
    "PreferencesIn": _preferences, "IntroductionIn": _introduction, "ConfirmIn": _confirm,
    "AppealIn": _appeal, "ExemptionIn": _exemption, "ChatKeyIn": _chat_key,
}
# Credential and target values are refused as authentication, permission or not-found rather than 422.
EXTRA_REFUSALS = {"LoginIn": {401}, "ChangePasswordIn": {400}, "ConfirmIn": {400, 401, 403},
                  "ReportIn": {404}, "IntroductionIn": {404}}
IGNORED_TABLES = {"audit_logs", "analytics_events", "app_logs"}


def snapshot() -> dict[str, str]:
    with engine.connect() as conn:
        return {t.name: hashlib.sha256(repr(sorted(map(repr, conn.execute(t.select()).all()))).encode()).hexdigest()
                for t in Base.metadata.sorted_tables if t.name not in IGNORED_TABLES}


_WORLD: list = [None, None]   # [key, what the builder returned]


@pytest.fixture(autouse=True)
def preview(monkeypatch):
    """The registration and exemption forms belong to the TS-2 preview, which is off by default."""
    monkeypatch.setattr(settings, "trust_policy_ts2", "preview")


def fresh_db() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
    OUTBOX.clear()
    _WORLD[0] = None


def shared_world(key: str, builder):
    """One setup serves every refused case of a schema, because a refusal must not change anything.
    A case that is wrongly accepted drops the cache, so later cases are not affected by it."""
    if _WORLD[0] != key:
        fresh_db()
        _WORLD[1] = builder()
        _WORLD[0] = key
    limiter.reset()
    return _WORLD[1]


def refuse(world, body, allowed: set[int]) -> None:
    client, method, url, _ = world
    before = snapshot()
    r = client.request(method.upper(), url, json=body)
    changed = snapshot() != before
    if r.status_code not in allowed or changed:
        _WORLD[0] = None
    assert r.status_code in allowed, f"{r.status_code} {r.text[:300]}"
    assert not changed, "a refused request changed stored data"


def mutate(body: dict, field: str, value):
    out = dict(body)
    if value is OMIT:
        out.pop(field, None)
    else:
        out[field] = value
    return out


def label(value) -> str:
    text = "omitted" if value is OMIT else repr(value)
    return text if len(text) <= 28 else f"{text[:20]}..len{len(value) if hasattr(value, '__len__') else ''}"


def cases(kind: str) -> list:
    return list(_cases(kind))


def _cases(kind: str):
    for schema, fields in FIELDS.items():
        for field, rule in fields.items():
            for i, value in enumerate(rule[kind]):
                yield pytest.param(schema, field, value, id=f"{schema}.{field}-{kind}{i}-{label(value)}")


@pytest.mark.parametrize("schema,field,value", cases("bad"))
def test_invalid_value_is_refused_and_changes_nothing(schema, field, value):
    world = shared_world(schema, BUILDERS[schema])
    refuse(world, mutate(world[3], field, value), {400, 409, 422} | EXTRA_REFUSALS.get(schema, set()))


@pytest.mark.parametrize("schema,field,value", cases("ok"))
def test_valid_boundary_is_accepted(schema, field, value):
    fresh_db()
    client, method, url, body = BUILDERS[schema]()
    limiter.reset()
    body = mutate(body, field, value)
    if schema == "InvestorProfileIn" and field == "ticket_max":
        body["ticket_min"] = "0"
    if schema == "InvestorProfileIn" and field == "ticket_min":
        body["ticket_max"] = "10000000"
    r = client.request(method.upper(), url, json=body)
    assert 200 <= r.status_code < 300, f"{r.status_code} {r.text[:300]}"


@pytest.mark.parametrize("schema", sorted(BUILDERS))
def test_the_unmodified_request_succeeds(schema):
    """Guards the table itself: a case only means something if the base request is valid."""
    if schema in ("ResetIn",):
        pytest.skip("needs a mailed token; the valid path is covered in tests/core/test_auth.py")
    fresh_db()
    client, method, url, body = BUILDERS[schema]()
    r = client.request(method.upper(), url, json=body)
    assert 200 <= r.status_code < 300, f"{r.status_code} {r.text[:300]}"


# Request fields covered by dedicated tests elsewhere, with the file that covers them.
ELSEWHERE = {
    "FinancialIn": "same fields as FinancialCreateIn (PUT by year)",
    "OverrideIn": "test_admin_field_rules.py", "DocumentReviewIn": "test_admin_field_rules.py",
    "ReuploadIn": "test_admin_field_rules.py", "ModerationIn": "test_admin_field_rules.py",
    "AlertUpdateIn": "test_admin_field_rules.py", "UserUpdateIn": "test_admin_field_rules.py",
    "BatchOverrideIn": "test_admin_field_rules.py", "BatchUserIn": "test_admin_field_rules.py",
    "BatchAlertIn": "test_admin_field_rules.py", "BatchModerationIn": "test_admin_field_rules.py",
    "ReportActionIn": "test_admin_field_rules.py", "ReviewReportActionIn": "test_admin_field_rules.py",
    "ReasonIn": "test_admin_field_rules.py", "CorrectionIn": "test_admin_field_rules.py",
    "AppealDecisionIn": "test_admin_field_rules.py", "ComplaintIn": "test_admin_field_rules.py",
    "ManualCheckIn": "test_admin_field_rules.py", "CheckIn": "test_admin_field_rules.py",
    "ExemptionDecisionIn": "test_admin_field_rules.py", "ActivateIn": "test_admin_field_rules.py",
    "ConversationIn": "test_admin_field_rules.py", "IntroductionDecision": "test_admin_field_rules.py",
    "MessageIn": "test_admin_field_rules.py", "Envelope": "test_admin_field_rules.py",
}


def request_schemas() -> dict[str, list[str]]:
    spec = app.openapi()
    found: dict[str, list[str]] = {}

    def add(ref: str):
        name = ref.split("/")[-1]
        if name in found or name.startswith("Body_"):
            return
        props = spec["components"]["schemas"][name].get("properties", {})
        found[name] = list(props)
        for p in props.values():
            if "$ref" in p:
                add(p["$ref"])

    for ops in spec["paths"].values():
        for op in ops.values():
            for content in op.get("requestBody", {}).get("content", {}).values():
                if "$ref" in content.get("schema", {}):
                    add(content["schema"]["$ref"])
    return found


def test_every_request_field_has_a_rule():
    from tests.fields.test_admin_field_rules import ADMIN_FIELDS
    missing = []
    for schema, props in request_schemas().items():
        table = FIELDS.get(schema) or ADMIN_FIELDS.get(schema)
        if schema == "FinancialIn":
            table = FIELDS["FinancialCreateIn"]
        missing += [f"{schema}.{p}" for p in props if not table or p not in table]
    assert not missing, f"request fields without a validation rule: {missing}"


@pytest.fixture(autouse=True)
def stub_model(monkeypatch):
    """No assistant model is configured in tests; these tests are about what the API accepts."""
    from app.assistant import answer as answering
    monkeypatch.setattr(answering, "answer", lambda *a, **k: {"text": "stub", "source": "model", "notice": None, "failure": None})


def test_report_an_investor():
    """F-ReportIn.target_type=investor: the boundary value needs a business reporter."""
    fresh_db()
    biz, inv, bid = _verified_match()
    investor_id = inv.get("/api/investors/me").json()["id"]
    res = biz.post("/api/reports", json={"target_type": "investor", "target_id": investor_id, "reason": "Investor profile looks misleading"},
                   headers=csrf(biz))
    assert res.status_code < 300, res.text
