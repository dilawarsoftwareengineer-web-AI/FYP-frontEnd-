"""One-time move of the old encrypted upload folder into MongoDB GridFS.

    python -m scripts.migrate_files dry-run --source DIR
    python -m scripts.migrate_files apply   --source DIR --manifest OUT.json
    python -m scripts.migrate_files verify  --source DIR
    python -m scripts.migrate_files cleanup --source DIR --confirm

The encrypted bytes are copied unchanged under the same key, so no database row changes. ``apply`` can be
repeated: a file already in GridFS with identical bytes is skipped. ``cleanup`` deletes a disk file only
after comparing it with its GridFS copy in the same run; files nothing references are never deleted.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

from sqlalchemy import select

from app.core.errors import AppError
from app.database.models import VerificationDocument
from app.database.session import SessionLocal
from app.jobs.models import BackgroundJob
from app.storage import service as storage


def references(db) -> dict[str, tuple[str, str | None]]:
    """key -> (kind, recorded SHA-256 of the plaintext, if PostgreSQL has one)."""
    out: dict[str, tuple[str, str | None]] = {}
    for key, ocr, sha in db.execute(select(VerificationDocument.storage_key, VerificationDocument.ocr_text_ref,
                                           VerificationDocument.sha256)):
        out[key] = ("document", sha)
        if ocr:
            out[ocr] = ("ocr_text", None)
    for (result,) in db.execute(select(BackgroundJob.result)):
        if result and result.get("storage_key"):
            out[result["storage_key"]] = ("report", result.get("sha256"))
    return out


def inspect(source: Path, key: str, sha: str | None) -> tuple[str, bytes | None]:
    """(problem or "", disk bytes)."""
    path = source / f"{key}.bin"
    if not path.is_file():
        return "missing on disk", None
    blob = path.read_bytes()
    try:
        plain = storage.decrypt_blob(key, blob)
    except Exception:  # noqa: BLE001 - wrong key or damaged file: keep it and report
        return "cannot be decrypted", blob
    if sha and hashlib.sha256(plain).hexdigest() != sha:
        return "checksum differs from the database", blob
    return "", blob


def stored(key: str) -> bytes | None:
    try:
        return storage.get_blob(key)
    except AppError as exc:
        if exc.status_code == 404:
            return None
        raise


def run(mode: str, source: Path) -> dict:
    with SessionLocal() as db:
        refs = references(db)
    on_disk = {p.stem for p in source.glob("*.bin")}
    counts: collections.Counter = collections.Counter()
    items = []
    for key, (kind, sha) in sorted(refs.items()):
        problem, blob = inspect(source, key, sha)
        copy = stored(key)
        if problem == "missing on disk" and copy is not None:  # already moved and cleaned up
            state = "in GridFS only"
        elif problem:
            state = problem
        elif copy == blob:
            state = "in GridFS, identical"
        elif copy is not None:
            state = "CONFLICT: GridFS holds different bytes"
        elif mode == "apply":
            storage.put_blob(key, blob)  # reads back and compares before returning
            state = "copied"
        else:
            state = "to copy"
        if mode == "cleanup" and state == "in GridFS, identical":
            (source / f"{key}.bin").unlink()
            state = "removed from disk"
        counts[f"{kind}: {state}"] += 1
        items.append({"key": key, "kind": kind, "state": state, "bytes": len(blob) if blob else None})
    for key in sorted(on_disk - set(refs)):
        counts["unreferenced: left on disk"] += 1
        items.append({"key": key, "kind": "unreferenced", "state": "left on disk", "bytes": None})
    ok = ("in GridFS, identical", "copied", "in GridFS only", "removed from disk", "to copy", "left on disk")
    return {"mode": mode, "referenced": len(refs), "on_disk": len(on_disk), "counts": dict(counts),
            "problems": sum(i["state"] not in ok for i in items), "items": items}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["dry-run", "apply", "verify", "cleanup"])
    ap.add_argument("--source", type=Path, required=True, help="the old STORAGE_DIR")
    ap.add_argument("--manifest", type=Path, help="write per-file results here (keep it out of Git)")
    ap.add_argument("--confirm", action="store_true", help="required by cleanup")
    args = ap.parse_args(argv)
    if not args.source.is_dir():
        ap.error(f"{args.source} is not a directory")
    if args.mode == "cleanup" and not args.confirm:
        ap.error("cleanup deletes files: add --confirm")
    result = run(args.mode, args.source)
    if args.manifest:
        args.manifest.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "items"}, indent=1))
    pending = args.mode == "verify" and any(i["state"] == "to copy" for i in result["items"])
    return 1 if result["problems"] or pending else 0


if __name__ == "__main__":
    sys.exit(main())
