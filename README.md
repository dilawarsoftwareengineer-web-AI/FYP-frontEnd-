# Venture Bridge

**AI-powered startup–investor matchmaking platform** that connects ambitious businesses with the right investors through verified profiles, intelligent matching, and investment intelligence.

This repository contains the full platform: a Next.js 16 frontend (`src/`) and a FastAPI backend (`backend/`) with PostgreSQL/SQLite, optional MongoDB, Tesseract OCR and scikit-learn models.

[Features](#features) · [Tech stack](#tech-stack) · [Getting started](#getting-started) · [Demo data](#demo-data) · [Project structure](#project-structure)

---

## Features

- **Business profiles** — create and manage detailed profiles with financial data
- **Investor profiles** — define investment preferences and showcase portfolio
- **Document verification** — upload documents for AI-powered verification
- **Trust score** — quantified credibility based on verification status
- **AI recommendations** — intelligent matching against investor preferences
- **Tier-based ranking** — three-tier classification for quick assessment
- **Search and discovery** — filters to find businesses and opportunities
- **Messaging** — end-to-end encrypted conversations between matched parties ([limits](#chat-encryption-limits))
- **Predictive analytics** — funding success probability and risk assessment
- **Reviews and ratings** — community feedback
- **AI assistant** — context-aware in-app help
- **Role-aware dashboards** — business, investor, and admin experiences

## Tech stack

| Area | Tools |
| --- | --- |
| Framework | Next.js 16, React 19, TypeScript |
| Styling | Tailwind CSS 4, Astryx (`@astryxdesign/core`) with the neutral theme and one brand colour |
| Forms | React Hook Form, Zod |
| Charts | Chart.js, react-chartjs-2 |
| UI | Lucide React, Sonner |
| State | React Context, Zustand |
| Backend | FastAPI, SQLAlchemy, Alembic, PostgreSQL 15 / SQLite |
| AI/ML | Tesseract + OpenCV, scikit-learn |

## Getting started

### Prerequisites

- Node.js 20+ and npm 10+
- Python 3.12 (backend; newer versions such as 3.14 may try to build some libraries from source)
- Docker with Compose v2 (full stack)
- Tesseract OCR on the host only if you want document OCR outside Docker

### Local development (two terminals)

Backend (SQLite by default, listens on 8000):

```bash
cd backend
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt   # Linux/macOS: .venv/bin/python
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs. The backend reads settings from `backend/.env` (see `backend/app/core/config.py`: `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, `MESSAGE_ENCRYPTION_KEY`, `STORAGE_ENCRYPTION_KEY`, SMTP and LLM settings).

Frontend:

```bash
npm install
echo NEXT_PUBLIC_API_URL=http://localhost:8000 > .env.local
npm run dev
```

Open http://localhost:3000.

### Full stack with Docker Compose

```bash
cp .env.example .env        # replace every CHANGE_ME, or run the script below
sh scripts/start-local.sh   # creates .env with random secrets + self-signed cert, then builds and starts
docker compose up -d --build
docker compose ps
```

Open https://localhost (self-signed certificate warning expected). The backend runs `alembic upgrade head` on start.

If you created `.env` before 2026-12-25, rename `JWT_SECRET` to `SECRET_KEY` (see `.env.example` for the other corrected names).

### Background worker, ranking and assistant settings

| Variable | Meaning | Default |
| --- | --- | --- |
| `JOB_RUNNER` | `inprocess` (development) or `external` (run `python -m app.jobs.worker`; Docker Compose does this) | `inprocess` |
| `TIER_*` | Ranking weights, caps and thresholds, e.g. `TIER_W_REVENUE`, `TIER_TIER1_SCORE` | SRS values |
| `ASSISTANT_PROVIDER`, `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | Hosted language model for the assistant | none |
| `LLM_MODEL_FILE`, `LLM_TIMEOUT_SECONDS` | Local model (`docker-compose.free-services.yml`); put the GGUF file in `./models/` | Qwen2.5-1.5B Q4_K_M, 90 |

The funding model in use (v1) is trained on **synthetic** data. An experimental model (v2) trained on US SEC filings is selected with `ML_MODEL_VERSION=v2`; rebuild it with `python -m ml.sec_download` (needs `SEC_CONTACT_EMAIL`), `ml.sec_dataset` and `ml.train_sec`. `USD_PKR` (default 280) converts figures for v2.

Predictive Analytics also shows a **dual-model assessment**: v1 and v2 run separately, v1 stays the primary result, and because they predict different events they are shown side by side rather than compared or averaged. See [docs/implementation/DUAL_MODEL_ASSESSMENT.md](./docs/implementation/DUAL_MODEL_ASSESSMENT.md).

A separate, **experimental V3 assessment** built on Pakistani data reads an uploaded financial statement and reports business credibility, funding potential and document reliability without a combined score; funding prediction is not trainable on the available data. See [the architecture](./docs/architecture/V3_ARCHITECTURE.md), [the assessment rules and API](./docs/architecture/UNIFIED_BUSINESS_ASSESSMENT.md), [the datasets](./docs/data/PAKISTAN_DATASET_INVENTORY.md) and [the evaluation](./reports/model_evaluation/V3_EVALUATION_REPORT.md).

Document verification has separate sections for the NTN certificate, income tax return, bank certificate, address proof, business activity evidence and CNIC, plus the registration certificate. The automatic Verified badge is scored on the registration certificate, NTN certificate and CNIC (front); a set with any flag stays Pending for an administrator. It is document-based only. Details, results and limits: [docs/implementation/IMPLEMENTATION_REPORT.md](./docs/implementation/IMPLEMENTATION_REPORT.md).

### Demo data

Synthetic, `[DEMO]`-prefixed data. Passwords come from the environment; none are hard-coded.

```bash
export DEMO_ADMIN_PASSWORD=... DEMO_BUSINESS_PASSWORD=... DEMO_INVESTOR_PASSWORD=...
sh scripts/init-demo.sh                                  # Docker stack
# or locally: cd backend && .venv/Scripts/python.exe -m scripts.seed_demo
```

Chat is end-to-end encrypted. With `--pipeline`, each demo account's chat passphrase is its sign-in password (demo only).

### Chat encryption limits

Messages are encrypted and decrypted in the browser; the server stores only ciphertext. The limits:

- **A forgotten chat passphrase cannot be recovered.** Creating a new key means earlier messages can no longer be read.
- **There is no forward secrecy.** Each account uses one long-lived key, so anyone who obtains it can read that account's past messages.
- The server hands out public keys. Compare the security code shown in the chat to check you are talking to the right person.

Create an admin: `ADMIN_PASSWORD=... python -m scripts.create_admin admin@example.com` (from `backend/`).

### Tests

| Command | What |
| --- | --- |
| `cd backend && .venv/Scripts/python.exe -m pytest -q` | Backend tests |
| `npm test` | Frontend unit tests (vitest) |
| `npx playwright test` | E2E (chromium, firefox, webkit; needs running backend + frontend) |
| `npm run lint` | ESLint |

Unit tests need Node 24 (the version CI and the Docker image use). Latest run, with commands, dates and what was not run: [docs/TEST_RESULTS_2026-12-27.md](./docs/TEST_RESULTS_2026-12-27.md).

### Models

V1 is the **Production** funding model. V2 and V3 are **Experimental** and do not replace V1's result.

### CI/CD

[.github/workflows/ci.yml](./.github/workflows/ci.yml) runs on every pull request and push to `main`:

1. **frontend**: typecheck, lint, unit tests, build, dependency audit
2. **backend**: migrations and tests on PostgreSQL 15 and MongoDB 7 with Tesseract, dependency audit
3. **e2e**: builds the Docker stack, seeds demo data, runs the Playwright specs in Chromium
4. **publish** (not on pull requests): pushes `ghcr.io/<owner>/venturebridge-backend` and `-frontend`, tagged with the commit, `latest` and any `v*` tag

The pipeline delivers images; it does not deploy to a server. Before publishing images for a real domain, set the repository variable `NEXT_PUBLIC_API_URL` (it is compiled into the frontend).

### Backup and restore

```bash
sh scripts/backup.sh
sh scripts/restore.sh backups/<timestamp> --yes   # destructive
```

## Project structure

```
src/                 Next.js App Router frontend
backend/app/         FastAPI modules (auth, businesses, investors, verification, ranking, recommendation, ...)
backend/migrations/  Alembic migrations
backend/ml/          Funding model training/evaluation and OCR evaluation
e2e/                 Playwright specs
nginx/               Reverse proxy, TLS, security headers
scripts/             Start, demo seed, backup/restore
docs/                Reports, diagrams, RTM, screenshots
```

## Documentation

Latest module work (prediction, assistant, background jobs, ranking): [docs/implementation/IMPLEMENTATION_REPORT.md](./docs/implementation/IMPLEMENTATION_REPORT.md).

How the AI, scoring, data and Docker setup work: [docs/AI_DATA_AND_ENGINEERING.pdf](./docs/AI_DATA_AND_ENGINEERING.pdf). Test results: [docs/AUDIT_REPORT.md](./docs/AUDIT_REPORT.md#test-results-actually-run).

Current status: [docs/AUDIT_REPORT.md](./docs/AUDIT_REPORT.md), [docs/TRACEABILITY.md](./docs/TRACEABILITY.md), [docs/MODULES.md](./docs/MODULES.md). The HTML reports below are older and overstate completion.

Start at [docs/FINAL_PROJECT_COMPLETION_REPORT.html](./docs/FINAL_PROJECT_COMPLETION_REPORT.html). Other reports: architecture, database, API, AI/ML, security, UI/UX, testing, deployment guide and user guide (`docs/*.html`), plus `docs/REQUIREMENTS_TRACEABILITY_MATRIX.csv` and `docs/diagrams/*.mmd`.

## License

This project is released under the [MIT License](./LICENSE).

---

© 2026 Venture Bridge
