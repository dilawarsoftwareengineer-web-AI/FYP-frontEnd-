"""AES-256-GCM file storage under STORAGE_DIR (SDS 4.4, NFR security).

Files are stored as ``<key>.bin`` = 12-byte nonce + ciphertext. Keys are random and
server-generated, so user-supplied filenames never reach the file system. The key is
bound to the ciphertext as associated data, so a file cannot be swapped for another.
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings
from app.core.errors import AppError

_KEY = re.compile(r"[0-9a-f]{32}")
_NONCE_BYTES = 12
_SIGNATURES = (
    (b"%PDF-", "application/pdf", (".pdf",)),
    (b"\x89PNG\r\n\x1a\n", "image/png", (".png",)),
    (b"\xff\xd8\xff", "image/jpeg", (".jpg", ".jpeg")),
)


@dataclass(frozen=True)
class Stored:
    storage_key: str
    content_type: str
    size_bytes: int
    sha256: str


def _root() -> Path:
    root = Path(settings.storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _path(key: str) -> Path:
    if not isinstance(key, str) or not _KEY.fullmatch(key):
        raise ValueError("invalid storage key")
    return _root() / f"{key}.bin"


def validate_upload(data: bytes, filename: str) -> str:
    """Return the MIME type detected from the content, or raise 400/413/415."""
    if not data:
        raise AppError(400, "empty_file", "The uploaded file is empty")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise AppError(413, "payload_too_large", f"File exceeds the {settings.max_upload_mb} MB limit")
    for magic, mime, extensions in _SIGNATURES:
        if data.startswith(magic):
            if not (filename or "").lower().endswith(extensions):
                raise AppError(415, "mime_mismatch", "File content does not match its extension")
            return mime
    raise AppError(415, "unsupported_media_type", "Only PDF, PNG and JPEG files are accepted")


def store_bytes(data: bytes) -> str:
    """Encrypt ``data`` and return its new storage key."""
    key = secrets.token_hex(16)
    nonce = os.urandom(_NONCE_BYTES)
    blob = nonce + AESGCM(settings.storage_key_bytes).encrypt(nonce, data, key.encode())
    path = _path(key)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(blob)
    os.replace(tmp, path)  # atomic: readers never see a partial file
    return key


def read_bytes(key: str) -> bytes:
    try:
        blob = _path(key).read_bytes()
    except (FileNotFoundError, ValueError):
        raise AppError(404, "not_found", "Stored file not found") from None
    return AESGCM(settings.storage_key_bytes).decrypt(blob[:_NONCE_BYTES], blob[_NONCE_BYTES:], key.encode())


def save_upload(data: bytes, filename: str) -> Stored:
    content_type = validate_upload(data, filename)
    return Stored(store_bytes(data), content_type, len(data), hashlib.sha256(data).hexdigest())


def delete(key: str) -> None:
    _path(key).unlink(missing_ok=True)
