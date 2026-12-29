"""Stage an Active Taxpayer List CSV that you downloaded yourself. Activation is a separate admin step.

    python -m scripts.import_atl FILE.csv --release-date 2026-12-01 --note "Downloaded from fbr.gov.pk by ..."
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from app.database.session import SessionLocal
from app.trust import atl


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--release-date", type=date.fromisoformat, required=True)
    ap.add_argument("--note", required=True, help="where and how the file was obtained")
    args = ap.parse_args()
    with SessionLocal() as db:
        try:
            row = atl.import_path(db, args.file, args.release_date, args.note)
        except (atl.AtlError, OSError) as exc:
            print(f"Not imported: {exc}")
            return 1
        print(f"Snapshot {row.id} ({row.status}): {row.row_count} rows, {row.summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
