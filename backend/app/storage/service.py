"""Private encrypted file storage in MongoDB GridFS (SDS 4.4, NFR security).

Every uploaded or generated file is one GridFS file in the ``vault`` bucket. Its ``_id`` is a random,
server-generated key (the value PostgreSQL stores), and its bytes are a 12-byte nonce + AES-256-GCM
ciphertext with the key bound as associated data, so one file cannot be swapped for another. Nothing is
written to the application's own file system, and there is no disk fallback: if MongoDB cannot be
reached the operation fails with 503.
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from gridfs import GridFSBucket
from gridfs.errors import FileExists, NoFile
from pymongo.errors import PyMongoError

from app.core.config import settings
from app.core.errors import AppError
from app.database import mongo

BUCKET = "vault"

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


def _checked(key: str) -> str:
    if not isinstance(key, str) or not _KEY.fullmatch(key):
        raise ValueError("invalid storage key")
    return key


def _unavailable() -> AppError:
    return AppError(503, "storage_unavailable", "File storage is temporarily unavailable. Please try again.")


@contextmanager
def _bucket():
    """The bucket, or 503. Driver errors inside the block become 503 too, never a partial success."""
    db = mongo.get_db()
    if db is None:
        raise _unavailable()
    try:
        yield GridFSBucket(db, bucket_name=BUCKET)
    except (NoFile, FileExists):
        raise
    except PyMongoError as exc:
        mongo.logger.warning("GridFS operation failed (%s)", exc.__class__.__name__)
        raise _unavailable() from None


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


def put_blob(key: str, blob: bytes) -> None:
    """Store already-encrypted bytes under ``key`` and confirm they read back identically."""
    _checked(key)
    with _bucket() as bucket:
        bucket.upload_from_stream_with_id(key, key, blob)
        if bucket.open_download_stream(key).read() != blob:
            bucket.delete(key)
            raise _unavailable()


def get_blob(key: str) -> bytes:
    """The stored (encrypted) bytes."""
    try:
        with _bucket() as bucket:
            return bucket.open_download_stream(_checked(key)).read()
    except (NoFile, ValueError):
        raise AppError(404, "not_found", "Stored file not found") from None


def decrypt_blob(key: str, blob: bytes) -> bytes:
    return AESGCM(settings.storage_key_bytes).decrypt(blob[:_NONCE_BYTES], blob[_NONCE_BYTES:], key.encode())


def store_bytes(data: bytes) -> str:
    """Encrypt ``data`` and return its new storage key."""
    key = secrets.token_hex(16)
    nonce = os.urandom(_NONCE_BYTES)
    put_blob(key, nonce + AESGCM(settings.storage_key_bytes).encrypt(nonce, data, key.encode()))
    return key


def read_bytes(key: str) -> bytes:
    return decrypt_blob(key, get_blob(key))


def save_upload(data: bytes, filename: str) -> Stored:
    content_type = validate_upload(data, filename)
    return Stored(store_bytes(data), content_type, len(data), hashlib.sha256(data).hexdigest())


def exists(key: str) -> bool:
    with _bucket() as bucket:
        return next(bucket.find({"_id": _checked(key)}, limit=1), None) is not None


def delete(key: str) -> None:
    try:
        with _bucket() as bucket:
            bucket.delete(_checked(key))
    except NoFile:
        pass


def keys(uploaded_before: datetime | None = None) -> list[str]:
    """Keys of every stored file, optionally only those older than ``uploaded_before``."""
    with _bucket() as bucket:
        where = {"uploadDate": {"$lt": uploaded_before}} if uploaded_before else {}
        return [f._id for f in bucket.find(where)]
