"""Double-submit CSRF protection.

Mutating /api requests must carry header X-CSRF-Token equal to cookie vb_csrf.
Pre-session endpoints (register/login/forgot/reset) are exempt because no
authenticated session cookie exists yet; SameSite cookies + CORS still apply.
"""
from __future__ import annotations

import secrets

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.config import settings
from app.core.errors import envelope

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
EXEMPT_PATHS = {"/api/auth/login", "/api/auth/register", "/api/auth/forgot-password", "/api/auth/reset-password", "/api/auth/csrf"}


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if request.method not in SAFE_METHODS and path.startswith("/api/") and path not in EXEMPT_PATHS:
            cookie = request.cookies.get(settings.csrf_cookie_name)
            header = request.headers.get(settings.csrf_header_name)
            if not cookie or not header or not secrets.compare_digest(cookie, header):
                return envelope(request, 403, "csrf_failed", "Missing or invalid CSRF token")
        return await call_next(request)
