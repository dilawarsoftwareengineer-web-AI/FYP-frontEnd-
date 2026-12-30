# VentureBridge progress

Older histories are kept: `docs/redesign/PROGRESS.md` (website redesign), `docs/IMPLEMENTATION_PROGRESS.md`,
`docs/testing/`. This file tracks the storage migration (brief: "PostgreSQL and MongoDB migration", 29 December 2026).

## Documentation task (FYP documents, started 29 December 2026)

Session `770c800c` started it and was shut down during screenshot capture; continued on 30 December.
Output folder: `docs/fyp-submission/`. Storage migration below is paused at commit `78b00da`.
Documents describe `feature/storage-migration`: uploads in GridFS, financial records still in PostgreSQL.

| Step | State |
|---|---|
| Originals backed up with checksums | done (`01_Original_Backup/`) |
| Diagrams, screenshots | done (`05_Diagrams/`, `04_Screenshots/`) |
| SRS/SDS edited in place, new Chapters 7 and 8, Appendix F | done, 161 pages, contents updated, contact sheets checked |
| Final Technical Report | updated (103 pages); some diagrams and unchanged module text not re-checked |
| Scope document | approved text unchanged; status appendix added |
| Test and performance evidence | done; run `20261229T201501Z`: backend 0 failed, one intermittent Chromium check |
| Audit files | done (`07_Documentation_Audit/`) |
| Commit / push | done, 2026-12-30: `7eb4650` on `feature/storage-migration` (also carries `78b00da`); not merged into `main` |

Remaining, needs a person: confirm the elicitation claims and the approved scope version, fill the approval tables
(see `07_Documentation_Audit/Documentation_Changes.md`). Open product defect: DB pool exhausted at 100 users.

## NEXT SESSION — RESUME FROM HERE

Branch `feature/storage-migration` (from `feature/website-redesign` at `20ae4fd`, which is pushed).

1. Read `.verify/gridfs-backend.log` (whole backend suite with GridFS), fix failures, commit.
2. Phase 4: financial records (MongoDB owns them; PostgreSQL table becomes a rebuildable read-only projection
   for search), then OCR results, vision observations, checks and predictions.
3. Phase 6: move every test and script off SQLite (`tests/__init__.py`, suite conftests, `demo_pipeline_docker.sh`,
   `verify_all.py`, `field_inventory.py`, settings validator).
4. Phase 7: rehearse twice on the restored copy (containers `vbmig-pg`, `vbmig-mongo`, volume `vbmig-storage`),
   then cut over the local stack.

Next command: `cd backend && ./.venv/Scripts/python -m pytest -q tests` (needs `vbtest-mongo` on port 27018).

## Phases (storage migration)

| # | Phase | State |
|---|---|---|
| 1 | Discovery and source inventory | done |
| 2 | Backup and restore rehearsal | initial backup restored into throwaway containers: counts match, 64 documents match checksums, 64 OCR files decrypt; final coordinated snapshot still to do |
| 3 | GridFS storage service | written; storage tests pass; full suite running |
| 4 | Financial records, OCR, Qwen observations and predictions in MongoDB | not started |
| 5 | Migration tool (dry-run, apply, resume, verify, cleanup) | files: `backend/scripts/migrate_files.py`, tested; records: not started |
| 6 | Remove SQLite (runtime, tests, config, scripts, CI) | not started |
| 7 | Cutover on the local stack, restart tests | not started |
| 8 | Full tests, documentation, final counts | not started |

## Source inventory (29 December 2026, sanitized)

Environment: local Docker stack `venturebridge` (development/demo). No production environment is known.

| Source | Contents |
|---|---|
| PostgreSQL 15, revision `0015_merge_heads` (code head `0018_atl`) | 13 MB. users 85, business_profiles 31, investor_profiles 30, financial_records 76, predictions 279, verification_documents 64, verification_results 105, recommendations 244, tier_records 210, trust_score_records 62, audit_logs 1218, assistant_messages 30, messages 26, cnic_plaintext_backup 28 (leave untouched) |
| Storage volume `venturebridge_storage` | 128 encrypted `.bin` files, 4.1 MB |
| MongoDB 7 `venturebridge` | audit_logs 1218, app_logs 476, analytics_events 0; no GridFS |
| `backend/venturebridge.db` (SQLite) | every table empty: nothing to transfer |
| `backend/storage_private/` | 1 file on the host, from non-Docker development; the Docker database does not reference it; keep |

## Backups

`backups/storage-migration/20261229-230511-initial/` (ignored by Git): PostgreSQL dump, MongoDB archive, storage
tar, SQLite copy, SHA256SUMS. Taken with the application running, so it is not the final coordinated snapshot.
The encryption key stays in `.env` and is not part of the backup.

## Constraints

- No production change, deployment, volume deletion or `docker compose down -v`.
- Do not run `scripts.drop_cnic_backup`.
- E: has about 3 GB free.

## Phase 3 notes

- `app/storage/service.py`: GridFS bucket `vault`, `_id` = the existing storage key, bytes = the same nonce and
  ciphertext as before, so no database row changes. Writes are read back. No disk fallback (503).
- `MONGO_URL` is required in every environment; `/api/health` reports `degraded` without MongoDB.
- Compose: the upload volume is no longer mounted; `/tmp` and nginx's cache are in memory. The volume
  `venturebridge_storage` itself is kept until cleanup is approved by the gates.
- The application has no profile-picture, logo, banner or chat-attachment upload; uploads are verification
  documents, statements, list imports, plus generated OCR text and PDF reports.
- Ownership of a file is recorded in PostgreSQL (the row that holds its key); no separate asset table was added.
