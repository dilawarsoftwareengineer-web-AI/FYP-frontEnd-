"""What TS-2 would give each business, beside what it has today. Reads only.

Run from backend/:
    python -m scripts.compare_trust_policies              # table and summary
    python -m scripts.compare_trust_policies --json       # the same as JSON

Nothing is written: no assessment is stored and no live score, badge or tier is changed, whether or
not the preview is switched on. Output holds business ids only. Rolling back the preview is setting
TRUST_POLICY_TS2=off; this command needs no rollback.
"""
from __future__ import annotations

import argparse
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import BusinessProfile
from app.database.session import SessionLocal
from app.trust import service, ts2


def compare(db: Session) -> dict:
    rows = []
    for bp in db.scalars(select(BusinessProfile).order_by(BusinessProfile.id)).all():
        new = ts2.evaluate(service.collect(db, bp))
        rows.append({"business_id": bp.id, "live_score": bp.trust_score, "live_badge": bp.badge, "live_tier": bp.tier,
                     "ts2_score": new["published"], "ts2_badge": new["badge"], "documents": new["d"], "secp": new["s"],
                     "ratings": new["r"], "reasons": new["blockers"]})
    verified = [r for r in rows if r["live_badge"] == "verified"]
    return {"policy_version": ts2.POLICY_VERSION, "businesses": rows, "summary": {
        "total": len(rows),
        "verified_now": len(verified),
        "verified_under_ts2": sum(r["ts2_badge"] == "verified" for r in rows),
        "would_lose_verified": sum(r["ts2_badge"] != "verified" for r in verified),
        "would_lose_tier": sum(r["live_tier"] is not None and r["ts2_badge"] != "verified" for r in rows)}}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    with SessionLocal() as db:
        report = compare(db)
        db.rollback()
    if args.json:
        print(json.dumps(report, indent=1))
        return
    print(f"{'business':>8}  {'live':<18} {'TS-2':<18} first reason")
    for r in report["businesses"]:
        live = f"{r['live_score'] if r['live_score'] is not None else '-'} {r['live_badge']}"
        new = f"{r['ts2_score'] if r['ts2_score'] is not None else '-'} {r['ts2_badge']}"
        print(f"{r['business_id']:>8}  {live:<18} {new:<18} {(r['reasons'] or [''])[0]}")
    print("; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in report["summary"].items()))


if __name__ == "__main__":
    main()
