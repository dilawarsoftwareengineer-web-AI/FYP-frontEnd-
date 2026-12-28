"""Refuse input no database can store, before it reaches a route.

PostgreSQL rejects NUL bytes in text, and an integer outside 64 bits cannot be bound as a query parameter.
Both used to surface as HTTP 500 (or were silently stored on SQLite). They are refused here with 422.
Multipart uploads are not inspected: file content legitimately contains NUL bytes.
"""
from __future__ import annotations

import json
import re
from urllib.parse import unquote_to_bytes

from starlette.requests import Request

from app.core.errors import envelope

INT64_MAX = 2**63 - 1
_LONG_NUMBER = re.compile(rb"\d{19}")


def _unstorable(value) -> bool:
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, int):
        return abs(value) > INT64_MAX
    if isinstance(value, dict):
        return any(_unstorable(k) or _unstorable(v) for k, v in value.items())
    if isinstance(value, list):
        return any(_unstorable(v) for v in value)
    return False


def _bad_url(scope) -> bool:
    if "\x00" in scope["path"] or b"\x00" in unquote_to_bytes(scope.get("query_string", b"")):
        return True
    return any(p.lstrip("-").isdigit() and _unstorable(int(p)) for p in scope["path"].split("/") if len(p) < 1000)


def _bad_json(body: bytes) -> bool:
    # Cheap pre-check so ordinary requests are not parsed twice.
    if b"\\u0000" not in body and not _LONG_NUMBER.search(body):
        return False
    try:
        return _unstorable(json.loads(body))
    except (ValueError, RecursionError):
        return False  # malformed JSON is reported by the normal validation


class InputGuardMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        bad = _bad_url(scope)
        headers = dict(scope.get("headers") or [])
        if not bad and b"json" in headers.get(b"content-type", b"").lower():
            messages, body = [], b""
            while True:
                message = await receive()
                messages.append(message)
                body += message.get("body", b"")
                if message["type"] != "http.request" or not message.get("more_body"):
                    break
            bad = _bad_json(body)
            original = receive

            async def receive():
                return messages.pop(0) if messages else await original()

        if bad:
            response = envelope(Request(scope), 422, "validation_error",
                                "The request contains a character or number that cannot be stored")
            return await response(scope, receive, send)
        await self.app(scope, receive, send)
