# Screen inventory (baseline)

Captured from the production build before the redesign, at 1440, 768 and 390px (screenshots in `before/`).
API calls are those made while loading each screen; session calls are omitted.

| Route | Role | API calls on load |
|---|---|---|
| `/` | public | none |
| `/explore` | public | none |
| `/how-it-works` | public | none |
| `/for-businesses` | public | none |
| `/for-investors` | public | none |
| `/about` | public | none |
| `/faq` | public | none |
| `/contact` | public | none |
| `/privacy` | public | none |
| `/terms` | public | none |
| `/login` | public | none |
| `/register` | public | none |
| `/forgot-password` | public | none |
| `/reset-password` | public | none |
| `/dashboard` | business | `GET /api/businesses/me`<br>`GET /api/businesses/me/financials`<br>`GET /api/businesses/{id}/analytics`<br>`GET /api/businesses/{id}/charts/revenue`<br>`GET /api/conversations`<br>`GET /api/notifications`<br>`GET /api/verification/status` |
| `/dashboard/business-profile` | business | `GET /api/businesses/me`<br>`GET /api/notifications` |
| `/dashboard/financials` | business | `GET /api/businesses/me`<br>`GET /api/businesses/me/financials`<br>`GET /api/businesses/{id}/charts/revenue`<br>`GET /api/notifications` |
| `/dashboard/versions` | business | `GET /api/businesses/me/versions`<br>`GET /api/notifications` |
| `/dashboard/verification` | business | `GET /api/notifications`<br>`GET /api/verification/history`<br>`GET /api/verification/review`<br>`GET /api/verification/status` |
| `/dashboard/fundability-report` | business | `GET /api/businesses/me`<br>`GET /api/businesses/{id}/analytics`<br>`GET /api/notifications` |
| `/dashboard/ranking` | business | `GET /api/businesses/me`<br>`GET /api/businesses/me/jobs`<br>`GET /api/businesses/{id}/tier`<br>`GET /api/notifications` |
| `/dashboard/reviews` | business | `GET /api/businesses/me`<br>`GET /api/businesses/{id}/reviews`<br>`GET /api/notifications` |
| `/dashboard/interested-investors` | business | `GET /api/businesses/me/interested-investors`<br>`GET /api/notifications` |
| `/dashboard/investors` | business | `GET /api/notifications`<br>`GET /api/search` |
| `/dashboard/analytics` | business | `GET /api/businesses/me`<br>`GET /api/businesses/{id}/analytics`<br>`GET /api/businesses/{id}/assessment`<br>`GET /api/businesses/{id}/assessments`<br>`GET /api/businesses/{id}/charts/burn`<br>`GET /api/businesses/{id}/charts/growth`<br>`GET /api/businesses/{id}/charts/profit`<br>`GET /api/businesses/{id}/charts/revenue`<br>`GET /api/businesses/{id}/predictions`<br>`GET /api/businesses/{id}/v3-assessment`<br>`GET /api/businesses/{id}/v3-assessments`<br>`GET /api/notifications` |
| `/dashboard/messages` | business | `GET /api/conversations`<br>`GET /api/introductions`<br>`GET /api/notifications` |
| `/dashboard/assistant` | business | `GET /api/assistant/conversations`<br>`GET /api/notifications` |
| `/dashboard/notifications` | business | `GET /api/notifications`<br>`GET /api/notifications/unread-count` |
| `/dashboard/settings` | business | `GET /api/notifications`<br>`GET /api/notifications/preferences` |
| `/dashboard/investors/1` | business | `GET /api/investors/{id}`<br>`GET /api/notifications` |
| `/dashboard` | investor | `GET /api/conversations`<br>`GET /api/investors/me`<br>`GET /api/investors/me/portfolio`<br>`GET /api/notifications`<br>`GET /api/recommendations` |
| `/dashboard/recommendations` | investor | `GET /api/investors/me`<br>`GET /api/notifications`<br>`GET /api/recommendations` |
| `/dashboard/discover` | investor | `GET /api/notifications`<br>`GET /api/search` |
| `/dashboard/rankings` | investor | `GET /api/notifications`<br>`GET /api/rankings` |
| `/dashboard/compare` | investor | `GET /api/notifications`<br>`GET /api/recommendations`<br>`GET /api/search` |
| `/dashboard/investor-profile` | investor | `GET /api/investors/me`<br>`GET /api/notifications` |
| `/dashboard/portfolio` | investor | `GET /api/investors/me/portfolio`<br>`GET /api/notifications` |
| `/dashboard/reviews` | investor | `GET /api/investors/me/reviews`<br>`GET /api/notifications` |
| `/dashboard/businesses/1` | investor | `GET /api/businesses/{id}`<br>`GET /api/businesses/{id}/reviews`<br>`GET /api/businesses/{id}/verification-summary`<br>`GET /api/investors/me/saved-businesses`<br>`GET /api/notifications` |
| `/dashboard/messages` | investor | `GET /api/conversations`<br>`GET /api/introductions`<br>`GET /api/notifications` |
| `/dashboard` | admin | `GET /api/admin/analytics`<br>`GET /api/admin/audit-logs`<br>`GET /api/admin/verifications` |
| `/dashboard/admin` | admin | `GET /api/admin/analytics`<br>`GET /api/admin/audit-logs`<br>`GET /api/admin/verifications` |
| `/dashboard/admin/users` | admin | `GET /api/admin/users` |
| `/dashboard/admin/businesses` | admin | `GET /api/search` |
| `/dashboard/admin/investors` | admin | `GET /api/search` |
| `/dashboard/admin/verification` | admin | `GET /api/admin/verifications`<br>`GET /api/admin/warning-lists` |
| `/dashboard/admin/fraud` | admin | `GET /api/admin/alerts` |
| `/dashboard/admin/moderation` | admin | `GET /api/admin/moderation` |
| `/dashboard/admin/reports` | admin | `GET /api/admin/reports` |
| `/dashboard/admin/audit` | admin | `GET /api/admin/audit-logs` |
| `/dashboard/admin/analytics` | admin | `GET /api/admin/analytics`<br>`GET /api/admin/analytics/timeseries` |
| `/dashboard/admin/jobs` | admin | `GET /api/admin/jobs` |
| `/dashboard/admin/models` | admin | `GET /api/admin/model-comparisons`<br>`GET /api/admin/models` |
