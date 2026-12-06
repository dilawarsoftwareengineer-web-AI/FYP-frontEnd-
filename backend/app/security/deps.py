"""Authentication and authorization dependencies (BR-1, SEC-2, SEC-3)."""
from __future__ import annotations

import logging

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.database.models import User
from app.database.session import get_db
from app.security.tokens import decode_access_token

logger = logging.getLogger("venturebridge.security")


def user_from_token(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        logger.info("rejected token")
        return None
    try:
        user = db.get(User, int(payload["sub"]))
    except (TypeError, ValueError):
        return None
    if not user or not user.is_active or payload.get("tv") != user.token_version or payload.get("role") != user.role:
        return None
    return user


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
    user = user_from_token(db, token)
    if not user:
        raise AppError(401, "unauthorized", "Authentication required")
    request.state.user_id = user.id
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    try:
        return get_current_user(request, db)
    except AppError:
        return None


def require_role(*roles: str):
    def _dep(request: Request, user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            logger.warning("403 role=%s required=%s route=%s user=%s", user.role, roles, request.url.path, user.id)
            raise AppError(403, "forbidden", "Your role cannot access this resource")
        return user

    return _dep
