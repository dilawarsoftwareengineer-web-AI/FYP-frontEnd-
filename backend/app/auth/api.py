"""M-1 Authentication (FR-1.1 to FR-1.5)."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.email import send_email
from app.auth.schemas import ChangePasswordIn, ForgotIn, LoginIn, RegisterIn, ResetIn
from app.core.audit import audit
from app.core.config import settings
from app.core.errors import AppError
from app.core.ratelimit import limiter
from app.database.models import PasswordResetToken, User, utcnow
from app.database.session import get_db
from app.security.csrf import new_csrf_token
from app.security.deps import get_current_user
from app.security.passwords import dummy_verify, hash_password, password_problems, verify_password
from app.security.tokens import create_access_token, new_opaque_token, sha256_hex

logger = logging.getLogger("venturebridge.auth")
router = APIRouter(prefix="/api/auth", tags=["auth"])

GENERIC_FORGOT = "If an account exists for that email, a password reset link has been sent."


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _ip_limit(request: Request, bucket: str) -> None:
    if not limiter.hit(f"ip:{bucket}:{_client_ip(request)}", settings.auth_rate_limit_per_minute, 60):
        raise AppError(429, "rate_limited", "Too many requests. Please wait and try again.", headers={"Retry-After": "60"})


def _set_cookie(response: Response, name: str, value: str, max_age: int, httponly: bool) -> None:
    response.set_cookie(name, value, max_age=max_age, httponly=httponly, secure=settings.cookie_secure,
                        samesite=settings.cookie_samesite, domain=settings.cookie_domain, path="/")


def _issue_session(response: Response, user: User) -> int:
    token, expires_in = create_access_token(user.id, user.role, user.token_version)
    _set_cookie(response, settings.session_cookie_name, token, expires_in, httponly=True)
    _set_cookie(response, settings.csrf_cookie_name, new_csrf_token(), expires_in, httponly=False)
    return expires_in


def _check_password(pw: str) -> None:
    problems = password_problems(pw)
    if problems:
        raise AppError(422, "weak_password", "Password does not meet the strength rule", [{"field": "password", "message": p} for p in problems])


def user_out(user: User) -> dict:
    status = "none"
    profile_id = None
    if user.role == "business" and user.business_profile:
        status, profile_id = user.business_profile.badge, user.business_profile.id
    elif user.role == "investor" and user.investor_profile:
        status, profile_id = "complete", user.investor_profile.id
    elif user.role == "admin":
        status = "n/a"
    return {"user_id": user.id, "email": user.email, "role": user.role, "profile_status": status, "profile_id": profile_id}


@router.get("/csrf")
def csrf(response: Response):
    token = new_csrf_token()
    _set_cookie(response, settings.csrf_cookie_name, token, settings.jwt_expire_minutes * 60, httponly=False)
    return {"csrf_token": token}


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _ip_limit(request, "register")
    _check_password(body.password)
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError(409, "email_taken", "An account with this email already exists")
    user = User(email=email, password_hash=hash_password(body.password), role=body.role)
    db.add(user)
    db.flush()
    audit(db, user.id, "user.register", "user", user.id, {"role": user.role})
    db.commit()
    expires_in = _issue_session(response, user)
    return {"user_id": user.id, "role": user.role, "expires_in": expires_in}


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _ip_limit(request, "login")
    email = body.email.lower()
    acct_key = f"login-fail:{email}"
    window = settings.login_window_minutes * 60
    if limiter.count(acct_key, window) >= settings.login_max_failures:
        logger.warning("login locked for account (too many failures)")
        raise AppError(429, "too_many_attempts", "Too many failed login attempts. Try again later.",
                       headers={"Retry-After": str(window)})
    user = db.scalar(select(User).where(User.email == email))
    ok = verify_password(body.password, user.password_hash) if user else (dummy_verify() or False)
    if not user or not ok or not user.is_active:
        limiter.add(acct_key)
        if limiter.count(acct_key, window) >= settings.login_max_failures:
            logger.warning("repeated login failures for an account")
        audit(db, user.id if user else None, "auth.login_failed", "user", user.id if user else None, {"ip": _client_ip(request)}, commit=True)
        raise AppError(401, "invalid_credentials", "Invalid email or password")
    limiter.reset(acct_key)
    user.last_login_at = utcnow()
    audit(db, user.id, "auth.login", "user", user.id, {"ip": _client_ip(request)})
    db.commit()
    expires_in = _issue_session(response, user)
    return {"user_id": user.id, "role": user.role, "expires_in": expires_in}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    # SEC-AUD-03: revoke the presented JWT server-side by bumping token_version (signs out all sessions of the user).
    from app.security.deps import user_from_token
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        auth = request.headers.get("Authorization", "")
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else None
    user = user_from_token(db, token)
    if user is not None:
        user.token_version += 1
        audit(db, user.id, "auth.logout", "user", user.id, {})
        db.commit()
    for name in (settings.session_cookie_name, settings.csrf_cookie_name):
        response.delete_cookie(name, path="/", domain=settings.cookie_domain)
    return {"message": "Logged out"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)


@router.post("/forgot-password", status_code=202)
def forgot_password(body: ForgotIn, request: Request, db: Session = Depends(get_db)):
    _ip_limit(request, "forgot")
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user and user.is_active:
        # invalidate earlier unused tokens
        db.execute(update(PasswordResetToken).where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
                   .values(used_at=utcnow()))
        raw = new_opaque_token()
        db.add(PasswordResetToken(user_id=user.id, token_hash=sha256_hex(raw),
                                  expires_at=utcnow() + timedelta(minutes=settings.password_reset_expire_minutes)))
        audit(db, user.id, "auth.password_reset_requested", "user", user.id)
        db.commit()
        link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw}"
        send_email(user.email, "Reset your VentureBridge password",
                   f"Use this link to reset your password. It expires in {settings.password_reset_expire_minutes} minutes "
                   f"and can be used once.\n\n{link}\n\nIf you did not request this, ignore this email.")
    return {"message": GENERIC_FORGOT}


@router.post("/reset-password")
def reset_password(body: ResetIn, request: Request, db: Session = Depends(get_db)):
    _ip_limit(request, "reset")
    _check_password(body.new_password)
    rec = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == sha256_hex(body.token)))
    now = datetime.now(timezone.utc)
    if rec:
        exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if not rec or rec.used_at is not None or exp <= now:
        raise AppError(400, "invalid_token", "This reset link is invalid, expired or already used")
    user = db.get(User, rec.user_id)
    rec.used_at = utcnow()
    user.password_hash = hash_password(body.new_password)
    user.token_version += 1
    limiter.reset(f"login-fail:{user.email}")
    audit(db, user.id, "auth.password_reset", "user", user.id)
    db.commit()
    return {"message": "Password updated. You can now log in."}


@router.post("/change-password")
def change_password(body: ChangePasswordIn, response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise AppError(400, "invalid_password", "Current password is incorrect")
    _check_password(body.new_password)
    user.password_hash = hash_password(body.new_password)
    user.token_version += 1
    audit(db, user.id, "auth.password_changed", "user", user.id)
    db.commit()
    _issue_session(response, user)
    return {"message": "Password changed"}
