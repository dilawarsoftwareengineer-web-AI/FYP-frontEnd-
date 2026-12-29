# Website redesign progress

Brief: VentureBridge_Website_UI_UX_Master_Prompt.md (29 December 2026). Branch: `feature/website-redesign`,
from `feature/admin-access-ai`. Not to be pushed or deployed.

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
| 1 | Inventory and visual baseline | routes and theme inventoried; baseline screenshots pending |
| 2 | Tokens, navigation, components, themes | not started |
| 3 | Public website, authentication, onboarding | not started |
| 4 | Business and investor workspaces | not started |
| 5 | Uploads, review, Trust Score, administration | not started |
| 6 | Discovery, tiers, matching, saved, comparison | not started |
| 7 | Messaging, analytics, assistant, notifications, reviews | not started |
| 8 | Browser, accessibility, performance, regression checks | not started |

## Acceptance rows

State is Passed, Failed, Blocked or Not run for the redesigned website. Earlier audit results are in
`docs/testing/REQUIREMENTS_MATRIX.csv` and do not count until rerun on the redesign.

| ID | Feature | State | Evidence |
|---|---|---|---|
| M01-FE01 | Register as business or investor | Not run | |
| M01-FE02 | Session expiry | Not run | |
| M01-FE03 | Password storage | Not run | |
| M01-FE04 | Role dashboard | Not run | |
| M01-FE05 | Account recovery | Not run | |
| M02-FE01 | Business identity | Not run | |
| M02-FE02 | Annual financial records | Not run | |
| M02-FE03 | Startup and established views | Not run | |
| M02-FE04 | Profile charts | Not run | |
| M02-FE05 | Version history | Not run | |
| M03-FE01 | Investor preferences | Not run | |
| M03-FE02 | Portfolio | Not run | |
| M03-FE03 | Multiple sectors | Not run | |
| M03-FE04 | Visibility rules | Not run | |
| M04-FE01 | Document intake | Not run | |
| M04-FE02 | OCR extraction | Not run | |
| M04-FE03 | Field matching | Not run | |
| M04-FE04 | Pattern rules | Not run | |
| M04-FE05 | Trust calculation | Not run | |
| M04-FE06 | Badge display | Not run | |
| M05-FE01 | Sector vectors | Not run | |
| M05-FE02 | Cosine similarity | Not run | |
| M05-FE03 | Composite match | Not run | |
| M05-FE04 | Feed refresh | Not run | |
| M06-FE01 | Tier 1 | Not run | |
| M06-FE02 | Tier 2 | Not run | |
| M06-FE03 | Tier 3 | Not run | |
| M06-FE04 | Tier presentation | Not run | |
| M06-FE05 | Re-tiering | Not run | |
| M07-FE01 | Search input | Not run | |
| M07-FE02 | Filters | Not run | |
| M07-FE03 | Combined results | Not run | |
| M07-FE04 | Sort order | Not run | |
| M08-FE01 | Matched chat | Not run | |
| M08-FE02 | History | Not run | |
| M08-FE03 | WebSocket delivery | Not run | |
| M08-FE04 | Message confidentiality | Not run | |
| M08-FE05 | Unread alerts | Not run | |
| M09-FE01 | Funding forecasts | Not run | |
| M09-FE02 | Risk category | Not run | |
| M09-FE03 | Expected ROI | Not run | |
| M09-FE04 | Business Health | Not run | |
| M09-FE05 | Burn and runway | Not run | |
| M09-FE06 | Fundability report | Not run | |
| M10-FE01 | Revenue trend | Not run | |
| M10-FE02 | Profit and margin | Not run | |
| M10-FE03 | Burn visualization | Not run | |
| M10-FE04 | Comparison | Not run | |
| M10-FE05 | Chart export | Not run | |
| M11-FE01 | Investor rating | Not run | |
| M11-FE02 | Written moderation | Not run | |
| M11-FE03 | Aggregates | Not run | |
| M11-FE04 | Ranking effect | Not run | |
| M12-FE01 | Activity audit | Not run | |
| M12-FE02 | Verification decisions | Not run | |
| M12-FE03 | Anomaly alerts | Not run | |
| M12-FE04 | Moderation queues | Not run | |
| M12-FE05 | Platform analytics | Not run | |
