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
- **Messaging** — in-platform conversations
- **Predictive analytics** — funding success probability and risk assessment
- **Reviews and ratings** — community feedback
- **AI assistant** — context-aware in-app help
- **Role-aware dashboards** — business, investor, and admin experiences

## Tech stack

| Area | Tools |
| --- | --- |
| Framework | Next.js 16, React 19, TypeScript |
| Styling | Tailwind CSS 4 |
| Forms | React Hook Form, Zod |
| Charts | Chart.js, react-chartjs-2 |
| UI | Lucide React, Sonner |
| State | React Context, Zustand |
| Backend | FastAPI, SQLAlchemy, Alembic, PostgreSQL 15 / SQLite |
| AI/ML | Tesseract + OpenCV, scikit-learn |

## Getting started

### Prerequisites

- Node.js 20+ and npm 10+
- Python 3.12 (backend)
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

> Known issue: `.env.example` uses `JWT_SECRET` but the backend reads `SECRET_KEY`. Add `SECRET_KEY=<64 hex chars>` to `.env` until this is fixed. See `docs/DEPLOYMENT_GUIDE.html`.

### Demo data

Synthetic, `[DEMO]`-prefixed data. Passwords come from the environment; none are hard-coded.

```bash
export DEMO_ADMIN_PASSWORD=... DEMO_BUSINESS_PASSWORD=... DEMO_INVESTOR_PASSWORD=...
sh scripts/init-demo.sh                                  # Docker stack
# or locally: cd backend && .venv/Scripts/python.exe -m scripts.seed_demo
```

Create an admin: `ADMIN_PASSWORD=... python -m scripts.create_admin admin@example.com` (from `backend/`).

### Tests

| Command | What |
| --- | --- |
| `cd backend && .venv/Scripts/python.exe -m pytest -q` | Backend tests |
| `npm test` | Frontend unit tests (vitest) |
| `npx playwright test` | E2E (chromium, firefox, webkit; needs running backend + frontend) |
| `npm run lint` | ESLint |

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

Start at [docs/FINAL_PROJECT_COMPLETION_REPORT.html](./docs/FINAL_PROJECT_COMPLETION_REPORT.html). Other reports: architecture, database, API, AI/ML, security, UI/UX, testing, deployment guide and user guide (`docs/*.html`), plus `docs/REQUIREMENTS_TRACEABILITY_MATRIX.csv` and `docs/diagrams/*.mmd`.

## License

This project is released under the [MIT License](./LICENSE).

---

© 2026 Venture Bridge
