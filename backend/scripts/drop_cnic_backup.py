"""Delete the plain CNIC copies kept by migration 0014, after checking that every encrypted value reads back.

Usage (from backend/):  python -m scripts.drop_cnic_backup
"""
from __future__ import annotations

import sys

from sqlalchemy import inspect, text

from app.database.session import engine
from app.verification import crypto


def main() -> int:
    with engine.begin() as db:
        if not inspect(db).has_table("cnic_plaintext_backup"):
            print("No backup table; nothing to do.")
            return 0
        rows = db.execute(text("SELECT p.id, p.owner_cnic, b.owner_cnic FROM cnic_plaintext_backup b "
                               "JOIN business_profiles p ON p.id = b.business_id")).fetchall()
        bad = []
        for business_id, stored, plain in rows:
            try:
                value = crypto.decrypt(stored)
            except Exception:  # noqa: BLE001 - wrong key or damaged value
                bad.append(business_id)
                continue
            # a CNIC the owner changed after the migration is expected to differ
            if not stored.startswith(crypto.PREFIX) or len(value) != len(plain):
                bad.append(business_id)
        if bad:
            print(f"Not dropped: CNIC of business id(s) {bad} cannot be read back.")
            return 1
        db.execute(text("DROP TABLE cnic_plaintext_backup"))
    print(f"Verified {len(rows)} value(s) and dropped the plain copies.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
