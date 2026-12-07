"""Scheduled data-retention job (NFR-PR1, SDS 4.4/4.6).

Run daily (cron / container scheduler), from backend/:
    python -m scripts.purge_data            # process deletion requests, purge old audit rows, sweep orphan files
    python -m scripts.purge_data --dry-run  # report what is pending only
Exit code 1 if any deletion request failed, so the scheduler alerts.
"""
from __future__ import annotations

import argparse
import json
import sys

from sqlalchemy import func, select

from app.database.models import AccountDeletionRequest
from app.database.session import SessionLocal
from app.security import privacy


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--orphan-min-age-hours", type=int, default=24)
    args = ap.parse_args(argv)
    with SessionLocal() as db:
        if args.dry_run:
            n = db.scalar(select(func.count()).select_from(AccountDeletionRequest).where(AccountDeletionRequest.status == "pending"))
            print(json.dumps({"pending_deletion_requests": n}))
            return 0
        result = privacy.run_retention(db, args.orphan_min_age_hours)
    print(json.dumps(result))
    return 1 if result["deletion_requests"]["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
