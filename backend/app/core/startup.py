"""Startup (runtime) configuration validation.

`Settings` validates values on construction. This module checks the runtime
environment the settings point at, once, when the app is created:
- production must use PostgreSQL (SRS OE-3, ADR-2), not SQLite;
- MongoDB reachability is reported by /api/health rather than stopping start-up, so that pages which
  need only PostgreSQL stay available. `Settings` already refuses a missing MONGO_URL.
"""
from __future__ import annotations

import logging

from app.core.config import Settings

logger = logging.getLogger("venturebridge.startup")


class StartupConfigError(RuntimeError):
    pass


def validate_runtime(cfg: Settings) -> list[str]:
    """Raise StartupConfigError on fatal problems; return non-fatal warnings."""
    errors: list[str] = []
    warnings: list[str] = []
    if cfg.environment == "production" and cfg.is_sqlite:
        errors.append("DATABASE_URL must point to PostgreSQL 15+ in production (SQLite is for dev/tests only)")
    if errors:
        raise StartupConfigError("Invalid runtime configuration: " + "; ".join(errors))
    for w in warnings:
        logger.warning(w)
    return warnings
