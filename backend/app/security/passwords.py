from __future__ import annotations

import re

import bcrypt

from app.core.config import settings

PASSWORD_RULE = "At least 8 characters including an uppercase letter, a lowercase letter and a digit"


def password_problems(pw: str) -> list[str]:
    problems = []
    if len(pw) < 8:
        problems.append("must be at least 8 characters")
    if len(pw.encode()) > 72:
        problems.append("must be at most 72 bytes")
    if not re.search(r"[A-Z]", pw):
        problems.append("must contain an uppercase letter")
    if not re.search(r"[a-z]", pw):
        problems.append("must contain a lowercase letter")
    if not re.search(r"\d", pw):
        problems.append("must contain a digit")
    return problems


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt(rounds=settings.bcrypt_rounds)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), hashed.encode())
    except ValueError:
        return False


# Constant-ish timing for unknown accounts (SEC-AUD-01): the dummy hash uses the SAME cost as real hashes,
# recomputed if settings.bcrypt_rounds changes, so unknown-email logins take as long as known-email ones.
_dummy_cache: dict[int, str] = {}


def _dummy_hash() -> str:
    rounds = settings.bcrypt_rounds
    if rounds not in _dummy_cache:
        _dummy_cache[rounds] = bcrypt.hashpw(b"dummy-password-for-timing", bcrypt.gensalt(rounds=rounds)).decode()
    return _dummy_cache[rounds]


def __getattr__(name: str):  # module attribute kept for backwards compatibility
    if name == "_DUMMY_HASH":
        return _dummy_hash()
    raise AttributeError(name)


def dummy_verify() -> None:
    verify_password("not-the-password", _dummy_hash())
