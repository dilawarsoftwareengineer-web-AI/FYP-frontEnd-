"""Every URL parameter and every upload-form field, through the real API.

The list of parameters comes from the running application, so a new one is picked up without editing this file.
A malformed value must be refused (or ignored for free text) and must never cause a server error.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.ratelimit import limiter
from app.database import models as m
from app.database.session import SessionLocal
from app.main import app
from tests.intelligence.test_v3_assessment import pdf_bytes
from tests.core.conftest import business_client, investor_client, make_admin
from tests.fields.test_field_rules import fresh_db, shared_world, snapshot


def _world():
    biz, profile = business_client("biz@example.com")
    inv, _ = investor_client("inv@example.com")
    admin = make_admin()
    s = SessionLocal()
    s.get(m.BusinessProfile, profile["id"]).badge = "verified"
    s.commit()
    s.close()

    def quiet(c):
        return TestClient(app, raise_server_exceptions=False, cookies=c.cookies, headers=c.headers)

    return {"biz": quiet(biz), "inv": quiet(inv), "admin": quiet(admin), "bid": profile["id"]}


def _parameters():
    for path, operations in app.openapi()["paths"].items():
        for method, op in operations.items():
            for p in op.get("parameters", []):
                if p["in"] == "query":
                    schema = p["schema"]
                    options = schema.get("anyOf", [schema])
                    types = {o.get("type") for o in options} - {"null"}
                    limits = {k: v for o in options for k, v in o.items()}
                    yield method, path, p["name"], types, limits


def _bad_values(types: set, limits: dict) -> list:
    bad: list = []
    if types & {"integer", "number"}:
        bad += ["abc", "NaN"]
        if "integer" in types:
            bad.append("1.5")
        if "minimum" in limits:
            bad.append(str(limits["minimum"] - 1))
        if "maximum" in limits:
            bad.append(str(limits["maximum"] + 1))
    elif "boolean" in types:
        bad += ["maybe"]
    elif "enum" in limits or "const" in limits or "pattern" in limits:
        bad += ["nope"]
    if "maxLength" in limits:
        bad.append("a" * (limits["maxLength"] + 1))
    return bad


def _url(path: str, bid: int) -> str:
    out = path.replace("{business_id}", str(bid)).replace("{chart_type}", "revenue").replace("{conv_id}", "999999")
    return out


def _actor(path: str) -> str:
    if path.startswith("/api/admin"):
        return "admin"
    if path.startswith("/api/businesses/me") or path == "/api/conversations/{conv_id}/messages":
        return "biz"
    return "inv"


BAD = [pytest.param(method, path, name, value, id=f"{path}?{name}-{value[:12]}")
       for method, path, name, types, limits in _parameters() for value in _bad_values(types, limits)]
ANY = [pytest.param(method, path, name, id=f"{path}?{name}") for method, path, name, *_ in _parameters()]


@pytest.mark.parametrize("method,path,name,value", BAD)
def test_malformed_parameter_is_refused(method, path, name, value):
    w = shared_world("query", _world)
    r = w[_actor(path)].request(method.upper(), _url(path, w["bid"]), params={name: value})
    assert r.status_code == 422, f"{r.status_code} {r.text[:200]}"


@pytest.mark.parametrize("method,path,name", ANY)
@pytest.mark.parametrize("value", ["a\x00b", "' OR 1=1 --", "999999999999999999999", "-1", "%", "<script>"],
                         ids=["nul", "sql", "huge", "negative", "percent", "markup"])
def test_hostile_parameter_never_causes_a_server_error(method, path, name, value):
    if method != "get":
        pytest.skip("only reads are replayed with arbitrary values")
    w = shared_world("query", _world)
    r = w[_actor(path)].get(_url(path, w["bid"]), params={name: value})
    assert r.status_code < 500, f"{r.status_code} {r.text[:200]}"


PDF = b"%PDF-1.4\nfixture"
CSV = (b"entity_name,list_type,source_url,list_date\n"
       b"Synthetic Warned Company,secp_warning,https://www.secp.gov.pk/,2026-01-15\n")
# key, url, actor, form data, a good file, then (field, change to the form, file) for each refused case
ATL_CSV = b"NTN,Name\n1234567,Synthetic Test Co\n"
UPLOADS = [
    ("upload_document", "/api/documents", "biz", {"doc_type": "registration"}, ("doc.pdf", PDF, "application/pdf"), [
        ("doc_type", {"doc_type": None}, "keep"), ("doc_type", {"doc_type": ""}, "keep"), ("doc_type", {"doc_type": "selfie"}, "keep"),
        ("file", {}, None), ("file", {}, ("doc.pdf", b"", "application/pdf")), ("file", {}, ("doc.exe", b"MZ\x90", "application/pdf"))]),
    ("post_statement", "/api/businesses/{bid}/v3-assessment", "biz", {"fiscal_year": "2025"}, ("s.pdf", PDF, "application/pdf"), [
        ("fiscal_year", {"fiscal_year": "abc"}, "keep"), ("fiscal_year", {"fiscal_year": "1800"}, "keep"),
        ("fiscal_year", {"fiscal_year": "2999"}, "keep"), ("file", {}, None), ("file", {}, ("s.pdf", b"", "application/pdf"))]),
    ("import_warning_list", "/api/admin/warning-lists", "admin", {}, ("list.csv", CSV, "text/csv"), [
        ("file", {}, None), ("file", {}, ("list.csv", b"", "text/csv")), ("file", {}, ("list.csv", b"\xff\xfe\x00", "text/csv"))]),
    ("atl_import", "/api/admin/atl/imports", "admin",
     {"release_date": "2026-01-05", "acquisition_note": "Synthetic list made for tests"}, ("atl.csv", ATL_CSV, "text/csv"), [
        ("release_date", {"release_date": "abc"}, "keep"), ("release_date", {"release_date": "2999-01-01"}, "keep"),
        ("release_date", {"release_date": None}, "keep"), ("acquisition_note", {"acquisition_note": "short"}, "keep"),
        ("acquisition_note", {"acquisition_note": " " * 25}, "keep"), ("acquisition_note", {"acquisition_note": "a" * 2001}, "keep"),
        ("acquisition_note", {"acquisition_note": None}, "keep"), ("file", {}, None), ("file", {}, ("atl.csv", b"", "text/csv")),
        ("file", {}, ("atl.csv", b"<html></html>", "text/csv"))]),
]
UPLOAD_CASES = [pytest.param(url, actor, {**data, **change}, good if file == "keep" else file, id=f"{key}.{field}-bad{i}")
                for key, url, actor, data, good, cases in UPLOADS for i, (field, change, file) in enumerate(cases)]
ACCEPTED_UPLOADS = [pytest.param(url, actor, data, good, id=f"{key}.{field}-ok0")
                    for key, url, actor, data, good, _ in UPLOADS for field in [*data, "file"]]


@pytest.mark.parametrize("url,actor,data,file", ACCEPTED_UPLOADS)
def test_valid_upload_is_accepted(url, actor, data, file):
    fresh_db()
    w = _world()
    if "v3-assessment" in url:   # a statement has to be a readable PDF
        file = ("s.pdf", pdf_bytes("Statement of comprehensive income\nRevenue 2025 1,000,000"), "application/pdf")
    r = w[actor].post(url.replace("{bid}", str(w["bid"])), data=data, files={"file": file})
    assert 200 <= r.status_code < 300, f"{r.status_code} {r.text[:300]}"


@pytest.mark.parametrize("url,actor,data,file", UPLOAD_CASES)
def test_bad_upload_field_is_refused_and_stores_nothing(url, actor, data, file):
    w = shared_world("query", _world)
    limiter.reset()
    before = snapshot()
    r = w[actor].post(url.replace("{bid}", str(w["bid"])), data={k: v for k, v in data.items() if v is not None},
                      files={"file": file} if file else None)
    assert r.status_code in (400, 413, 415, 422), f"{r.status_code} {r.text[:200]}"
    assert snapshot() == before


PATHS = [pytest.param(method, path, id=f"{method} {path}") for path, operations in app.openapi()["paths"].items()
         for method, op in operations.items()
         if any(p["in"] == "path" and p["schema"].get("type") == "integer" for p in op.get("parameters", []))]


@pytest.mark.parametrize("method,path", PATHS)
@pytest.mark.parametrize("value", ["99999999999999999999", "0", "-1"], ids=["overflow", "zero", "negative"])
def test_impossible_id_in_the_address_is_refused_without_a_server_error(method, path, value):
    w = shared_world("query", _world)
    limiter.reset()
    url = path
    for name in ("business_id", "conv_id", "user_id", "document_id", "check_id", "alert_id", "review_id", "report_id", "job_id",
                 "entry_id", "intro_id", "investor_id", "conversation_id", "message_id", "notification_id", "version_id",
                 "snapshot_id", "year"):
        url = url.replace("{%s}" % name, value)
    url = url.replace("{chart_type}", "revenue").replace("{code}", "registration_secp").replace("{kind}", "fbr_identity")
    before = snapshot()
    actor = "admin" if path.startswith("/api/admin") else ("inv" if "investor" in path or "review" in path else "biz")
    r = w[actor].request(method.upper(), url, json={} if method in ("post", "put", "patch") else None)
    assert r.status_code < 500, f"{r.status_code} {url} {r.text[:200]}"
    if r.status_code >= 400:
        assert snapshot() == before
