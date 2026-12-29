"""MongoDB 7 integration (SDS SI-2 / ADR-2): the connection, analytics events, application logs, audit mirror.

Uploaded files live here too (``app.storage.service``); that code refuses to work without a connection.

Design:
- MONGO_URL is required by ``Settings``. Event, log and audit-mirror writes are
  best effort: while the server is unreachable they return False and the failure is
  logged once per back-off window.
- Append-only collections: `analytics_events`, `app_logs`, `audit_logs`.
- Retention by TTL indexes: app_logs 90 days, audit_logs >= 365 days,
  analytics_events 365 days (SDS 4.6).
- Never store passwords, tokens, CNIC numbers, document text or message content
  (SDS 4.6). `_scrub` drops such keys defensively.
"""
from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings

logger = logging.getLogger("venturebridge.mongo")

COLLECTIONS = ("analytics_events", "app_logs", "audit_logs")
_SENSITIVE = {"password", "password_hash", "token", "access_token", "secret", "cnic", "owner_cnic",
              "ocr_text", "text", "content", "message", "ciphertext", "body"}
_RETRY_SECONDS = 30.0

_lock = threading.Lock()
_client = None
_db = None
_down_until = 0.0
_url_in_use: str | None = None


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: ("[redacted]" if k.lower() in _SENSITIVE else _scrub(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v) for v in value]
    return value


def _ensure_indexes(db) -> None:
    day = 86400
    db.app_logs.create_index("ts", expireAfterSeconds=settings.app_log_retention_days * day, name="ttl_ts")
    db.audit_logs.create_index("ts", expireAfterSeconds=settings.audit_log_retention_days * day, name="ttl_ts")
    db.analytics_events.create_index("ts", expireAfterSeconds=365 * day, name="ttl_ts")
    db.analytics_events.create_index([("event", 1), ("ts", -1)], name="event_ts")
    db.audit_logs.create_index([("actor_id", 1), ("ts", -1)], name="actor_ts")


def get_db():
    """Return a pymongo Database or None (absent/unreachable). Thread-safe, lazy."""
    global _client, _db, _down_until, _url_in_use
    url = settings.mongo_url
    if not url:
        return None
    if _db is not None and _url_in_use == url:
        return _db
    if time.monotonic() < _down_until:
        return None
    with _lock:
        if _db is not None and _url_in_use == url:
            return _db
        try:
            from pymongo import MongoClient  # optional dependency
        except ImportError:
            logger.warning("MONGO_URL set but pymongo is not installed; MongoDB features disabled")
            _down_until = time.monotonic() + 3600
            return None
        try:
            client = MongoClient(url, serverSelectionTimeoutMS=settings.mongo_timeout_ms,
                                 connectTimeoutMS=settings.mongo_timeout_ms, tz_aware=True)
            client.admin.command("ping")
            db = client[settings.mongo_db]
            _ensure_indexes(db)
        except Exception as exc:  # noqa: BLE001
            logger.warning("MongoDB unavailable (%s); continuing without it", exc.__class__.__name__)
            _down_until = time.monotonic() + _RETRY_SECONDS
            return None
        _client, _db, _url_in_use = client, db, url
        return _db


def reset() -> None:
    """Drop the cached client (tests / settings change)."""
    global _client, _db, _down_until, _url_in_use
    with _lock:
        if _client is not None:
            try:
                _client.close()
            except Exception:  # noqa: BLE001
                pass
        _client = _db = _url_in_use = None
        _down_until = 0.0


def _insert(collection: str, doc: dict) -> bool:
    db = get_db()
    if db is None:
        return False
    try:
        db[collection].insert_one({**doc, "ts": datetime.now(timezone.utc)})
        return True
    except Exception as exc:  # noqa: BLE001
        global _down_until
        _down_until = time.monotonic() + _RETRY_SECONDS
        logger.warning("MongoDB write to %s failed (%s)", collection, exc.__class__.__name__)
        return False


def log_event(event: str, user_id: int | None = None, properties: dict | None = None) -> bool:
    """Analytics event (e.g. profile_view, search, recommendation_click)."""
    return _insert("analytics_events", {"event": event, "user_id": user_id, "properties": _scrub(properties or {})})


def log_app(level: str, logger_name: str, message: str, request_id: str | None = None, extra: dict | None = None) -> bool:
    return _insert("app_logs", {"level": level, "logger": logger_name, "message": message,
                                "request_id": request_id, "extra": _scrub(extra or {})})


def mirror_audit(actor_id: int | None, action: str, entity: str, entity_id: str | None, details: dict | None) -> bool:
    """Append-only audit mirror (SDS: audit_logs in MongoDB). PostgreSQL keeps the authoritative copy."""
    return _insert("audit_logs", {"actor_id": actor_id, "action": action, "entity": entity,
                                  "entity_id": entity_id, "details": _scrub(details or {})})


def delete_user_events(user_id: int) -> int:
    """Account deletion: remove analytics events tied to the user. Audit logs are retained (>= 12 months)."""
    db = get_db()
    if db is None:
        return 0
    try:
        return db.analytics_events.delete_many({"user_id": user_id}).deleted_count
    except Exception as exc:  # noqa: BLE001
        logger.warning("MongoDB delete_user_events failed (%s)", exc.__class__.__name__)
        return 0


def status() -> str:
    if not settings.mongo_url:
        return "disabled"
    return "ok" if get_db() is not None else "unavailable"


class MongoLogHandler(logging.Handler):
    """Ships WARNING+ application log records to MongoDB `app_logs` (no-op when Mongo is absent)."""

    def emit(self, record: logging.LogRecord) -> None:  # pragma: no cover - thin wrapper
        if record.name.startswith(("venturebridge.mongo", "pymongo")):
            return
        try:
            log_app(record.levelname, record.name, record.getMessage(), getattr(record, "request_id", None))
        except Exception:  # noqa: BLE001
            pass
