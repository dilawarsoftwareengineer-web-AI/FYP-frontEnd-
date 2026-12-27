# Test results, 2026-12-27

Branch `feature/ui-redesign` (base commit `df5b79d` plus the chat redesign). Windows 10, one laptop.
Demo stack: production frontend build on port 3100, FastAPI on 8100, a scratch SQLite **test database** with synthetic `[DEMO]` data. No real user data.

Anything not listed under "Results" was **not run** or is **not verified**.

## Results

| What | Command | Result |
| --- | --- | --- |
| Backend tests (temporary SQLite databases) | `python -m pytest tests -q -p no:cacheprovider` (14:30 to 14:53) | 823 passed, 2 skipped |
| Frontend unit tests | `vitest run` (Node 24) | 81 passed, 14 files |
| Type check | `tsc --noEmit` | no errors |
| Lint | `eslint .` | 0 errors, 6 warnings |
| Production build | `next build` | passed |
| End to end, Chromium | `playwright test` | 80 passed, 1 skipped |
| End to end, Firefox 159 | `playwright test` | 80 passed, 1 skipped |
| End to end, WebKit 27.2, default 60 s limit | `playwright test` | 75 passed, **2 failed**, 1 skipped, 3 not run |
| WebKit rerun of the failed groups | `playwright test 03-messaging --timeout=180000`, `playwright test 06-responsive --grep dashboard --timeout=180000` | 5 passed, 6 passed |
| Chat screens at 390, 768, 1440 px, light and dark | scripted Chromium screenshots of list, lock, reset warning, thread | no sideways page scroll, no console errors |

The skipped end-to-end test needs a real sample document for OCR. Both WebKit failures were the 60-second test limit: one while the chat key was still being derived, one while taking full-page screenshots. WebKit on Windows is **not** Safari.

## Message delivery time (SRS NFR-P4: within 2 s)

Method: two signed-in browser contexts with the same conversation open and unlocked, on one machine. Time from the Send click in one to the text appearing in the other page (MutationObserver), 30 messages per browser, alternating direction. It covers encryption, WebSocket, database write, decryption and rendering. Run at 14:53.

| Browser | Median | 95th percentile | Maximum | Over 2 s |
| --- | --- | --- | --- | --- |
| Chromium | 53 ms | 72 ms | 74 ms | 0 of 30 |
| Firefox | 121 ms | 185 ms | 198 ms | 0 of 30 |
| WebKit | 806 ms | 1379 ms | 1730 ms | 0 of 30 |

This is **localhost, one conversation, SQLite, no load**. It does not show the target is met over a real network, on phones, on PostgreSQL or with many users.

## Chat encryption limits

- A forgotten passphrase cannot be recovered; after creating a new key, earlier messages can no longer be read.
- No forward secrecy: one long-lived key per account.
- The server distributes public keys; users can compare the security code.

## Not run or not verified

Real Safari, real phones and tablets; a staging or deployed server; load or concurrency tests; PostgreSQL, Docker and CI on this date; automated accessibility or contrast audit; OCR with real documents; model training or evaluation; server logs inspected for message text (FT-28); the unread marker clearing observed in the browser (FT-29). Requirement rows not updated on this date keep their earlier status.

V1 is the **Production** model; V2 and V3 are **Experimental**.

## Where documents and code disagree

1. `docs/ARCHITECTURE_DECISIONS.md` TBD-5 and the SRS provisional choice describe server-side encryption; the code is end-to-end. A dated note was added.
2. `docs/REQUIREMENTS_TRACEABILITY_MATRIX.csv` mostly says planned or not verified; `docs/TRACEABILITY.md` says it supersedes it and marks items complete.
3. `docs/CONTRACT.md` API-19 describes a `{ciphertext}` frame; the code sends `{type: "message", e2e}`.
4. The overview checklist says "at least three verification documents" (any three types); the Verified badge needs registration, NTN and CNIC; the CNIC card says "Required where applicable"; the verification page has seven sections.
5. The frontend sector list does not match stored values or the model's list (for example "Healthcare" and "healthtech").
6. On SQLite the API returns times without a time zone, so the browser reads UTC as local time: chat times and "x h ago" were 5 hours off in Pakistan. Docker uses PostgreSQL; behaviour there is not verified. Backend issue, not changed.
7. The conversation API sends no message preview, so the list shows "Encrypted message".
8. `docs/design/DESIGN_SPEC.md` (navy sidebar, pill buttons) differs from the redesigned screens.
9. `reports/comparison_reports/EXISTING_MODEL_PRESERVATION_REPORT.md` says the V1 file is identical "before V3". The file on this branch differs in bytes from the one on `main` (fitted values compared today: identical).
10. Businesses that are not verified get a 403 on investor pages (rule BR-7); the screen explains it and the browser still logs it.
