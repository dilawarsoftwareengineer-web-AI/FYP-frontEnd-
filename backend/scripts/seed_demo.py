"""Seed CLEARLY SYNTHETIC demo data. Never run against production.

Passwords come from the environment (nothing is hard-coded):
  DEMO_ADMIN_PASSWORD, DEMO_BUSINESS_PASSWORD, DEMO_INVESTOR_PASSWORD
Usage (from backend/):  python -m scripts.seed_demo
All names are prefixed "[DEMO]"; CNICs use the obviously fake 00000- prefix.
Trust scores, tiers and recommendations are NOT invented here: they are left
for the verification/ranking/recommendation engines to compute.
"""
from __future__ import annotations

import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.database.models import BusinessProfile, BusinessProfileVersion, FinancialRecord, InvestorProfile, InvestorSector, User  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.security.passwords import hash_password, password_problems  # noqa: E402

BUSINESSES = [
    ("demo.agri@example.com", "[DEMO] Synthetic Agritech", "Agritech", 2021, "startup", "15000000",
     [(2022, "4000000", "35"), (2023, "6500000", "62.5"), (2024, "9000000", "38.46")]),
    ("demo.fin@example.com", "[DEMO] Synthetic Fintech", "Fintech", 2014, "established", "80000000",
     [(2022, "120000000", "8"), (2023, "131000000", "9.17"), (2024, "140000000", "6.87")]),
    ("demo.health@example.com", "[DEMO] Synthetic Healthtech", "Healthtech", 2023, "startup", "5000000",
     [(2024, "1200000", None)]),
]
INVESTORS = [
    ("demo.investor1@example.com", "[DEMO] Synthetic Angel", ["Agritech", "Healthtech"], ["early"], "1000000", "20000000"),
    ("demo.investor2@example.com", "[DEMO] Synthetic Growth Fund", ["Fintech", "E-commerce"], ["growth", "established"], "20000000", "200000000"),
]


def _pw(var: str) -> str:
    pw = os.environ.get(var)
    if not pw or password_problems(pw):
        sys.exit(f"Set {var} to a strong password (8+ chars, upper, lower, digit) before seeding.")
    return pw


def _user(db, email, role, pw):
    u = db.scalar(select(User).where(User.email == email))
    if u:
        return u, False
    u = User(email=email, password_hash=hash_password(pw), role=role)
    db.add(u)
    db.flush()
    return u, True


def main() -> None:
    if settings.environment == "production":
        sys.exit("Refusing to seed demo data in production.")
    admin_pw, biz_pw, inv_pw = _pw("DEMO_ADMIN_PASSWORD"), _pw("DEMO_BUSINESS_PASSWORD"), _pw("DEMO_INVESTOR_PASSWORD")
    db = SessionLocal()
    try:
        _user(db, "demo.admin@example.com", "admin", admin_pw)
        for i, (email, name, sector, year, btype, ask, fins) in enumerate(BUSINESSES, start=1):
            u, created = _user(db, email, "business", biz_pw)
            if not created:
                continue
            bp = BusinessProfile(user_id=u.id, name=name, owner_name="[DEMO] Owner", owner_cnic=f"00000-000000{i}-{i}",
                                 registration_number=f"DEMO-{i:04d}", sector=sector, description="Synthetic demo record, not a real company.",
                                 year_established=year, funding_sought=Decimal(ask), business_type=btype, badge="not_verified")
            db.add(bp)
            db.flush()
            for y, rev, growth in fins:
                db.add(FinancialRecord(business_id=bp.id, year=y, revenue=Decimal(rev), growth_rate=Decimal(growth) if growth else None,
                                       monthly_expenses=Decimal("300000") if btype == "startup" else None,
                                       cash_balance=Decimal("3600000") if btype == "startup" else None))
            db.add(BusinessProfileVersion(business_id=bp.id, version_number=1, snapshot={"name": name, "sector": sector}, changed_fields=["created"]))
        for email, name, sectors, stages, tmin, tmax in INVESTORS:
            u, created = _user(db, email, "investor", inv_pw)
            if not created:
                continue
            ip = InvestorProfile(user_id=u.id, display_name=name, stages=stages, ticket_min=Decimal(tmin), ticket_max=Decimal(tmax),
                                 bio="Synthetic demo investor.")
            ip.sectors = [InvestorSector(sector=s) for s in sectors]
            db.add(ip)
        db.commit()
        print("Seeded synthetic demo data (accounts: demo.*@example.com). Run verification/ranking to compute scores.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
