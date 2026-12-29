"""Uploaded files live encrypted in MongoDB GridFS, with no disk fallback; the one-time move is safe to repeat."""
import os

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.errors import AppError
from app.database import mongo
from app.database.models import BusinessProfile, User, VerificationDocument
from app.storage import service as storage
from scripts import migrate_files

PDF = b"%PDF-1.4\n synthetic test document \n%%EOF"


def test_file_is_encrypted_in_gridfs_chunks():
    key = storage.store_bytes(PDF)
    db = mongo.get_db()
    chunks = b"".join(c["data"] for c in db["vault.chunks"].find({"files_id": key}).sort("n"))
    assert chunks and b"synthetic test document" not in chunks
    assert storage.read_bytes(key) == PDF
    storage.delete(key)
    assert not storage.exists(key)
    assert db["vault.chunks"].count_documents({"files_id": key}) == 0
    with pytest.raises(AppError) as e:
        storage.read_bytes(key)
    assert e.value.status_code == 404


def test_one_file_cannot_stand_in_for_another():
    a, b = storage.store_bytes(b"first"), storage.store_bytes(b"second")
    with pytest.raises(Exception):
        storage.decrypt_blob(a, storage.get_blob(b))


def test_unreachable_store_refuses_and_writes_nothing_to_disk(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "mongo_url", "mongodb://127.0.0.1:1/?directConnection=true")
    monkeypatch.setattr(settings, "mongo_timeout_ms", 300)
    mongo.reset()
    try:
        for call in (lambda: storage.store_bytes(PDF), lambda: storage.read_bytes("0" * 32), lambda: storage.delete("0" * 32)):
            with pytest.raises(AppError) as e:
                call()
            assert e.value.status_code == 503
        assert os.listdir(tmp_path) == []
    finally:
        mongo.reset()


def _legacy(folder, plain: bytes) -> str:
    """A file as the old disk storage wrote it."""
    key = storage.store_bytes(plain)
    (folder / f"{key}.bin").write_bytes(storage.get_blob(key))
    storage.delete(key)
    return key


def _referenced(db, key: str, sha: str) -> None:
    user = User(email="owner@example.com", password_hash="x", role="business")
    db.add(user)
    db.commit()
    bp = BusinessProfile(user_id=user.id, name="Synthetic Pvt Ltd", sector="Agritech", business_type="startup",
                         owner_name="Test Owner", owner_cnic="00000-0000000-1", registration_number="REG-0001",
                         description="Synthetic", year_established=2020, funding_sought=1)
    db.add(bp)
    db.commit()
    db.add(VerificationDocument(business_id=bp.id, doc_type="registration", original_filename="d.pdf", storage_key=key,
                                content_type="application/pdf", size_bytes=len(PDF), sha256=sha))
    db.commit()


def test_migration_copies_verifies_and_cleans_only_what_matches(db, tmp_path):
    import hashlib

    key = _legacy(tmp_path, PDF)
    stray = _legacy(tmp_path, b"nothing references this")
    _referenced(db, key, hashlib.sha256(PDF).hexdigest())
    on_disk = (tmp_path / f"{key}.bin").read_bytes()

    assert migrate_files.run("dry-run", tmp_path)["counts"]["document: to copy"] == 1
    assert not storage.exists(key)
    assert migrate_files.run("apply", tmp_path)["counts"]["document: copied"] == 1
    assert migrate_files.run("apply", tmp_path)["counts"]["document: in GridFS, identical"] == 1
    assert storage.get_blob(key) == on_disk and storage.read_bytes(key) == PDF
    assert migrate_files.main(["verify", "--source", str(tmp_path)]) == 0
    with pytest.raises(SystemExit):
        migrate_files.main(["cleanup", "--source", str(tmp_path)])

    assert migrate_files.run("cleanup", tmp_path)["counts"]["document: removed from disk"] == 1
    assert not (tmp_path / f"{key}.bin").exists() and (tmp_path / f"{stray}.bin").exists()
    assert migrate_files.run("verify", tmp_path)["problems"] == 0
    assert db.scalar(select(VerificationDocument.storage_key)) == key


def test_migration_keeps_the_original_when_something_is_wrong(db, tmp_path):
    key = _legacy(tmp_path, PDF)
    _referenced(db, key, "0" * 64)  # the database recorded different content
    out = migrate_files.run("apply", tmp_path)
    assert out["problems"] == 1 and not storage.exists(key)
    assert migrate_files.run("cleanup", tmp_path)["problems"] == 1
    assert (tmp_path / f"{key}.bin").exists()
