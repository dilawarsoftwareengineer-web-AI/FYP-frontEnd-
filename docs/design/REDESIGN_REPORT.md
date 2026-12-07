# VentureBridge frontend redesign report

## Before and after
- **Public and auth pages:** the homepage, for-businesses, for-investors, how-it-works, faq and contact were rebuilt to spec 4.1. Auth (spec 4.2) now has a split layout with a navy panel at 1024px and wider, Show/Hide on passwords, a live password checklist, radio-card role choice and inline alerts.
- **Business portal** (overview, profile, financials, versions, verification, investors, analytics, fundability report, reviews): rebuilt to specs 4.3, 4.5 and 4.7. Pages have KPI tiles, sticky save bars and confirm dialogs in place of `window.confirm`.
- **Investor portal** (discover, compare, recommendations, overview, business detail, profile, portfolio, notifications, assistant, messages, settings): rebuilt to specs 4.4, 4.6 and 4.8. Filter state is kept in the URL.
- **Admin portal** (overview, users, audit, fraud, moderation, verification, analytics): rebuilt to specs 4.10 and 4.11. Tables are dense and each panel has its own loading, empty and error states.
- All API calls, query keys, routes and auth behaviour are unchanged.

## Checks run (real results)
| Check | Result |
|---|---|
| `npx tsc --noEmit` | 0 errors |
| `npx eslint src` | First run: 4 errors. After fixes: 0 errors, 7 warnings (unused imports in `src/test/fixtures/legacy-mock-data`). |
| `npx vitest run` | 5 files, 42/42 tests passed |
| `npx next build` | First run stopped on Next's security-upgrade notice. The retry compiled and finished. |
| Playwright on `next start -p 3799` | 13 public and auth pages captured at 390px and 1440px (26 screenshots). On every page, `scrollWidth` equals the viewport width (no horizontal overflow), and no links have an empty or `#` href. |

### Fixes made by the verifier
- `src/app/(platform)/dashboard/discover/business-table.tsx`:
  - The search box now picks up URL `q` changes during render. It previously used `setState` inside an effect.
  - The `useMemo` dependency is now a precomputed `paramsKey` instead of an inline `JSON.stringify(params)`.
- `src/components/layout/app-shell.tsx`:
  - The drawer now closes on route change during render instead of in an effect.
  - The collapsed setting read from localStorage is now applied with `queueMicrotask`.

## Remaining issues
1. **Backend was down during the check.** `http://localhost:8765` gave no response, so I could not log in with the demo accounts. The admin, business and investor dashboards have not been screenshotted or checked in a browser. Re-run the Playwright pass once the backend is up.
2. **Next.js security notice.** Next.js reported that this version has a known security vulnerability and recommends upgrading (`next upgrade --agent=security`). I did not run the upgrade.
3. **Duplicate logo on desktop auth pages.** At 1440px the auth pages show the VentureBridge brand twice: once in the navy panel and once above the form. This is minor.
4. **Spec items left out for lack of backend support.** Each page agent listed these in its own report. They include: interested-investors table, match column, review reporting, factor weights, analytics period and projection, saved/dismissed recommendations, notification preferences, compare PDF, batch admin actions, document preview and OCR confidence, request re-upload, and service status.
5. **Admin businesses page.** The top-bar `?q=` search does nothing there, because the shared `BusinessSearch` component has no prop for starting search text.
6. **Approximations.**
   - Compare allows 3 businesses, not the 4 in the spec.
   - The Notifications Unread tab filters only the current page.
   - Admin "waiting" times are measured from `updated_at`.
   - Audit Export CSV includes only the current page.
7. **Screenshots in marketing pages.** There are no product screenshots in `/public`, so the marketing pages use factual text panels where the spec shows screenshots.
