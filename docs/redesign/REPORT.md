# Website redesign: report (29 December 2026)

## What changed
Navy and emerald theme with a light/dark switch, guided setup for both roles, clearer investor feed and business
page, upload progress, reviewer preview and queue filters, assistant panel, Help page. Routes, scoring and
permissions are unchanged. Document checks added alongside: `docs/implementation/DOCUMENT_AI_FBR_SECP.md`.

| Area | Routes changed |
|---|---|
| Public | `/`, `/login`, `/register`, public page layout |
| Business | `/dashboard`, `/dashboard/business-profile`, `/financials`, `/verification` |
| Investor | `/dashboard/investor-profile`, `/recommendations`, `/discover`, `/businesses/[id]` |
| Shared | `/dashboard/messages`, `/assistant`, `/reviews`, new `/dashboard/help` |
| Administrator | `/dashboard/admin/verification`, new `/dashboard/admin/atl` |

Changed files: `git show --stat` on the two commits of this branch.

## Test results
Full check `python scripts/verify_all.py --browsers chromium,firefox,webkit`, run `20261229T125612Z`
(details in `docs/testing/VERIFICATION_SUMMARY.md`, which records that run as **failed**):

| Suite | Full run | Afterwards |
|---|---|---|
| Frontend unit, types, lint, build | 94 passed, clean | |
| Backend SQLite / PostgreSQL | 3275 / 2533 passed, 1 failed each | missing escalation field rule added; its 25 tests pass; full suite not repeated |
| Chromium / Firefox / WebKit | 2 / 2 / 9 failed | failing specs rerun with the PC quiet, then messaging and investor specs twice more |
| Accessibility and widths (Chromium) | | 12 of 12 passed, light and dark |

Acceptance rows: 57 Passed, 1 Failed, 0 Not run (of 58). See PROGRESS.md.

## Open items
- **Message delivery on WebKit** sometimes exceeds the 2 s target (2.8 s, 3.1 s seen).
- **Scroll position after going back** from a business page was off twice on Chromium (187 and 374 px) and passed
  six repeat runs. It was also seen once before the redesign. Cause unknown.
- Featured businesses on the home page, investor locations, logos and an "Expired" document state are not built
  (no public API, field or stored expiry).
- No live SECP or FBR connection: there is no authorised access.
- The vision model is not usable on this PC (`docs/implementation/QWEN_EVALUATION.md`).

## Screenshots
Local, not committed: `.verify/screens/before`, `after`, `themed`, `final`, `final2`.

## Run it
`docker compose up -d --build` after backing up the database (this applies migrations up to `0018`), or see
`README.md` for local development.

## Demonstration (fictional records)
`python -m scripts.seed_demo` creates demo accounts in a test database. Then: home page; register a business and
follow the setup steps; upload the files from `scripts.make_demo_documents`; review them as administrator; sign in
as an investor, open the feed, "Why this match?", compare two businesses, send a message.
