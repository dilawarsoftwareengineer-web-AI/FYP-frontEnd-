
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
