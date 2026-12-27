# Test report: admin access, verification, investor workspace, assistant

27-28 December 2026, branch `feature/admin-access-ai`. One Windows 10 PC: 2 physical cores, 7.9 GB RAM.

## Setup and safe fixtures

- Backend tests use temporary SQLite databases and mocked OCR and model; no setup beyond the Python
  environment.
- Browser tests and the benchmark run against a production build of the frontend (port 3100) and a
  separate backend container (port 8100) on its own SQLite copy with `JOB_RUNNER=inprocess`,
  `TRUST_POLICY_TS2=preview`, real Tesseract and the local llama.cpp model. The user's running database
  was not used.
- Accounts come from `E2E_*` variables (`e2e/README.md`). New businesses made by the tests are synthetic.
  No government site was contacted.

## Commands and results

| Suite | Command | Passed | Failed | Skipped | Blocked or unrun | Duration | Evidence and remaining issues |
|---|---|---:|---:|---:|---:|---|---|
| Backend | `python -m pytest tests` (in `backend/`) | 903 | 0 | 2 | 0 | 21 min 47 s | Tests added afterwards were run by file (see below) |
| Frontend unit | `vitest run` (Node 24) | 90 | 0 | 0 | 0 | about 35 s | Node 22 on this PC is too old for vitest |
| Types | `npx tsc --noEmit` | clean | | | | | |
| Lint | `npx eslint .` | 0 errors | | | | | 6 unused-import warnings in old test fixtures |
| Build | `npx next build` | succeeded | | | | | |
| Browser, Firefox | `npx playwright test --project=firefox` | 91 | 1 | 1 | 0 | 9.2 min | W21, see below |
| Browser, WebKit | `--project=webkit` | 91 | 1 | 1 | 0 | 12.2 min | W21 |
| Browser, Chromium | `--project=chromium` | 91 | 1 | 1 | 0 | 6.0 min | W21; used the installed build 1260 |
| Migration | `alembic upgrade head`, `downgrade -1`, `upgrade head` | ran | | | | | on an empty database |
| Migration drift | `alembic check` | one difference | | | | | `cnic_plaintext_backup`, a table from before this branch |

**W21** (one-shot `/api/assistant/ask`) exceeds the test's 60 s limit because the model is slow on this PC.
Run alone with a 200 s limit it passed (the request took 82 s). It failed the same way before this work.
The limit was not changed in the repository. **Skipped:** W4 needs a sample document
(`E2E_SAMPLE_DOC`); the upload path is covered by `09-verification-flow.spec.ts`.

The first Chromium run failed to launch (Playwright expected build 1255, which is not installed); it was
rerun against build 1260 with a temporary configuration that was then removed.

**Added after the full runs:** the Stop button. Then `test_assistant.py` with the authorization matrix
passed (499), the frontend was rebuilt, and `W21b` (stop and retry) and `W24` passed in Firefox. The other
suites were not repeated after that change.

## Found by the final runs and fixed

- Two login tests failed: their mock lacked a function the account-switch fix started using.
- The benchmark script read a fallback answer as still being written.

## Regression and preservation

- The 13 files under `backend/ml/artifacts` have the SHA-256 values recorded in `MODEL_BASELINE.md`.
- No change to the scoring, ranking or analytics code. Recommendation code gained search and sort only.
- The tests ran in a worktree with no raw research data.
- Migration `0016_trust_preview` only adds tables; on the isolated copy, row counts and badges were the
  same before and after.

## Benchmark

`node tests/perf/assistant_benchmark.cjs`, results and tables in `AI_ASSISTANT_PERFORMANCE.md`.

## Rollback

TS-2: `TRUST_POLICY_TS2=off`. Code: do not merge the branch. Database: `alembic downgrade 0015_merge_heads`
drops only the four TS-2 tables (and their preview records).

## Not tested

- A real SECP or FBR lookup of any kind.
- Assistant cold start; stage timings.
- The connected seven-step demonstration of specification 11.1 as one run.
- Result-count and message-delivery timings.
- A Docker image rebuild from this branch.
- Your own database.
