"""Migration 0014 encrypts existing CNICs, keeps a copy, and can be reversed."""
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

BACKEND = Path(__file__).resolve().parents[2]


def run(url, *args):
    done = subprocess.run([sys.executable, "-m", *args], cwd=BACKEND, env={**os.environ, "DATABASE_URL": url},
                          capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def test_existing_cnic_is_encrypted_kept_and_restorable(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    run(url, "alembic", "upgrade", "0011_documents")
    engine = create_engine(url)
    plain = "00000-1111111-1"
    with engine.begin() as db:
        db.execute(text("INSERT INTO users (email, password_hash, role, is_active, token_version, created_at, updated_at) "
                        "VALUES ('m@example.com','x','business',1,0,'2026-01-01','2026-01-01')"))
        db.execute(text("INSERT INTO business_profiles (user_id, name, owner_cnic, sector, year_established, funding_sought, "
                        "business_type, badge, rating_count, created_at, updated_at) VALUES "
                        "(1,'Fixture Co',:c,'retail',2020,1000,'startup','not_verified',0,'2026-01-01','2026-01-01')"), {"c": plain})
        db.execute(text("INSERT INTO business_profile_versions (business_id, version_number, snapshot, changed_fields, saved_at) "
                        "VALUES (1,1,:s,'[]','2026-01-01')"), {"s": '{"owner_cnic": "%s"}' % plain})

    def value(sql):
        with engine.connect() as db:
            return db.execute(text(sql)).scalar()

    run(url, "alembic", "upgrade", "head")
    assert value("SELECT owner_cnic FROM business_profiles").startswith("enc1:")
    assert plain not in value("SELECT snapshot FROM business_profile_versions")
    assert value("SELECT owner_cnic FROM cnic_plaintext_backup") == plain
    assert value("SELECT count(*) FROM identifier_digests") == 1

    run(url, "alembic", "downgrade", "0011_documents")
    assert value("SELECT owner_cnic FROM business_profiles") == plain

    run(url, "alembic", "upgrade", "head")
    assert "dropped" in run(url, "scripts.drop_cnic_backup")
    assert value("SELECT count(*) FROM sqlite_master WHERE name='cnic_plaintext_backup'") == 0
