"""Seed CLEARLY SYNTHETIC demo data, then drive the REAL application flow. Never run against production.

Passwords come from the environment (nothing is hard-coded):
  DEMO_ADMIN_PASSWORD, DEMO_BUSINESS_PASSWORD, DEMO_INVESTOR_PASSWORD
Usage (from backend/, after `alembic upgrade head`):
  python -m scripts.seed_demo              # accounts + profiles + financial history only
  python -m scripts.seed_demo --pipeline   # ...then run the real flow through the HTTP API (needs Tesseract)

All names are prefixed "[DEMO]"; CNICs use the obviously fake 00000- prefix; documents are
stamped "SYNTHETIC TEST DOCUMENT - NOT VALID".

Nothing here writes a trust score, badge, tier or recommendation. With --pipeline the script
logs in as each demo user via the real FastAPI app (in-process TestClient, same routers, CSRF and
role checks as production) and:
  1. uploads synthetic documents (POST /api/documents) and runs Algorithm 2
     (POST /api/verification/recompute) -> OCR, field matching, Trust Score, badge, re-tiering;
  2. asks the recommendation engine for each investor (GET /api/recommendations);
  3. opens conversations between matched parties and exchanges messages (BR-8 enforced);
  4. submits investor ratings/reviews (pending), then the admin approves them (moderation queue).
Every printed score is whatever the engines returned.
"""
from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.database.models import BusinessProfile, BusinessProfileVersion, FinancialRecord, InvestorProfile, InvestorSector, User  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.security.passwords import hash_password, password_problems  # noqa: E402
from scripts import chat_crypto  # noqa: E402

# Fictional businesses. "docs" = which synthetic documents the pipeline uploads: the Healthtech
# business deliberately uploads only two, so the real engine leaves it Pending (C < 1).
BUSINESSES = [
    {"email": "demo.agri@example.com", "name": "[DEMO] Synthetic Agritech", "owner": "Demo Owner Agri", "sector": "Agritech",
     "year": 2021, "type": "startup", "ask": "15000000", "city": "Lahore",
     "description": "Synthetic demo record, not a real company. Precision irrigation sensors for smallholder farms.",
     "fins": [(2021, "1500000", None, "-20"), (2022, "4000000", "166.67", "-5"), (2023, "6500000", "62.5", "4"),
              (2024, "9000000", "38.46", "9")],
     "docs": ("registration", "tax", "cnic")},
    {"email": "demo.fin@example.com", "name": "[DEMO] Synthetic Fintech", "owner": "Demo Owner Fin", "sector": "Fintech",
     "year": 2014, "type": "established", "ask": "80000000", "city": "Karachi",
     "description": "Synthetic demo record, not a real company. SME invoice financing and digital payments.",
     "fins": [(2021, "111000000", None, "11"), (2022, "120000000", "8.11", "12"), (2023, "131000000", "9.17", "13.5"),
              (2024, "140000000", "6.87", "14")],
     "docs": ("registration", "tax", "cnic")},
    {"email": "demo.health@example.com", "name": "[DEMO] Synthetic Healthtech", "owner": "Demo Owner Health", "sector": "Healthtech",
     "year": 2023, "type": "startup", "ask": "5000000", "city": "Islamabad",
     "description": "Synthetic demo record, not a real company. Telemedicine booking for rural clinics.",
     "fins": [(2024, "1200000", None, "-35")],
     "docs": ("registration", "tax")},
]
INVESTORS = [
    {"email": "demo.investor1@example.com", "name": "[DEMO] Synthetic Angel", "sectors": ["Agritech", "Healthtech"], "stages": ["early"],
     "min": "1000000", "max": "20000000", "interest": "agriculture technology, irrigation, rural health"},
    {"email": "demo.investor2@example.com", "name": "[DEMO] Synthetic Growth Fund", "sectors": ["Fintech", "E-commerce"],
     "stages": ["growth", "established"], "min": "20000000", "max": "200000000", "interest": "payments, SME lending"},
]
# (investor email, business email, investor message, business reply, stars, review text)
INTERACTIONS = [
    ("demo.investor1@example.com", "demo.agri@example.com",
     "[DEMO] Hello, your irrigation sensor numbers look interesting. Could you share unit economics?",
     "[DEMO] Thanks for reaching out. Happy to share our synthetic unit-economics sheet on a call.",
     4, "[DEMO] Synthetic review: responsive founders, clear financial history."),
    ("demo.investor2@example.com", "demo.fin@example.com",
     "[DEMO] We focus on growth-stage fintech. What is your current loan book size?",
     "[DEMO] Good to meet you. We can walk through the (synthetic) portfolio figures next week.",
     5, "[DEMO] Synthetic review: well-documented, steady revenue growth."),
]


def demo_profile(i: int, b: dict) -> dict:
    """Profile values shared by the DB row and the synthetic documents (fake identifiers)."""
    return {"name": b["name"], "owner_name": b["owner"], "owner_cnic": f"00000-000000{i}-{i}",
            "registration_number": f"DEMO-{i:04d}", "ntn": f"000000{i}-{i}", "year": b["year"]}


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


def seed(admin_pw: str, biz_pw: str, inv_pw: str) -> None:
    db = SessionLocal()
    try:
        _user(db, "demo.admin@example.com", "admin", admin_pw)
        for i, b in enumerate(BUSINESSES, start=1):
            u, created = _user(db, b["email"], "business", biz_pw)
            if not created:
                continue
            p = demo_profile(i, b)
            bp = BusinessProfile(user_id=u.id, name=p["name"], owner_name=p["owner_name"], owner_cnic=p["owner_cnic"],
                                 registration_number=p["registration_number"], sector=b["sector"], description=b["description"],
                                 year_established=b["year"], funding_sought=Decimal(b["ask"]), business_type=b["type"],
                                 city=b["city"], badge="not_verified")
            db.add(bp)
            db.flush()
            startup = b["type"] == "startup"
            for y, rev, growth, margin in b["fins"]:
                db.add(FinancialRecord(business_id=bp.id, year=y, revenue=Decimal(rev),
                                       growth_rate=Decimal(growth) if growth else None, profit_margin=Decimal(margin),
                                       monthly_expenses=Decimal("300000") if startup else None,
                                       cash_balance=Decimal("3600000") if startup else None))
            db.add(BusinessProfileVersion(business_id=bp.id, version_number=1, snapshot={"name": p["name"], "sector": b["sector"]},
                                          changed_fields=["created"]))
        for inv in INVESTORS:
            u, created = _user(db, inv["email"], "investor", inv_pw)
            if not created:
                continue
            ip = InvestorProfile(user_id=u.id, display_name=inv["name"], stages=inv["stages"], ticket_min=Decimal(inv["min"]),
                                 ticket_max=Decimal(inv["max"]), interest_text=inv["interest"], bio="Synthetic demo investor.")
            ip.sectors = [InvestorSector(sector=s) for s in inv["sectors"]]
            db.add(ip)
        db.commit()
        print("Seeded synthetic demo accounts, profiles, preferences and financial history (demo.*@example.com).")
    finally:
        db.close()


# ------------------------------------------------------------------ real flow through the API
class _Session:
    def __init__(self, app, email: str, password: str):
        from fastapi.testclient import TestClient

        self.c = TestClient(app, base_url="https://localhost")  # https: the session cookie is Secure when COOKIE_SECURE=true
        r = self.c.post("/api/auth/login", json={"email": email, "password": password})
        if r.status_code != 200:
            raise SystemExit(f"login failed for {email}: {r.status_code} {r.text}")
        self.csrf = self.c.get("/api/auth/csrf").json()["csrf_token"]

    def call(self, method: str, url: str, ok=(200, 201, 202), **kw):
        r = self.c.request(method, url, headers={settings.csrf_header_name: self.csrf}, **kw)
        if r.status_code not in ok:
            raise SystemExit(f"{method} {url} -> {r.status_code} {r.text}")
        return r.json()


def _chat_identity(session: "_Session", passphrase: str):
    """(user id, private key, public key) for a demo account, creating the key on first use."""
    stored = session.call("GET", "/api/chat-keys/me")
    if stored["exists"]:
        private, public = chat_crypto.unwrap(passphrase, stored), stored["public_key"]
    else:
        private, body = chat_crypto.new_identity(passphrase)
        session.call("PUT", "/api/chat-keys/me", json=body)
        public = body["public_key"]
    return session.call("GET", "/api/auth/me")["user_id"], private, public


def run_pipeline(admin_pw: str, biz_pw: str, inv_pw: str) -> None:
    from app.main import app
    from app.verification import engine
    from scripts.demo_documents import render_png

    if not engine.ocr_engines().get("tesseract"):
        raise SystemExit("Tesseract is not available here; run --pipeline inside the backend Docker image (see docs/demo/DEMO_GUIDE.md).")
    users = {}
    print("\n== Verification (Algorithm 2, real OCR) ==")
    for i, b in enumerate(BUSINESSES, start=1):
        s = users[b["email"]] = _Session(app, b["email"], biz_pw)
        st = s.call("GET", "/api/verification/status")
        have = {d["doc_type"] for d in st["documents"]}
        p = demo_profile(i, b)
        for doc_type in b["docs"]:
            if doc_type in have:
                continue
            s.call("POST", "/api/documents", data={"doc_type": doc_type},
                   files={"file": (f"SYNTHETIC_DEMO{i}_{doc_type}.png", render_png(doc_type, p), "image/png")})
        res = s.call("POST", "/api/verification/recompute")
        print(f"{b['name']}: trust_score={res['trust_score']} badge={res['badge']} tier={res.get('tier')} "
              f"components={res['components']} readable={res['readable']}")

    print("\n== Recommendations (Algorithm 1) ==")
    for inv in INVESTORS:
        s = users[inv["email"]] = _Session(app, inv["email"], inv_pw)
        recs = s.call("GET", "/api/recommendations")
        print(f"{inv['name']}: {recs['total']} recommendation(s)")
        for r in recs["items"]:
            print(f"   {r['name']} score={r['score']} tier={r['tier']}")

    print("\n== Conversations and reviews ==")
    db = SessionLocal()
    try:
        ids = {u.email: u.id for u in db.scalars(select(User).where(User.email.like("demo.%@example.com")))}
        bids = {bp.user_id: bp.id for bp in db.scalars(select(BusinessProfile))}
    finally:
        db.close()
    for inv_email, biz_email, msg, reply, stars, text in INTERACTIONS:
        si, sb = users[inv_email], users[biz_email]
        conv = si.call("POST", "/api/conversations", ok=(200, 201, 403), json={"counterpart_id": ids[biz_email]})
        if "conv_id" not in conv:
            print(f"   {inv_email} -> {biz_email}: not matched by the engine, no conversation ({conv.get('error', conv)})")
            continue
        cid = conv["conv_id"]
        # Demo only: each account's chat passphrase is its sign-in password. Real users choose their own.
        inv_id, inv_key, inv_pub = _chat_identity(si, inv_pw)
        biz_id, biz_key, biz_pub = _chat_identity(sb, biz_pw)
        for n, (session, key, mine, peer, sender_id, text) in enumerate(
                ((si, inv_key, inv_pub, biz_pub, inv_id, msg), (sb, biz_key, biz_pub, inv_pub, biz_id, reply)), start=1):
            session.call("POST", f"/api/conversations/{cid}/messages",
                         json={"e2e": chat_crypto.encrypt(key, mine, peer, cid, sender_id, text), "client_msg_id": f"demo-{cid}-{n}"})
        bid = bids[ids[biz_email]]
        mine = si.call("GET", "/api/investors/me/reviews")
        if not any(r.get("business_id") == bid for r in mine.get("items", [])):
            si.call("POST", f"/api/businesses/{bid}/reviews", json={"stars": stars, "text": text})
        print(f"   conversation {cid}: {inv_email} <-> {biz_email}; review submitted ({stars} stars, pending moderation)")

    admin = _Session(app, "demo.admin@example.com", admin_pw)
    for r in admin.call("GET", "/api/admin/moderation", params={"status": "pending"})["items"]:
        admin.call("PATCH", f"/api/admin/moderation/{r['id']}", json={"action": "approve", "reason": "Demo moderation"})
        print(f"   admin approved review {r['id']}")

    print("\n== Final state (computed by the engines) ==")
    for b in BUSINESSES:
        st = users[b["email"]].call("GET", "/api/verification/status")
        print(f"{b['name']}: trust_score={st['trust_score']} badge={st['badge']} tier={st['tier']} "
              f"docs={[(d['doc_type'], d['status']) for d in st['documents']]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pipeline", action="store_true", help="run the real verification/recommendation/messaging/review flow")
    args = ap.parse_args()
    if settings.environment == "production":
        sys.exit("Refusing to seed demo data in production.")
    pws = _pw("DEMO_ADMIN_PASSWORD"), _pw("DEMO_BUSINESS_PASSWORD"), _pw("DEMO_INVESTOR_PASSWORD")
    seed(*pws)
    if args.pipeline:
        run_pipeline(*pws)


if __name__ == "__main__":
    main()
