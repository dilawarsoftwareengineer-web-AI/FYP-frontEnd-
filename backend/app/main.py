"""VentureBridge FastAPI modular monolith entry point."""
from __future__ import annotations

import importlib
import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import install_error_handlers
from app.core.middleware import RequestIDMiddleware, SecurityHeadersMiddleware
from app.database.session import get_db
from app.security.csrf import CSRFMiddleware

logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("venturebridge")

MODULES = ["auth", "businesses", "investors", "search", "messaging", "notifications", "reviews", "admin",
           "verification", "recommendation", "ranking", "analytics", "visualization", "assistant"]


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version="1.0.0",
                  docs_url=None if settings.environment == "production" else "/docs",
                  redoc_url=None, openapi_url=None if settings.environment == "production" else "/openapi.json")
    install_error_handlers(app)
    # Order: last added runs first. RequestID outermost so every response (incl. CSRF/CORS errors) has an id.
    app.add_middleware(CSRFMiddleware)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                       allow_headers=["Content-Type", settings.csrf_header_name, "X-Request-ID"], expose_headers=["X-Request-ID"])
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIDMiddleware)

    app.state.loaded_modules = []
    app.state.missing_modules = []
    for name in MODULES:
        try:
            mod = importlib.import_module(f"app.{name}.api")
            app.include_router(getattr(mod, "router"))
            app.state.loaded_modules.append(name)
        except Exception as exc:  # noqa: BLE001
            app.state.missing_modules.append(name)
            logger.warning("module %s not loaded: %s", name, exc)

    @app.get("/api/health", tags=["health"])
    def health(db: Session = Depends(get_db)):
        db_ok = True
        try:
            db.execute(text("SELECT 1"))
        except Exception:  # noqa: BLE001
            db_ok = False
        return {"status": "ok" if db_ok else "degraded", "database": "ok" if db_ok else "unavailable",
                "modules": {"loaded": app.state.loaded_modules, "missing": app.state.missing_modules}}

    return app


app = create_app()
