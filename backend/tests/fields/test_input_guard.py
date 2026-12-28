"""D001/D006: input no database can store is refused with 422, never a 500."""
from __future__ import annotations

import pytest

from app.core.ratelimit import limiter
from app.database.session import Base, engine
from tests.core.conftest import business_client, csrf, new_client

HUGE = 10**20


@pytest.mark.parametrize("path", [f"/api/businesses/{HUGE}", f"/api/businesses/-{HUGE}", "/api/search?q=a%00b"])
def test_url_is_refused(path):
    biz, _ = business_client()
    res = biz.get(path)
    assert res.status_code == 422 and res.json()["error"]["code"] == "validation_error", res.text
    assert res.json()["request_id"] == res.headers["X-Request-ID"]


@pytest.mark.parametrize("body", [{"email": "a@example.com", "password": "x\x00y"}, {"ids": [HUGE]}, {"a": {"b": ["\x00"]}}])
def test_json_body_is_refused(body):
    res = new_client().post("/api/auth/login", json=body)
    assert res.status_code == 422, res.text


def test_ordinary_long_digits_and_literal_backslash_text_pass_the_guard():
    biz, _ = business_client()
    for text in ["Account 1234567890123456789012 is ours", "The text \\u0000 typed literally"]:
        res = biz.post("/api/assistant/ask", json={"question": text}, headers=csrf(biz))
        assert res.status_code != 422, res.text


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
