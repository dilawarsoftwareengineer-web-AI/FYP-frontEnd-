"""Lazy bridges to INTELLIGENCE-owned service functions.

Core never hard-depends on the intelligence modules: if a module is missing or
raises, the core request still succeeds and the failure is logged. Nothing is
fabricated in its place.
"""
from __future__ import annotations

import importlib
import logging

from sqlalchemy.orm import Session

logger = logging.getLogger("venturebridge.intelligence")


def _call(module: str, func: str, *args, **kwargs):
    try:
        mod = importlib.import_module(module)
        fn = getattr(mod, func)
    except (ImportError, AttributeError):
        logger.info("intelligence function %s.%s not available", module, func)
        return None
    try:
        return fn(*args, **kwargs)
    except Exception:  # noqa: BLE001
        logger.exception("intelligence function %s.%s failed", module, func)
        return None


def _queue_follow_up(db: Session, business_id: int, tier_result) -> None:
    """Queue the slower work (prediction refresh); if re-tiering failed, queue it for retry."""
    _call("app.jobs.service", "enqueue", db, "analytics_refresh" if tier_result is not None else "tier_recalc", business_id)


def recompute_tier(db: Session, business_id: int):
    result = _call("app.ranking.service", "recompute_tier", db, business_id)
    try:
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()
        result = None
    _queue_follow_up(db, business_id, result)
    return result


def on_event(db: Session, business_id: int, event: str):
    """FR-6.5/FR-12.3: re-tier for an event; financial events also run the Algorithm 6 anomaly scan."""
    result = _call("app.ranking.service", "on_event", db, business_id, event)
    try:
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()
        result = None
    _queue_follow_up(db, business_id, result)
    return result


def process_verification(db: Session, business_id: int):
    return _call("app.verification.service", "process_verification", db, business_id)


def compute_recommendations(db: Session, investor_id: int, page: int = 1, size: int = 20):
    return _call("app.recommendation.service", "compute_recommendations", db, investor_id, page, size)


def business_analytics(db: Session, business_id: int):
    return _call("app.analytics.service", "business_analytics", db, business_id)
