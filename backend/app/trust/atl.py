"""Import and look up FBR's income-tax Active Taxpayer List from a file an administrator obtained.

Nothing is fetched from FBR. **The column layout of a real release has not been verified**: the parser
reads a CSV with an NTN or registration-number column and an optional name column, and refuses anything
else. A hit means "on that release"; it is not proof of registration, compliance or ownership, and a
miss is not evidence of fraud.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from datetime import date
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models import utcnow
from app.trust.models import AtlEntry, AtlSnapshot
from app.verification import checks, crypto

PARSER_VERSION = "csv-fixture-1"
ID_COLUMNS = ("ntn", "registration_no", "ntn_cnic", "ntn/cnic")
NAME_COLUMNS = ("name", "business_name", "taxpayer_name")
MAX_REJECTED_SHARE = 0.05
BATCH = 5000


class AtlError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _digest(identifier: str) -> str | None:
    number = re.sub(r"[\s-]", "", identifier or "")
    if not number.isascii() or not number.isdigit():
        return None
    if len(number) in (7, 8):
        return crypto.digest("ntn", number)
    return crypto.digest("cnic", number) if len(number) == 13 else None


def _sha(stream: BinaryIO) -> str:
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1 << 20), b""):
        h.update(chunk)
    stream.seek(0)
    return h.hexdigest()


def import_file(db: Session, stream: BinaryIO, release_date: date, note: str, actor_id: int | None) -> AtlSnapshot:
    """Load a release as "staged". Importing identical bytes again returns the existing snapshot."""
    if release_date > date.today():
        raise AtlError("future_release", "The release date cannot be in the future")
    sha = _sha(stream)
    existing = db.scalar(select(AtlSnapshot).where(AtlSnapshot.sha256 == sha))
    if existing is not None:
        return existing
    text = io.TextIOWrapper(stream, encoding="utf-8-sig", newline="")
    try:
        rows = csv.reader(text, strict=True)
        header = [c.strip().lower().replace(" ", "_") for c in next(rows, [])]
        if header and header[0].startswith("<"):
            raise AtlError("not_a_list", "This is a web page, not a taxpayer list")
        id_at = next((i for i, c in enumerate(header) if c in ID_COLUMNS), None)
        name_at = next((i for i, c in enumerate(header) if c in NAME_COLUMNS), None)
        if id_at is None:
            raise AtlError("unsupported_schema", "The file needs a column named NTN or REGISTRATION_NO")
        snapshot = AtlSnapshot(release_date=release_date, sha256=sha, parser_version=PARSER_VERSION,
                               acquisition_note=note, row_count=0, imported_by=actor_id)
        db.add(snapshot)
        db.flush()
        seen: dict[str, str] = {}
        batch: list[dict] = []
        bad = {"bad_identifier": 0, "wrong_column_count": 0}
        conflicts = 0
        for row in rows:
            if not any(c.strip() for c in row):
                continue
            if len(row) != len(header):
                bad["wrong_column_count"] += 1
                continue
            digest = _digest(row[id_at])
            if digest is None:
                bad["bad_identifier"] += 1
                continue
            name = row[name_at].strip()[:200] if name_at is not None else ""
            if digest in seen:
                conflicts += checks.name_key(seen[digest]) != checks.name_key(name)
                continue
            seen[digest] = name
            batch.append({"snapshot_id": snapshot.id, "digest": digest, "name": name or None})
            if len(batch) >= BATCH:
                db.execute(insert(AtlEntry), batch)
                batch.clear()
        if batch:
            db.execute(insert(AtlEntry), batch)
    except (UnicodeDecodeError, csv.Error) as exc:
        db.rollback()
        raise AtlError("unreadable_file", "The file is not a complete UTF-8 CSV") from exc
    except AtlError:
        db.rollback()
        raise
    finally:
        text.detach()
    rejected = sum(bad.values())
    if not seen or rejected > MAX_REJECTED_SHARE * (rejected + len(seen)):
        db.rollback()
        raise AtlError("too_many_bad_rows", f"{rejected} rows could not be read and {len(seen)} could; nothing was imported")
    snapshot.row_count = len(seen)
    snapshot.summary = {"rejected": bad, "conflicting_duplicates": conflicts, "has_names": name_at is not None}
    db.commit()
    return snapshot


def active(db: Session) -> AtlSnapshot | None:
    return db.scalar(select(AtlSnapshot).where(AtlSnapshot.status == "active"))


def activate(db: Session, snapshot_id: int, review: str, actor_id: int | None, allow_regression: bool = False) -> AtlSnapshot:
    """Make a release current after a person has checked where it came from. Also used to roll back."""
    snapshot = db.get(AtlSnapshot, snapshot_id)
    if snapshot is None:
        raise AtlError("not_found", "No such snapshot")
    current = active(db)
    if current is not None and current.id == snapshot.id:
        return snapshot
    if current is not None and not allow_regression:
        if snapshot.release_date < current.release_date:
            raise AtlError("older_release", "This release is older than the active one; confirm a rollback to use it")
        if snapshot.row_count < current.row_count / 2:
            raise AtlError("much_smaller", "This release has under half the rows of the active one; confirm to use it")
    db.execute(update(AtlSnapshot).where(AtlSnapshot.status == "active").values(status="retired"))
    snapshot.status, snapshot.activated_by, snapshot.activated_at = "active", actor_id, utcnow()
    snapshot.provenance_review = review
    db.commit()
    return snapshot


def discard(db: Session, snapshot_id: int) -> None:
    snapshot = db.get(AtlSnapshot, snapshot_id)
    if snapshot is None or snapshot.status == "active":
        raise AtlError("not_discardable", "Only a staged or retired snapshot can be removed")
    db.execute(delete(AtlEntry).where(AtlEntry.snapshot_id == snapshot.id))
    db.delete(snapshot)
    db.commit()


def lookup(db: Session, identifier: str | None, name: str | None = None, today: date | None = None) -> dict:
    """MATCHED | MISMATCHED | NOT_FOUND | INCONCLUSIVE (stale list) | PROVIDER_UNAVAILABLE | NOT_RUN."""
    out = {"provider": "fbr_atl", "source_kind": "local_dataset", "status": "NOT_RUN", "release_date": None,
           "stale": None, "listed": None, "name_comparison": None}
    if settings.fbr_atl_mode == "off":
        return {**out, "status": "PROVIDER_UNAVAILABLE"}
    snapshot = active(db)
    if snapshot is None:
        return {**out, "status": "PROVIDER_UNAVAILABLE"}
    age = ((today or date.today()) - snapshot.release_date).days
    out.update(release_date=snapshot.release_date.isoformat(), stale=age > settings.fbr_atl_max_age_days,
               snapshot_id=snapshot.id)
    digest = _digest(identifier or "")
    if digest is None:
        return out
    entry = db.scalar(select(AtlEntry).where(AtlEntry.snapshot_id == snapshot.id, AtlEntry.digest == digest))
    out["listed"] = entry is not None
    status = "NOT_FOUND"
    if entry is not None:
        status = "MATCHED"
        out["name_comparison"] = "not_available"
        if entry.name and name:
            same = checks.name_score(name, entry.name) >= checks.threshold()
            out["name_comparison"], status = ("matches", "MATCHED") if same else ("differs", "MISMATCHED")
    out["status"] = "INCONCLUSIVE" if out["stale"] else status
    return out


def summary_of(s: AtlSnapshot) -> dict:
    return {"id": s.id, "release_date": s.release_date.isoformat(), "status": s.status, "rows": s.row_count,
            "summary": s.summary, "parser_version": s.parser_version, "acquisition_note": s.acquisition_note,
            "provenance_review": s.provenance_review, "imported_at": s.imported_at.isoformat(),
            "activated_at": s.activated_at.isoformat() if s.activated_at else None, "sha256": s.sha256[:12]}


def import_path(db: Session, path: Path, release_date: date, note: str, actor_id: int | None = None) -> AtlSnapshot:
    with path.open("rb") as stream:
        return import_file(db, stream, release_date, note, actor_id)
