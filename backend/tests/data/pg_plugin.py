"""Pytest plugin: run any existing suite against a real PostgreSQL database.

Usage (from backend/):
    VB_TEST_PG_URL=postgresql+psycopg://vb:vbtest@127.0.0.1:55432/vb_test \
        .venv/Scripts/python.exe -m pytest -p tests.data.pg_plugin tests/core

The suite conftests set DATABASE_URL=sqlite before importing the app. This plugin
is loaded first (via -p), sets the same test environment with the PostgreSQL URL,
and imports the settings/engine so the later sqlite override has no effect
(settings and engine are module-level singletons). No test is altered.
"""
import os
import tempfile

_url = os.environ.get("VB_TEST_PG_URL")
if not _url:
    raise RuntimeError("VB_TEST_PG_URL must be set when using tests.data.pg_plugin")

_TMP = tempfile.mkdtemp(prefix="vb-pg-tests-")
os.environ.update({
    "ENVIRONMENT": "test",
    "DATABASE_URL": _url,
    "BCRYPT_ROUNDS": "4",
    "STORAGE_DIR": os.path.join(_TMP, "storage"),
    "SMTP_HOST": "",
    "AUTH_RATE_LIMIT_PER_MINUTE": "1000",
})

from app.core.config import settings  # noqa: E402
from app.database import session as _session  # noqa: E402

assert not settings.is_sqlite, "pg_plugin loaded too late: settings already bound to sqlite"


def pytest_report_header(config):
    return f"database: {_session.engine.url.render_as_string(hide_password=True)}"


def pytest_sessionstart(session):
    """Start every run from an empty schema (tables from other suites would block drop_all)."""
    from sqlalchemy import text
    if "test" not in (_session.engine.url.database or ""):
        raise RuntimeError("refusing to reset a database whose name does not contain 'test'")
    with _session.engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
