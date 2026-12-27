"""The evidence-based V3 assessment of one business, from the command line. Reads only.

Run from backend/:
    python -m scripts.assess_business 12
    python -m scripts.assess_business 12 --statement report.pdf --year 2024

It uses the same code as the API but stores nothing. The result is experimental, is not the Trust
Score and gives no combined number.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assessment import service
from app.database.models import BusinessProfile, FinancialRecord
from app.database.session import SessionLocal


def run(db: Session, business_id: int, statement: dict | None = None) -> dict:
    business = db.get(BusinessProfile, business_id)
    if business is None:
        raise SystemExit(f"No business with id {business_id}")
    records = db.scalars(select(FinancialRecord).where(FinancialRecord.business_id == business_id)
                         .order_by(FinancialRecord.year)).all()
    previous = service.latest(db, business_id)
    if statement is None and previous is not None:
        statement = previous.result["document_reliability"]["statement"]
    flags, verified = service.platform_flags(db, business_id)
    return service.build(business, records, statement, flags, verified)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("business_id", type=int)
    parser.add_argument("--statement", type=Path, help="a financial statement PDF to read")
    parser.add_argument("--year", type=int, help="the year the statement ends in")
    args = parser.parse_args(argv)
    if args.statement and not args.year:
        parser.error("--statement needs --year")
    with SessionLocal() as db:
        statement = None
        if args.statement:
            business = db.get(BusinessProfile, args.business_id)
            statement = service.read_statement(args.statement.read_bytes(), args.statement.name, args.year,
                                               business.name if business else "")
        result = run(db, args.business_id, statement)
        db.rollback()
    print(json.dumps(result, indent=1, default=str))


if __name__ == "__main__":
    main()
