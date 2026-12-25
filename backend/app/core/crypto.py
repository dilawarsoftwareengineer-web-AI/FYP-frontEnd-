"""AES-256-GCM helpers for server-side at-rest encryption (documents, and messages sent before chat became
end-to-end encrypted; new messages are encrypted in the browser and never pass through here).

This is server-side encryption at rest. It is NOT end-to-end encryption:
the server holds the keys and can decrypt content.
"""
from __future__ import annotations

import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12


def encrypt(key: bytes, plaintext: bytes, aad: bytes | None = None) -> tuple[bytes, bytes]:
    nonce = os.urandom(NONCE_SIZE)
    return nonce, AESGCM(key).encrypt(nonce, plaintext, aad)


def decrypt(key: bytes, nonce: bytes, ciphertext: bytes, aad: bytes | None = None) -> bytes:
    return AESGCM(key).decrypt(nonce, ciphertext, aad)
