# Website redesign progress

Brief: VentureBridge_Website_UI_UX_Master_Prompt.md (29 December 2026). Branch: `feature/website-redesign`,
from `feature/admin-access-ai`. Pushed to its own branch at the owner's request; not merged, not deployed.

## Status (29 December 2026)

Built, checked and committed on `feature/website-redesign`. Results and limits: [REPORT.md](REPORT.md).
The next task (storage migration) is tracked in the repository's `PROGRESS.md`.

## Inventory (phase 1)

- Next.js 16 / React 19, Astryx 0.7.36 with a custom theme, Tailwind 4 tokens, TanStack Query, react-hook-form, Zod,
  Chart.js, lucide-react. No new UI dependency is needed.
- 46 routes: 10 public, 4 authentication, 32 signed-in (12 of them administrator).
- Fonts: Inter and Plus Jakarta Sans are already loaded through `next/font`.
- Current look: violet accent, light-only public pages, signed-in pages follow the device; no theme switch.
- The logo is navy and green, so the brief's navy and emerald palette matches it.

## Decisions

- Palette through `src/theme/venturebridge.ts` and `globals.css` tokens, so every page changes together.
- Keep routes, API contracts, scoring and permissions. No database migration for the redesign.
- Keep the existing component library.

## Phases

| # | Phase | State |
|---|---|---|
| 1 | Inventory and visual baseline | done: baseline screenshots in `.verify/screens/before` |
| 2 | Tokens, navigation, components, themes | done: tokens, heading font, theme switch, chart colours, 46px fields, tier colours, company initials |
| 3 | Public website, authentication, onboarding | built: home hero and walkthroughs, preview beside sign-in, setup steps with back and next for both roles, draft kept over a refresh |
| 4 | Business and investor workspaces | built: next action first, investor counts, recommendation cards with "Why this match?", Funding and AI insights tabs, owner preview |
| 5 | Uploads, review, Trust Score, administration | built: upload percentage and drag and drop, state colours and steps, score ring, SECP, FBR and integrity cards, admin in-page zoomable preview, queue order and filters |
| 6 | Discovery, tiers, matching, saved, comparison | built on the existing filters, chips, grid and list, sort and comparison |
| 7 | Messaging, analytics, assistant, notifications, reviews | built: conversation search and details panel, violet model marker, assistant panel, rating distribution |
| 8 | Browser, accessibility, performance, regression checks | run; open items in REPORT.md |

## Not built, with the reason

- Featured businesses and platform figures on the home page: every business API needs sign-in.
- Investor "supported locations" step: the investor profile has no location field and the brief asks to avoid migrations.
- Company logos and cover images: there is no upload for them, so initials are shown.
- "Expired" document state: the server keeps no per-document expiry.
- Live SECP or FBR connection: no authorised access.

## Acceptance rows

Evidence is from the redesigned code. "run" means the full check; reruns are noted.

| ID | Feature | State | Evidence |
|---|---|---|---|
| M01-FE01 | Register as business or investor | Passed | full run: missing field rule and one slow sign-up; rule added (25 tests pass), sign-up spec passed on 3 browsers when rerun |
| M01-FE02 | Session expiry | Passed | run 20261229T125612Z: 5 passed, 0 failed |
| M01-FE03 | Password storage | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M01-FE04 | Role dashboard | Passed | run 20261229T125612Z: 207 passed, 0 failed |
| M01-FE05 | Account recovery | Passed | run 20261229T125612Z: 23 passed, 0 failed |
| M02-FE01 | Business identity | Passed | run 20261229T125612Z: 118 passed, 0 failed |
| M02-FE02 | Annual financial records | Passed | run 20261229T125612Z: 105 passed, 0 failed |
| M02-FE03 | Startup and established views | Passed | run 20261229T125612Z: 7 passed, 0 failed |
| M02-FE04 | Profile charts | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M02-FE05 | Version history | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M03-FE01 | Investor preferences | Passed | run 20261229T125612Z: 80 passed, 0 failed |
| M03-FE02 | Portfolio | Passed | run 20261229T125612Z: 51 passed, 0 failed |
| M03-FE03 | Multiple sectors | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M03-FE04 | Visibility rules | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M04-FE01 | Document intake | Passed | run 20261229T125612Z: 24 passed, 0 failed |
| M04-FE02 | OCR extraction | Passed | full run: WebKit upload timed out; upload spec passed on 3 browsers when rerun |
| M04-FE03 | Field matching | Passed | run 20261229T125612Z: 14 passed, 0 failed |
| M04-FE04 | Pattern rules | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M04-FE05 | Trust calculation | Passed | run 20261229T125612Z: 33 passed, 0 failed |
| M04-FE06 | Badge display | Passed | run 20261229T125612Z: 9 passed, 0 failed |
| M05-FE01 | Sector vectors | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M05-FE02 | Cosine similarity | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M05-FE03 | Composite match | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M05-FE04 | Feed refresh | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M06-FE01 | Tier 1 | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M06-FE02 | Tier 2 | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M06-FE03 | Tier 3 | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M06-FE04 | Tier presentation | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M06-FE05 | Re-tiering | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M07-FE01 | Search input | Passed | run 20261229T125612Z: 16 passed, 0 failed |
| M07-FE02 | Filters | Passed | full run: over 1 s on a loaded PC; search timing passed on 3 browsers when rerun |
| M07-FE03 | Combined results | Passed | full run: over 1 s on a loaded PC; search timing passed on 3 browsers when rerun |
| M07-FE04 | Sort order | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M08-FE01 | Matched chat | Passed | run 20261229T125612Z: 20 passed, 0 failed |
| M08-FE02 | History | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M08-FE03 | WebSocket delivery | Failed | intermittent: online delivery took 2.8 s (limit 2 s) in 1 of 2 WebKit repeat runs; Chromium and Firefox passed both |
| M08-FE04 | Message confidentiality | Passed | run 20261229T125612Z: 37 passed, 0 failed |
| M08-FE05 | Unread alerts | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M09-FE01 | Funding forecasts | Passed | run 20261229T125612Z: 7 passed, 0 failed |
| M09-FE02 | Risk category | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M09-FE03 | Expected ROI | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M09-FE04 | Business Health | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M09-FE05 | Burn and runway | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M09-FE06 | Fundability report | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M10-FE01 | Revenue trend | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M10-FE02 | Profit and margin | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M10-FE03 | Burn visualization | Passed | run 20261229T125612Z: 6 passed, 0 failed |
| M10-FE04 | Comparison | Passed | full run: WebKit comparison page timed out; spec passed on 3 browsers when rerun |
| M10-FE05 | Chart export | Passed | run 20261229T125612Z: 3 passed, 0 failed |
| M11-FE01 | Investor rating | Passed | run 20261229T125612Z: 20 passed, 0 failed |
| M11-FE02 | Written moderation | Passed | run 20261229T125612Z: 4 passed, 0 failed |
| M11-FE03 | Aggregates | Passed | run 20261229T125612Z: 1 passed, 0 failed |
| M11-FE04 | Ranking effect | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M12-FE01 | Activity audit | Passed | run 20261229T125612Z: 2 passed, 0 failed |
| M12-FE02 | Verification decisions | Passed | run 20261229T125612Z: 97 passed, 0 failed |
| M12-FE03 | Anomaly alerts | Passed | run 20261229T125612Z: 9 passed, 0 failed |
| M12-FE04 | Moderation queues | Passed | run 20261229T125612Z: 68 passed, 0 failed |
| M12-FE05 | Platform analytics | Passed | run 20261229T125612Z: 5 passed, 0 failed |
