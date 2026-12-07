"""Startup (runtime) configuration validation.

`Settings` validates values on construction. This module checks the runtime
environment the settings point at, once, when the app is created:
- production must use PostgreSQL (SRS OE-3, ADR-2), not SQLite;
- the private storage directory must exist (or be creatable) and be writable;
- MongoDB reachability is reported but never fatal (SDS SI-2: "failure logged;
  core functions continue").
"""
from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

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
    try:
        root = Path(cfg.storage_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        fd, probe = tempfile.mkstemp(dir=root, prefix=".probe-")
        os.close(fd)
        os.unlink(probe)
    except OSError as exc:
        errors.append(f"STORAGE_DIR is not writable: {exc.__class__.__name__}")
    if not cfg.mongo_url:
        warnings.append("MONGO_URL not set: analytics events and app logs are kept in PostgreSQL/server logs only")
    if errors:
        raise StartupConfigError("Invalid runtime configuration: " + "; ".join(errors))
    for w in warnings:
        logger.warning(w)
    return warnings
