# Implementation Plan

Baseline: frontend-only Next.js demo on mock data (see INITIAL_PROJECT_AUDIT.html). Target: SRS-conformant full stack per CONTRACT.md. Work is executed by parallel agents with disjoint path ownership.

## Workstreams
| # | Workstream | Owner | Scope | SRS coverage | Exit criteria (must be evidenced) |
|---|---|---|---|---|---|
| 1 | Core backend | BACKEND-CORE | config, DB models, migrations, auth (cookie JWT+CSRF), businesses, investors, search, messaging + WS, notifications, reviews, admin, storage, audit | M-1,2,3,7,8,11,12; API-01..11,15..20,25..31; BR-1,2,3,7,8,9,12,16; SEC-* | pytest green; OpenAPI lists all routes |
| 2 | Intelligence | INTELLIGENCE | OCR pipeline (Tesseract/EasyOCR, honest unavailable state), Trust Score, tiering, TF-IDF recommendations, analytics (health, runway, gated logistic regression), fraud z-score alerts, charts, fundability PDF, assistant adapter | M-4,5,6,9,10; Algorithms 1-6; API-12..14,21..24; BR-4,5,6,10,11,13,14,15 | Unit tests on algorithm fixtures from Appendix C |
| 3 | Frontend | FRONTEND | Replace mock services with API client; admin portal; business detail page; real upload; WS chat; error/empty/loading states; a11y | All UI FRs, NFR-U1..U3 | `npm run build`, lint, vitest pass |
| 4 | DevOps | DEVOPS | Dockerfiles, compose (postgres, backend, frontend, nginx), CI, .env.example, perf scripts | NFR-R*, NFR-S1, NFR-SC1 | compose config validates; CI yaml lint |
| 5 | E2E | E2E | Playwright flows for UC-1..UC-10 | FT-*, IT-* | Playwright run results recorded |
| 6 | Docs | DOCS-AUDIT | RTM, audit, ADRs, contract, diagrams; later final HTML reports | NFR-M2, Phase 26 | RTM statuses updated only from evidence |

## Sequencing
1. Contract and models first (this document set + models.py).
2. Auth + profiles -> verification -> tiering/recommendations -> search -> messaging -> analytics/assistant -> reviews -> admin.
3. Frontend integrates per module as endpoints land; mock data removed module by module.
4. Tests per module; E2E after integration; NFR measurements last (many need staging/pilot - see RTM blockers).

## Integration checkpoints
- C1: `python -c "import app.main"` succeeds; `/api/health` 200.
- C2: register/login/me round-trip from the browser with cookies + CSRF.
- C3: upload -> process_verification -> recompute_tier -> recommendations visible to investor.
- C4: two-browser chat over WS between matched parties.
- C5: admin override writes audit entry and re-tiers.

## Known risks (from SRS R-1..R-10, adjusted)
- Tesseract is not installed locally: OCR cannot be verified on this machine; Docker image must install it (R-1).
- No real training data for funding prediction (R-2, TBD-7): prediction will be reported as unavailable rather than faked.
- NFR-A3/A4/U1 require human pilot studies; cannot be marked verified by automated agents.
- Parallel agents editing shared files: mitigated by ownership table and CONTRACT_REQUESTS.md.

## RTM maintenance
`REQUIREMENTS_TRACEABILITY_MATRIX.csv` starts with every row `planned` / `not verified`. A row moves to `implemented` when code exists, and to `verified` only with a referenced test run or measurement in the Evidence column.
