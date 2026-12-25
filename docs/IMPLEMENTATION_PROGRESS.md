> **2026-12-25:** the entries below are historical. Current status: [AUDIT_REPORT.md](AUDIT_REPORT.md), [TRACEABILITY.md](TRACEABILITY.md), [MODULES.md](MODULES.md).


## E2E (Playwright) — agent E2E
- Added playwright.config.ts (chromium/firefox/webkit, retries 0, workers 1) and e2e/ (fixtures + 6 spec files) covering the 24 Phase 23 workflows, role-access matrix, CSRF check and 6 responsive viewports.
- Not executed: @playwright/test is not installed (FRONTEND owns package.json) and no server was run. Pass/fail: not yet measured. See e2e/README.md.
- Gaps: W5 OCR relies on a real sample document (E2E_SAMPLE_DOC); W24 restart check needs the integrator to restart the backend; UI selectors (labels/button names) are assumed from current pages and may need tuning; W13 comparison skips if fewer than 2 businesses are visible.

## DEVOPS (Phase 25)
- Added: backend/Dockerfile (python:3.12-slim + tesseract/poppler/libgl, alembic upgrade then uvicorn), root Dockerfile (Next standalone if enabled, else `next start`), docker-compose.yml (postgres 15 + healthcheck + volume, mongo 7, backend, frontend, nginx), nginx/ (TLS template, /api, /ws upgrade, security headers, rate limit), .env.example, scripts/{start-local,backup,restore,init-demo}.sh, .github/workflows/ci.yml, tests/perf/locustfile.py, .gitignore additions.
- Verified: `docker compose --env-file .env.example config -q` exit 0; `nginx -t` passes in nginx:1.27-alpine with a throwaway cert; `sh -n` OK on all 4 scripts; locustfile compiles; ci.yml parses as YAML.
- Not verified: no images built, no services started, CI not run, no load test, no backup/restore drill executed (status: Not yet measured).
- Gaps: next.config.ts lacks `output: 'standalone'` (frontend-owned; Dockerfile falls back to `next start`). Backend must expose GET /api/health and alembic config at backend/alembic.ini; init-demo.sh expects backend/scripts/seed_demo.py; CI frontend `npm test` relies on a test script from FRONTEND.

## DOCS-AUDIT - baseline documentation (2026-12-06)
- Added `REQUIREMENTS_TRACEABILITY_MATRIX.csv`: 290 rows parsed from SRS_EXTRACT.txt (60 FR, 23 NFR, 16 BR, 10 UC, 31 API, 13 SEC, 20 interface/constraint/assumption/dependency, 117 test cases UT/FT/BRT/IT/NF). All `planned` / `not verified`.
- Added `INITIAL_PROJECT_AUDIT.html` (29 items from git HEAD 17b3f6b: 1 complete, 19 partial, 4 broken - simulated verification, reset-password, assistant, mock data layer - 5 missing incl. admin portal and backend). Static review only; nothing executed.
- Added `IMPLEMENTATION_PLAN.md`, `ARCHITECTURE_DECISIONS.md` (SRS ADR-1..6, VB-ADR-1..5, TBD-1..10 defaults; chat = TLS + server-side AES-256-GCM, not E2E), `CONTRACT.md` (shared contract + full API-01..31 catalogue), `docs/diagrams/*.mmd` (19 Mermaid sources for Phase 26).
- Gaps: Mermaid sources not render-validated; RTM frontend/backend paths are planned locations, not verified files; Phase 26 HTML reports not yet produced.

## INTELLIGENCE (verification, recommendation, ranking, analytics, visualization, assistant)
- Verification (Alg. 2): `POST /api/documents` (magic-byte/MIME/size checks, core encrypted storage), `GET /api/verification/status`, `POST /api/verification/recompute`. OpenCV preprocessing, Tesseract with EasyOCR fallback at confidence < 0.6. If no OCR engine is installed the document is marked `failed`, so it can never count toward Verified. Field extraction, Levenshtein similarity, CNIC and registration-number rules, Trust Score `round(100*(0.45S+0.35V+0.20C))`, Verified only when the score is at least 70 and all 3 documents are readable. Fraud indicators go to FraudAlert. Tesseract is not installed on the dev machine, so OCR has not been run on a real document here.
- Recommendations (Alg. 1): TF-IDF cosine, 0.5S+0.3T+0.2A, verified businesses only, Trust Score tie-break, explanations, cached in `recommendations`.
- Ranking (Alg. 3): exact defaults, overridable through `TIER_*` env vars, TierRecord history with reasons.
- Analytics (Alg. 4/5): logistic-regression pipeline trained on a SYNTHETIC dataset (`backend/ml`). Synthetic test F1 = 0.7397, which **fails** the BO-4 0.75 bar; CV F1 = 0.757. Risk thresholds (BR-13), expected ROI as the sector median of portfolio ROI or "Not available", Health Score, burn rate and runway. Fundability PDF (reportlab), chart JSON/PNG endpoints.
- Assistant: OpenAI/Anthropic adapter configured by env, 10 s timeout, PII redaction, allowlisted context, 20 requests/hour per user (in-memory), 503 friendly message when no key is set.
- Tests: `python -m pytest tests/intelligence` gives 40 passed.

## BACKEND-CORE (backend/app core modules)
- Built: config validation (production refuses default secret/missing keys/insecure cookies), 24 SQLAlchemy models plus Alembic migrations 0001_initial and 0002_predictions, auth (register business/investor, login/logout, JWT in HttpOnly `vb_session`, double-submit CSRF, bcrypt, per-IP and per-account login limits, hashed single-use expiring reset tokens, SMTP with console fallback), business profiles + PKR Decimal financials + read-only versions, investor profiles/portfolio with BR-7, server-side search, introductions + conversations + WS chat (BR-8 per TBD-4, AES-256-GCM at rest, **not end-to-end**), notifications, ratings/reviews + moderation, admin (users, override with reason, alerts, audit logs, analytics from real counts, audited document download), encrypted private storage, security headers, CORS, request IDs, /api/health, scripts/seed_demo.py (synthetic, passwords from env).
- Tests: `python -m pytest tests/core` -> 31 passed. Alembic upgrade/downgrade/upgrade on SQLite was verified. Not verified against PostgreSQL.
- Gaps: rate limiter and WS fan-out run in-process only (no Redis). Cross-socket WS delivery isn't covered by tests because of TestClient limits. Login does not return access_token in the body (cookie only).

## FRONTEND (src/)
- **Built:**
  - Typed API client `src/lib/api/client.ts`: base URL from `NEXT_PUBLIC_API_URL`, `credentials: 'include'`, `X-CSRF-Token` taken from the `vb_csrf` cookie (bootstrapped from `/api/auth/csrf`), error-envelope parsing into `ApiError`, and global 401 handling.
  - Per-module endpoints in `src/lib/api/endpoints.ts`. Adapters in `src/lib/api/adapters.ts` map the backend's `id`-style shapes to the UI types; they were aligned by reading `backend/app/*/api.py`.
  - TanStack Query provider. Real session auth via `/api/auth/me` (the mock auth is gone).
  - Role-aware app shell: navy collapsible sidebar, mobile drawer, notification bell, user menu with logout. Phase 5 navigation per role, with a path-level access check that shows a Forbidden state. Unauthenticated users are redirected to `/login?next=`.
- **Pages:**
  - Public: home, for-businesses, for-investors, how-it-works, about, FAQ, contact, privacy, terms. `/explore` redirects to `/for-investors`.
  - Auth: login, register (with role), forgot password, reset password.
  - Business: overview, profile, financial records (CRUD and chart), version history, document verification upload and status, discover investors, predictive analytics (Chart.js revenue, profit and burn charts), fundability report PDF download, messages, reviews.
  - Investor: recommendations with explanations, discover/search, compare (up to 3), preferences, portfolio CRUD, business detail (analytics, reviews, rate, request introduction, message).
  - Shared: messages over WebSocket `/ws/chat/{id}` with backoff reconnect, REST fallback, and close codes 4401/4403 handled. Introductions accept/decline, notifications, AI assistant (shows the disclaimer and blocks CNIC-like input on the client), settings (change password, logout).
  - Admin: overview, users (suspend/reactivate with a reason), businesses, investors, verification queue (evidence, approve/reject with a reason), fraud alerts (confirm/dismiss), review moderation, audit logs with filters, platform analytics.
- **Design system:** Phase 3 tokens in `globals.css`, Inter font, 6–8px radius, no gradients, tabular numbers. Data pages have loading, empty, error, forbidden and network states, and unknown values show "Not available". Accessibility: native `<dialog>` modals, label/aria wiring, skip link, focus rings, reduced-motion support, and a data-table alternative for every chart.
- **Mock data:** moved to `src/test/fixtures/legacy-mock-data`; nothing in production imports it. `src/features/*` mock services and `mock-storage` were deleted.
- **Commands (all run in this session):**
  - `npx tsc --noEmit` passes (0 errors).
  - `npx eslint src`: 0 errors, 6 warnings, all in the legacy fixtures.
  - `npm run lint` on the whole repo: 3 errors, all `no-explicit-any` in the E2E-owned `e2e/` folder.
  - `npx vitest run`: 5 files, 42/42 passed.
  - `npm run build`: compiled and generated 46/46 pages, exit 0. Every other run, Next 16.4.2 aborts after compiling with a `SecurityFatalError` advisory nudge, and rerunning succeeds. Upgrading Next.js is recommended (not done here).
- **Gaps:**
  - Not tested against a running backend; no backend was listening on :8000 during this session. The UI follows the backend source as read, but integration is unverified.
  - No Playwright run from this agent.
  - The investor Reviews page is guidance-only (there is no "my reviews" endpoint).
  - The contact page needs `NEXT_PUBLIC_CONTACT_EMAIL`.
  - Admin analytics shows period totals only; the backend has no time series.

## API-COVERAGE (2026-12-07)
- Diffed SRS Table 5.2 + Phase 20 against `app.openapi()`. All API-01..31 were already registered. Added: investor "my reviews" (GET /api/investors/me/reviews), profile reports (POST /api/reports, GET/PATCH /api/admin/reports; new module table `profile_reports` in app/reviews/models.py, migration requested), admin analytics time series (GET /api/admin/analytics/timeseries, day/week buckets from real rows), notification PATCH read + POST/PATCH unread, `ErrorEnvelope` OpenAPI schema (app/admin/schemas.py).
- Tests: new tests/core/test_api_coverage.py (13) and tests/core/test_business_rules.py (15, BR-1..BR-16). `pytest tests/core` -> 59 passed; `pytest tests/intelligence` -> 40 passed (one earlier flaky failure, see docs/backend/API_COVERAGE.md).
- Coverage map: docs/backend/API_COVERAGE.md. Open issues: the migration for profile_reports; response_model is missing on pre-existing routes; not run on PostgreSQL.

## INTELLIGENCE-HARDENING (2026-12-07)
- **OCR, run for real.** Run with Tesseract 5.5.0 in a temporary Docker image on SYNTHETIC fixtures: 12 documents, registration/tax/CNIC × clean/noisy-rotated/low-res/PDF, generated by `backend/tests/fixtures/generate_synthetic_docs.py`.
  - Field accuracy: 41/48 = 0.854 overall; 1.00 on the clean, noisy and PDF variants; 0.42 on low-res.
  - Trust Scores: 100/100/100/98, all "verified".
  - The first run found two extraction bugs, now fixed: the registration heading was read as the registration number, and the NTN was compared with the registration number.
  - Open issue: misread low-res identifiers still reach Verified (98). Details in `docs/backend/OCR_EVALUATION.md`; raw data in `docs/backend/ocr_evaluation_results.json`.
- **Fraud indicators** (documents; Algorithm 6 financial anomalies are unchanged): owner mismatch, registration number inconsistent across documents, expired document (CNIC expiry extracted), NTN and expiry rules. These sit alongside the existing CNIC, name, registration, format and duplicate-hash checks.
- **Jobs.** `app/verification/dispatch.py` now calls JOBS-MESSAGING `enqueue_verification` / `enqueue_report` through a lazy import, with a synchronous fallback. The upload response includes `processing` and `job_id`.
- **Re-tiering.** Verification records trigger `trust_score_changed`. A test runs every `RETIER_EVENTS` event and checks that a TierRecord with that trigger is written. Core callers still use `recompute_tier` without an event name (contract request filed).
- **Recommendations.** With 1,000 SYNTHETIC verified profiles on temp SQLite, `compute_recommendations` took 0.85 s, 0.48 s and 0.47 s (target < 5 s; `backend/tests/intelligence/recommendation_perf.json`). A cold scikit-learn import took 9–13 s on the dev laptop and made the first measured call take 9.05 s. sklearn is now imported when the module loads (server start).
- **ML.** `python -m ml.evaluate` writes `ml/artifacts/evaluation_v1.json`; C was chosen by inner CV only, never on test data. F1 is below the BO-4 0.75 bar on every split.

  | Split | F1 | AUC | Other |
  |---|---|---|---|
  | Random | 0.7397 | 0.740 | Brier 0.206, ECE 0.154 |
  | GroupKFold by sector | 0.7396 ± 0.017 | 0.740 | |
  | Temporal (synthetic cohort years, mechanics check only) | 0.7195 | 0.700 | ECE 0.155 |

  Calibration is poor (ECE about 0.15), probably because of `class_weight="balanced"`.
- **Assistant.** `provider.ask` now redacts again and fences the question (`fence()` existed but was not used before). Tests with a mock provider/transport cover PII redaction, 6 injection patterns, 3 benign questions, the API returning 400 before the provider is called, and answer redaction.
- **Tests.** `cd backend && .venv/Scripts/python.exe -m pytest tests/intelligence -q` gives **64 passed, 1 skipped** (the Tesseract-only test is skipped on Windows).

## JOBS-MESSAGING (durable jobs + FR-8.x verification)
- `app/jobs/`: DB-backed `background_jobs` table; conditional-UPDATE claiming (no double run), per-(kind,business) queued-job dedup plus caller idempotency keys, exponential-backoff retries up to `max_attempts` then `failed`, `PermanentJobError` for non-retryable failures, per-job timeout (handler runs in its own guarded session whose commit is refused once the attempt lost ownership, so a timed-out/failed job cannot write a Verified badge), stale-running reclaim, `python -m app.jobs.worker [--once]` with SIGINT/SIGTERM graceful stop, `InProcessRunner` for dev. Helpers `enqueue_verification(db, business_id)` / `enqueue_report(db, business_id)`. Endpoints (router not yet registered in main.py): job status, report download, `GET /api/admin/jobs` (failed-job visibility with counts), `POST /api/admin/jobs/{id}/retry`.
- Messaging: REST and WS sends now use client_msg_id idempotency (table `message_client_ids`), per-sender rate limit (20 / 10 s, REST+WS shared), 16 KiB WS frame limit (close 1009), BR-8 match re-checked on every send, session re-validated per WS frame. Fixed: WS rejected connections before accept(), which real servers turn into an HTTP 403 handshake failure, so clients never received 4401/4403; now accept-then-close. Encryption is documented as server-side AES-256-GCM at rest + TLS in transit, NOT end-to-end. Connection registry is single-process (multi-instance fan-out would need a broker).
- Tests: `backend/.venv/Scripts/python.exe -m pytest -q tests/jobs tests/messaging tests/core/test_messaging.py` -> 25 passed. Includes a live test that starts uvicorn on a free port and checks delivery to two sockets of the same user plus the sender, duplicate suppression and 4401 on anonymous connect (passed 4 of 5 runs in isolation; 1 run and 1 run inside the full suite failed during concurrent edits by other agents, cause not isolated).
- Full suite at time of writing: 332 passed, 3 failed (the live WS test above, and two in tests/security/test_authz_matrix.py: jobs and privacy routes lack authz policy entries; one field-visibility test not owned here).
- OCR end-to-end through the worker with real Tesseract was not exercised here; the real verification handler was run only with no uploaded documents (result: not Verified).

## SECURITY-QA (backend/tests/security, docs/backend/SECURITY_AUDIT.md)
- Built an authorization matrix that enumerates every route from the live app, including routes added during the run. It checks unauthenticated (401), wrong-role (403), IDOR and WebSocket auth. Also added tests for CSRF, JWT tampering/expiry/revocation, account enumeration, rate limiting, upload validation, mass assignment and XSS.
- Command: `cd backend && .venv/Scripts/python.exe -m pytest tests/security -q -p no:cacheprovider`. Last full run: 287 passed, 1 failed, 2 xfailed. The failure was a policy entry missing for 3 privacy routes another agent added mid-run; after adding the entries, those targeted tests pass (11 passed). No full rerun after that fix.
- Two open findings are kept as strict xfails for the integrator: SEC-AUD-01, timing enumeration because the dummy bcrypt hash uses cost 4 (Medium), and SEC-AUD-03, logout does not revoke the JWT (Medium). Others: the in-process rate limiter, the lockout DoS trade-off, proxy IP handling, login CSRF, register enumeration, and investor access to analytics of unverified businesses.
- bandit: 6 Low issues, no Medium or High. pip-audit: requirements files are clean; the venv's pip 23.2.1 has 14 advisories. Service-layer coverage from the security suite: 62% of app overall; see SECURITY_AUDIT.md.

## DATA-LAYER (PostgreSQL 15, MongoDB 7, privacy/retention, backup drill) - 2026-12-07
- PostgreSQL: `alembic upgrade head` on postgres:15 (container vb-postgres:55432) succeeds; upgrade -> downgrade 0001 -> upgrade and `alembic check` pass on PostgreSQL and SQLite. New migration `0003_data_layer`: `account_deletion_requests` table, CHECKs (review stars 1-5, trust score 0-100, badge enum, health score 0-100, success_prob 0-1), composite indexes on messages(conversation_id, sent_at) and fraud_alerts(status, created_at). Money stays Numeric(18,2); Decimal round-trip tested on PostgreSQL.
- `tests/data/pg_plugin.py`: runs any existing suite on PostgreSQL without editing it (`-p tests.data.pg_plugin`, VB_TEST_PG_URL; resets the schema at session start, refuses DB names without "test"). No SQLite-only failures were found in the suites.
- MongoDB (`app/database/mongo.py`, pymongo): analytics_events, app_logs (TTL 90 d), audit_logs mirror (TTL >= 365 d); sensitive keys redacted; when absent/unreachable, calls return False and the app continues. `audit()` mirrors to Mongo; WARNING+ logs are shipped when MONGO_URL is set.
- Privacy (`app/security/privacy.py`, `privacy_api.py`): account deletion request deactivates the account at once, records a due date of 30 days, and is completed immediately (files, OCR text, report PDFs, user row with FK cascades; Mongo analytics events). Business document purge resets badge/trust score. `scripts/purge_data.py` processes pending requests, purges audit rows older than retention and sweeps orphan encrypted files.
- Startup validation (`app/core/startup.py`): production refuses SQLite; storage dir must be writable; Mongo absence is a warning. Settings validate retention values, DB and Mongo URL schemes.
- Backup drill `backend/scripts/backup_restore_drill.sh` was run against vb-postgres/vb-mongo with seeded synthetic data: pg_dump 99,041 bytes, restore succeeded, 26 tables with identical row counts, alembic revision 0003_data_layer; mongodump/mongorestore counts matched (analytics_events 3/3, audit_logs 1/1). DRILL PASSED. This was a local container drill; no daily schedule or 14-day rotation was set up.
- Test results on PostgreSQL 15 (+ live Mongo for tests/data): data 21 passed; core 59 passed; security 287 passed, 2 xfailed, and 1 failure (route-policy coverage, caused by the new routes; passed after the SECURITY agent added them to the policy); jobs 14; messaging 7; intelligence 64 passed, 1 skipped. On SQLite: data 20 passed, 1 skipped (live Mongo); core 59, jobs 14, messaging 7, intelligence 64 passed, 1 skipped. Caveat: tests/intelligence/test_api_integration.py and tests/messaging live-server tests build their own engine/URL, so those parts may still run on SQLite even with the plugin.
- Gaps: the Mongo audit mirror is written before the PostgreSQL commit, so a rolled-back transaction can leave an extra Mongo audit entry. FKs use CASCADE where the SDS says "restricted except profile versions and messages", and this was left unchanged. No cron/scheduler was set up for purge_data or backups. background_jobs still has no migration.

## BACKEND INTEGRATOR (2026-12-07)
- Applied CONTRACT_REQUESTS: module models (jobs, messaging, reviews) imported from `app/database/models.py`; `jobs` router registered in `main.py`; in-process job runner started only when ENVIRONMENT=development (production: `python -m app.jobs.worker`).
- Migration `0004_integration` (profile_reports, background_jobs, message_client_ids). upgrade/downgrade/upgrade + `alembic check` clean on SQLite and postgres:15.
- Security fixes: SEC-AUD-01 (dummy bcrypt hash now uses `settings.bcrypt_rounds`), SEC-AUD-03 (logout bumps token_version, revoking the JWT server-side; signs out all sessions of that user). xfail markers removed.
- Authz policy entries added for the 5 jobs routes.
- Integration bug fixed in test: verification uploads are now queued on `background_jobs` (previously fell back to sync depending on import order, causing the flaky `test_upload_without_ocr_engine_never_verifies`); the test drains the queue with `jobs.service.run_once`.
- Results: SQLite full run 481 passed / 1 failed (the test above, since fixed; rerun of intelligence+jobs+messaging 85 passed, 1 skipped) / 2 skipped. PostgreSQL: data 21, core 59, jobs 14, messaging 7, intelligence 64+1 skipped (after fix), security 318 passed. Line coverage (SQLite full run): 88% of app.
- bandit: 0 Medium/High, 6 Low. pip-audit: requirements.txt and requirements-ml.txt clean.
- curl smoke on uvicorn:58766 + PostgreSQL with seeded synthetic data: login (3 roles), profile, financials, report job queued and processed (succeeded), search, recommendations (empty: no verified businesses), analytics, introduction, notifications, admin users/jobs/timeseries, 403 for investor on admin route, logout.
