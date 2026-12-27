"""Encryption of identity numbers at rest, and keyed digests for finding duplicates.

Values are stored as ``enc1:<base64(nonce + AES-256-GCM ciphertext)>``. A value without that prefix
is treated as written before encryption and returned as it is.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy.types import String, TypeDecorator

from app.core.config import settings

PREFIX = "enc1:"
_AAD = b"venturebridge:identity"


def encrypt(value: str) -> str:
    if value.startswith(PREFIX):
        return value
    nonce = os.urandom(12)
    return PREFIX + base64.b64encode(nonce + AESGCM(settings.storage_key_bytes).encrypt(nonce, value.encode(), _AAD)).decode()


def decrypt(value: str) -> str:
    if not value.startswith(PREFIX):
        return value
    blob = base64.b64decode(value[len(PREFIX):])
    return AESGCM(settings.storage_key_bytes).decrypt(blob[:12], blob[12:], _AAD).decode()


def digest(kind: str, value: str) -> str:
    """Same input, same output, but not reversible or guessable without the key."""
    normal = re.sub(r"[^A-Z0-9]", "", value.upper())
    if kind == "ntn":
        normal = normal[:7]  # the eighth character is a check digit that is not always written
    return hmac.new(settings.storage_key_bytes, f"{kind}:{normal}".encode(), hashlib.sha256).hexdigest()


class EncryptedString(TypeDecorator):
    impl = String
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else encrypt(value)

    def process_result_value(self, value, dialect):
        return None if value is None else decrypt(value)
