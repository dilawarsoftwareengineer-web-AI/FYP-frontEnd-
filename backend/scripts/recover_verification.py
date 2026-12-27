"""Recover verification uploads that never got processed.

Run from backend/:
    python -m scripts.recover_verification            # dry run: report only, writes nothing
    python -m scripts.recover_verification --apply    # queue the missing jobs and admin alerts

A submission is stalled when it is the newest file of its category, is still "uploaded" or
"processing" after --min-age-minutes, has no admin decision, and its business has no queued or
running verification job. Replaced, removed and reviewed files are never touched. Applying
queues one job per affected business and alerts only the administrators who never received an
alert for that business since the upload, so running it again changes nothing. Files, decisions
and history are left as they are, and nothing is approved. Output holds ids only.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import BusinessProfile, Notification, User, VerificationDocument
from app.database.session import SessionLocal
from app.jobs import service as jobs
from app.notifications.service import notify
from app.verification import documents as catalogue
from app.verification import service as verification

STALLED_STATUSES = ("uploaded", "processing")


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def find_stalled(db: Session, min_age: timedelta) -> dict[int, list[VerificationDocument]]:
    cutoff = datetime.now(timezone.utc) - min_age
    found: dict[int, list[VerificationDocument]] = {}
    business_ids = db.scalars(select(VerificationDocument.business_id).where(
        VerificationDocument.status.in_(STALLED_STATUSES), VerificationDocument.removed_at.is_(None)).distinct()).all()
    for business_id in sorted(business_ids):
        if jobs.active_job(db, "verification", business_id) is not None:
            continue
        docs = [d for d in verification.latest_documents(db, business_id).values()
                if d.status in STALLED_STATUSES and d.review_status is None and _utc(d.uploaded_at) <= cutoff]
        if docs:
            found[business_id] = sorted(docs, key=lambda d: d.id)
    return found


def _admins_without_alert(db: Session, business_id: int, since: datetime) -> list[int]:
    link = f"/dashboard/admin/verification?business={business_id}"
    out = []
    for admin_id in db.scalars(select(User.id).where(User.role == "admin", User.is_active.is_(True))).all():
        sent = db.scalars(select(Notification.created_at).where(Notification.user_id == admin_id,
                                                                Notification.link == link)).all()
        if not any(_utc(at) >= _utc(since) - timedelta(seconds=5) for at in sent):
            out.append(admin_id)
    return out


def recover(db: Session, min_age: timedelta = timedelta(minutes=10), apply: bool = False) -> dict:
    items = []
    for business_id, docs in find_stalled(db, min_age).items():
        newest = max(docs, key=lambda d: (_utc(d.uploaded_at), d.id))
        missing = _admins_without_alert(db, business_id, newest.uploaded_at)
        item = {"business_id": business_id, "document_ids": [d.id for d in docs], "jobs_to_queue": 1,
                "alerts_to_send": len(missing)}
        if apply:
            name = db.get(BusinessProfile, business_id).name
            labels = ", ".join(catalogue.LABELS[d.doc_type] for d in docs)
            for admin_id in missing:
                notify(db, admin_id, "verification", "A document is waiting for review",
                       f"{name} submitted: {labels}.", f"/dashboard/admin/verification?business={business_id}")
            db.commit()
            item["job_id"] = jobs.enqueue_verification(db, business_id).id
        items.append(item)
    return {"mode": "apply" if apply else "dry-run", "businesses": len(items),
            "documents": sum(len(i["document_ids"]) for i in items), "items": items}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="queue jobs and alerts (default: report only)")
    ap.add_argument("--min-age-minutes", type=int, default=10)
    args = ap.parse_args(argv)
    with SessionLocal() as db:
        print(json.dumps(recover(db, timedelta(minutes=args.min_age_minutes), args.apply), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
