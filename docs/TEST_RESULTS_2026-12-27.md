# Test results, 2026-12-27

Branch `feature/ui-redesign`, the code merged into `main`. Windows 10, one 8 GB laptop.
Browser tests used a production build on port 3100, FastAPI on 8100 and a scratch SQLite **test database** with synthetic `[DEMO]` data.

Anything not listed under "Results" was **not run** or is **not verified**.

## Results

| What | Command | Result |
| --- | --- | --- |
| Backend tests (temporary SQLite) | `python -m pytest tests -q -p no:cacheprovider` (15:36 to 16:01) | 823 passed, 2 skipped |
| Core and data tests on PostgreSQL 15 | `python -m pytest -q -p tests.data.pg_plugin tests/core tests/data` (16:02 to 16:13) | 155 passed, 1 skipped |
| Frontend unit tests | `vitest run` (Node 24) | 87 passed, 16 files |
| Type check | `tsc --noEmit` | no errors |
| Lint | `eslint .` | 0 errors, 6 warnings |
| Production build | `next build` | passed |
| Docker images | `docker build ./backend`, `docker build .` | both built; frontend served `/login` (200), backend answered `/api/health` |
| Dependency audit (frontend) | `npm audit --audit-level=high --omit=dev` | 0 vulnerabilities |
| End to end, Chromium | `playwright test` (17:23) | 80 passed, 1 skipped |
| End to end, Firefox 159 | `playwright test` (17:11) | 80 passed, 1 skipped |
| End to end, WebKit 27.2 | `playwright test` (17:16) | 80 passed, 1 skipped |
| Chat screens at 390, 768, 1440 px, light and dark | scripted Chromium screenshots of list, lock, reset warning, thread | no sideways page scroll, no console errors |

The skipped end-to-end test needs a real sample document for OCR. WebKit on Windows is **not** Safari.

### Timeouts seen during the day

All were the 60-second per-test limit on this laptop. An earlier WebKit run stopped while a chat key was being derived and while taking full-page screenshots; both passed with a 180-second limit. A later WebKit run timed out once loading a page, and one Chromium run (17 minutes instead of 4, with little free memory) timed out loading `/register`. The final runs above passed with the default limit.

## Message delivery time (SRS NFR-P4: within 2 s)

Method: two signed-in browser contexts with the same conversation open and unlocked, on one machine. Time from the Send click in one to the text appearing in the other page (MutationObserver), 30 messages per browser, alternating direction, in a conversation that already held several hundred messages (the page shows 200). Run at 16:51.

| Browser | Median | 95th percentile | Maximum | Over 2 s |
| --- | --- | --- | --- | --- |
| Chromium | 109 ms | 161 ms | 162 ms | 0 of 30 |
| Firefox | 164 ms | 260 ms | 267 ms | 0 of 30 |
| WebKit | 274 ms | 501 ms | 553 ms | 0 of 30 |

**Failure found and fixed.** At 16:30, before the fix, WebKit's median was 9.2 s with all 30 messages over 2 s: the page decrypted the whole history again for every new message. Each message is now decrypted once per page visit. Opening a long conversation still decrypts up to 200 messages and was not timed.

This is **localhost, one conversation, no load**. It does not show the target is met over a real network, on phones or with many users.

## Database migrations 0011 to 0015

Run on a **copy** of the local PostgreSQL database (79 test accounts) with a throwaway key.

- Upgrade to head, downgrade to `0010_predictions`, upgrade again, downgrade again: all succeeded.
- 28 of 28 CNIC numbers and 25 of 25 copies in profile history were encrypted and decrypted back to the original values. No row count of an existing table changed.
- `alembic check`: the only difference is the intended `cnic_plaintext_backup` table.

## Model file V1

`funding_model_v1.joblib` on the branch had been re-saved by a different Python version (28 bytes differed). `main`'s file was restored (SHA-256 `b32a064a35813d00…`) and the hash recorded in `backend/app/analytics/dual.py` updated to match. On 100,000 generated inputs the two files differ by at most 7e-15, with identical results to 4 decimals and no change of class or risk band. V1 is the **Production** model; V2 and V3 are **Experimental**.

## Chat times

The API stores UTC. On SQLite it returns times without a zone, which the browser read as local time (5 hours off in Pakistan). The frontend now reads such values as UTC (`src/lib/api/time.ts`, unit tested). Checked on screen with SQLite: chat shows local time. PostgreSQL returns `+00:00`, checked on the database copy, and is left unchanged.

## Chat encryption limits

- A forgotten passphrase cannot be recovered; after creating a new key, earlier messages can no longer be read.
- No forward secrecy: one long-lived key per account.
- The server distributes public keys; users can compare the security code.

## Not run or not verified

Real Safari, real phones and tablets; a deployed or staging server; load or concurrency tests; automated accessibility or contrast audit; OCR on real documents; model training or evaluation; server logs inspected for message text (FT-28); the unread marker clearing observed in the browser (FT-29). Requirement rows not updated on this date keep their earlier status.

## Known gaps between documents and code

1. `docs/REQUIREMENTS_TRACEABILITY_MATRIX.csv` mostly says planned or not verified; `docs/TRACEABILITY.md` supersedes it.
2. The frontend sector list does not match stored values or the model's list (for example "Healthcare" and "healthtech").
3. The conversation API sends no message preview, so the list shows "Encrypted message".
4. `docs/design/DESIGN_SPEC.md` (navy sidebar, pill buttons) differs from the redesigned screens.
5. `reports/comparison_reports/EXISTING_MODEL_PRESERVATION_REPORT.md` is a dated record and quotes the V1 hash from before the restore (`0e367739abe4c001`).
6. The API's text for the CNIC section says "Required where applicable"; the screen now says the front image is required for the Verified badge, which is what the scoring does.
7. Businesses that are not verified get a 403 on investor pages (rule BR-7); the screen explains it and the browser still logs it.
