"""Thin wrapper over the core encrypted storage (app.storage.service, AES-256-GCM).

Using core storage keeps verification documents readable by the admin
document-download endpoint (same key format and file layout).
"""
from __future__ import annotations

from app.storage import service as storage


def save_bytes(data: bytes, prefix: str = "doc") -> str:  # prefix kept for call-site readability
    return storage.store_bytes(data)


def load_bytes(key: str) -> bytes:
    return storage.read_bytes(key)
