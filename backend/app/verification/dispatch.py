"""Hand work to JOBS-MESSAGING's durable queue when available, else run synchronously.

The jobs module is imported lazily so this module works before (or without) it.
Helpers used (JOBS-MESSAGING contract, ``app.jobs.service``):
    enqueue_verification(db, business_id, actor_id=None) -> BackgroundJob
    enqueue_report(db, business_id, actor_id=None) -> BackgroundJob
Any import or enqueue failure falls back to the synchronous callable, so work is never
lost and nothing is reported as queued unless a job row was actually created.
"""
from __future__ import annotations

import importlib
import logging
from typing import Any, Callable

logger = logging.getLogger("venturebridge.dispatch")

HELPERS = {"verification": "enqueue_verification", "report": "enqueue_report"}


def _find_helper(kind: str) -> Callable | None:
    name = HELPERS.get(kind)
    if name is None:
        return None
    try:
        mod = importlib.import_module("app.jobs.service")
    except Exception:  # noqa: BLE001 - jobs module absent or broken: run synchronously
        return None
    fn = getattr(mod, name, None)
    return fn if callable(fn) else None


def dispatch(kind: str, db, business_id: int, actor_id: int | None, fallback: Callable[[], Any]) -> dict:
    """Queue ``kind`` for ``business_id``; return {"mode": "queued"|"sync", ...}."""
    fn = _find_helper(kind)
    if fn is not None:
        try:
            job = fn(db, business_id, actor_id=actor_id)
            return {"mode": "queued", "job_id": getattr(job, "id", None), "status": getattr(job, "status", None)}
        except Exception:  # noqa: BLE001
            logger.exception("enqueue of %s for business %s failed; running synchronously", kind, business_id)
            try:
                db.rollback()
            except Exception:  # noqa: BLE001
                pass
    return {"mode": "sync", "result": fallback()}
