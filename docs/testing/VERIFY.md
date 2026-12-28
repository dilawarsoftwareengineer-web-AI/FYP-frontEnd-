# How to verify the project

One command, from the repository root:

```powershell
python scripts/verify_all.py
```

It writes `docs/testing/VERIFICATION_SUMMARY.md`, `REQUIREMENTS_MATRIX.csv` and `FIELD_COVERAGE.csv`, keeps raw logs
under `.verify/<time>/` (not committed), and exits non-zero if anything required failed.

It uses only throwaway databases, containers, volumes and accounts. It does not read or change existing data and
does not call any external service.

## What it needs

| Part | Needs |
|---|---|
| Backend tests | `backend/.venv` with `backend/requirements.txt` and `requirements-dev.txt` (or set `VB_PYTHON`) |
| Frontend tests, type check, lint, build | `npm ci`; Node 22.12+ to build and serve; the unit tests need 22.22.2+ or 24.15+ (otherwise `npx node@24` is used) |
| PostgreSQL, MongoDB, real OCR, browser tests | Docker Desktop running |

A part whose tool is missing is reported as NOT RUN. It is never counted as a pass.

## Options

| Command | Effect |
|---|---|
| `python scripts/verify_all.py --fast` | Static checks and unit/API tests only. Not a full verification. |
| `python scripts/verify_all.py --only fields` | One backend test folder; the reports are not rewritten. |
| `python scripts/verify_all.py --browsers chromium,firefox,webkit` | Browser tests in several engines. |

The browser tests use a slow stand-in for the language model, so assistant answer quality and speed are not tested.

## Browsers

Install once with `npx playwright install chromium firefox webkit`. If the exact Chromium build is missing, the runner
uses the newest one already downloaded; set `PW_CHROMIUM_PATH` to choose. Browsers stored elsewhere need
`PLAYWRIGHT_BROWSERS_PATH`:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "E:\fyp\pw-browsers"
python scripts/verify_all.py --browsers chromium,firefox,webkit
```

## Time

A full run takes well over an hour on a two-core laptop, mostly the backend suites (SQLite, then PostgreSQL).

## Reading the result

| Headline | Meaning |
|---|---|
| `All checks passed` | Every required suite ran and every requirement is verified. |
| `Local checks passed • external verification incomplete` | Nothing failed; some items need an outside service, a person or a decision. |
| `INCOMPLETE` / `PARTIAL` | Something required did not run, or a requirement has no passing test. |
| `FAILED` | A test or check failed. |

Statuses per requirement are in the matrix. A requirement declared BLOCKED, PENDING DECISION or UNVERIFIED in
`requirements.json` stays that way even when its tests pass.
