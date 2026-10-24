# Venture Bridge

**AI-powered startup–investor matchmaking platform** that connects ambitious businesses with the right investors through verified profiles, intelligent matching, and investment intelligence.

This repository contains the **frontend** for Venture Bridge, built as a production-quality Next.js application with mock services so the full product experience can be demonstrated without a live backend.

[Features](#features) · [Tech stack](#tech-stack) · [Getting started](#getting-started) · [Demo accounts](#demo-accounts) · [Project structure](#project-structure)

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

## Getting started

### Prerequisites

- Node.js 20 or later
- npm 10 or later

### Installation

```bash
git clone https://github.com/dilawarsoftwareengineer-web-AI/FYP-frontEnd-.git
cd FYP-frontEnd-
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Start the development server |
| `npm run build` | Create a production build |
| `npm run start` | Serve the production build |
| `npm run lint` | Run ESLint |

## Demo accounts

The app currently uses mock data and local browser storage. Use any of the following accounts:

| Role | Email | Password |
| --- | --- | --- |
| Business | `business@venturebridge.com` | `demo123` |
| Investor | `investor@venturebridge.com` | `demo123` |
| Admin | `admin@venturebridge.com` | `demo123` |

## Project structure

```
src/
├── app/                    # Next.js App Router (marketing, auth, dashboard)
├── components/             # Layout, shared, and UI primitives
├── features/               # Feature modules and service adapters
├── lib/                    # Utilities, mock data, and storage
├── providers/              # App and auth providers
└── types/                  # Domain TypeScript types
```

## Documentation

| Document | Description |
| --- | --- |
| [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) | Phased implementation plan |
| [COMPLETION_SUMMARY.md](./COMPLETION_SUMMARY.md) | Delivered modules and current status |
| [FYP-1_Scope_document_VentureBridge_updated.pdf](./FYP-1_Scope_document_VentureBridge_updated.pdf) | Project scope document |

## Architecture notes

- Frontend-only demo: services in `src/features/*/services` talk to mock data and `src/lib/mock-storage.ts`.
- Environment files (`.env*`) are ignored. Add a `.env.local` later when the backend is connected.
- No secrets are required to run the current demo.

## Deploy

The app can be deployed on [Vercel](https://vercel.com/new) or any Node.js host that supports Next.js.

```bash
npm run build
npm run start
```

See the [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more options.

## License

This project is released under the [MIT License](./LICENSE).

---

© 2026 Venture Bridge
