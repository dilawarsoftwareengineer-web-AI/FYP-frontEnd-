# Administrator access review (specification 4-7)

Updated 27 December 2026. "Before" is `origin/main` at `d3c9fcf`; "after" is this branch.

## What changed

| ID | Feature | Page | Before | After | Evidence |
|---|---|---|---|---|---|
| C01 | Owner CNIC on a business profile | `/dashboard/businesses/{id}` | Administrator received the full number; investor received a masked one | Administrator sees it masked; investor does not receive it | `test_admin_access.py` |
| C02 | Uploaded document file | `/dashboard/admin/verification` | Administrator downloaded the original | A redacted image only; withheld (409) if redaction is not possible | Real-OCR redaction on 6 synthetic images |
| C03 | Profile version history | `/dashboard/businesses/{id}` | No administrator view | Read-only, CNIC masked, view audited | R009 below |
| C04 | Review queue | `/dashboard/admin/verification` | Listed by badge, so a Verified business with a new upload was not listed | "Awaiting review" lists every undecided submission | `09-verification-flow.spec.ts` |
| C05 | Decisions | same | Could decide on a replaced file or repeat a decision | Stale or repeated decisions refused (409) | `test_admin_access.py` |
| C06 | Administrator accounts | `/dashboard/admin/users` | One administrator could deactivate another | Refused (403) | `test_admin_access.py` |
| C07 | Official checks and TS-2 preview | `/dashboard/admin/verification` | Not present | Record portal outcomes; preview only | `10-official-checks.spec.ts` |

Limit of C02: redaction relies on OCR finding the numbers. A number OCR cannot read may stay visible.

## What an administrator may and may not do

**May:** manage business and investor accounts, read profiles (identifiers masked), view redacted evidence,
approve, reject or ask for a new copy with a reason, record official-portal outcomes, decide fraud alerts,
reviews and reports, import warning lists, run jobs and read audit logs. Views and decisions are audited.

**May not:** read chat messages or assistant conversations, edit a business's profile or figures, see a full
CNIC or account number, download an original upload, change another administrator, or act as another user.

## Pages by role

The sidebar and the page guard use `src/lib/navigation.ts`; the server rules below are what protect data.

| Pages | Business | Investor | Admin |
|---|---|---|---|
| `/dashboard/admin/*` | no | no | yes |
| Business profile, financials, versions, verification, ranking, analytics, fundability report, interested investors | yes | no | no |
| Recommendations, compare, investor profile, portfolio | no | yes | no |
| Discover, rankings, a business page | no | yes | yes |
| Discover investors | yes | no | yes |
| Messages, reviews | yes | yes | no |
| Overview, assistant, settings, notifications | yes | yes | yes |

## Every API route

Generated from the declared policy in `backend/tests/security/test_authz_matrix.py`, which fails if a route
is missing from it and checks that other roles are refused. `view` is a read, `manage` a change; the
columns are Business / Investor / Admin. Ownership inside a role (a user's own records only) is enforced
separately and covered by the same tests.

| ID | Method and path | Before | After | Change |
|---|---|---|---|---|
| R001 | `POST /api/account/deletion` | manage / manage / manage | manage / manage / manage |  |
| R002 | `POST /api/account/documents/purge` | manage / none / none | manage / none / none |  |
| R003 | `GET /api/admin/alerts` | none / none / view | none / none / view |  |
| R004 | `POST /api/admin/alerts/batch` | none / none / manage | none / none / manage |  |
| R005 | `PATCH /api/admin/alerts/{alert_id}` | none / none / manage | none / none / manage |  |
| R006 | `GET /api/admin/analytics` | none / none / view | none / none / view |  |
| R007 | `GET /api/admin/analytics/timeseries` | none / none / view | none / none / view |  |
| R008 | `GET /api/admin/audit-logs` | none / none / view | none / none / view |  |
| R009 | `GET /api/admin/businesses/{business_id}/versions` | - | none / none / view | new route |
| R010 | `POST /api/admin/documents/{document_id}/corrections` | none / none / manage | none / none / manage |  |
| R011 | `GET /api/admin/documents/{document_id}/file` | none / none / view | none / none / view |  |
| R012 | `POST /api/admin/documents/{document_id}/review` | none / none / manage | none / none / manage |  |
| R013 | `GET /api/admin/jobs` | none / none / view | none / none / view |  |
| R014 | `POST /api/admin/jobs/run/{kind}` | none / none / manage | none / none / manage |  |
| R015 | `POST /api/admin/jobs/{job_id}/retry` | none / none / manage | none / none / manage |  |
| R016 | `GET /api/admin/model-comparisons` | none / none / view | none / none / view |  |
| R017 | `GET /api/admin/models` | none / none / view | none / none / view |  |
| R018 | `GET /api/admin/moderation` | none / none / view | none / none / view |  |
| R019 | `POST /api/admin/moderation/batch` | none / none / manage | none / none / manage |  |
| R020 | `PATCH /api/admin/moderation/{review_id}` | none / none / manage | none / none / manage |  |
| R021 | `GET /api/admin/official-checks/{business_id}` | - | none / none / view | new route |
| R022 | `POST /api/admin/official-checks/{business_id}` | - | none / none / manage | new route |
| R023 | `POST /api/admin/official-checks/{business_id}/exemption/decision` | - | none / none / manage | new route |
| R024 | `POST /api/admin/official-checks/{business_id}/{kind}/lookup` | - | none / none / manage | new route |
| R025 | `GET /api/admin/platform-snapshots` | none / none / view | none / none / view |  |
| R026 | `GET /api/admin/privacy/deletion-requests` | none / none / view | none / none / view |  |
| R027 | `GET /api/admin/reports` | none / none / view | none / none / view |  |
| R028 | `PATCH /api/admin/reports/{report_id}` | none / none / manage | none / none / manage |  |
| R029 | `GET /api/admin/review-reports` | none / none / view | none / none / view |  |
| R030 | `PATCH /api/admin/review-reports/{report_id}` | none / none / manage | none / none / manage |  |
| R031 | `GET /api/admin/users` | none / none / view | none / none / view |  |
| R032 | `POST /api/admin/users/batch` | none / none / manage | none / none / manage |  |
| R033 | `PATCH /api/admin/users/{user_id}` | none / none / manage | none / none / manage |  |
| R034 | `GET /api/admin/verifications` | none / none / view | none / none / view |  |
| R035 | `POST /api/admin/verifications/batch-override` | none / none / manage | none / none / manage |  |
| R036 | `GET /api/admin/verifications/{business_id}` | none / none / view | none / none / view |  |
| R037 | `POST /api/admin/verifications/{business_id}/appeal` | none / none / manage | none / none / manage |  |
| R038 | `GET /api/admin/verifications/{business_id}/checks` | none / none / view | none / none / view |  |
| R039 | `POST /api/admin/verifications/{business_id}/checks/{check_id}/override` | none / none / manage | none / none / manage |  |
| R040 | `POST /api/admin/verifications/{business_id}/checks/{code}` | none / none / manage | none / none / manage |  |
| R041 | `POST /api/admin/verifications/{business_id}/complaint` | none / none / manage | none / none / manage |  |
| R042 | `POST /api/admin/verifications/{business_id}/documents/{document_id}/request-reupload` | none / none / manage | none / none / manage |  |
| R043 | `POST /api/admin/verifications/{business_id}/override` | none / none / manage | none / none / manage |  |
| R044 | `GET /api/admin/warning-lists` | none / none / view | none / none / view |  |
| R045 | `POST /api/admin/warning-lists` | none / none / manage | none / none / manage |  |
| R046 | `GET /api/analytics/model` | view / view / view | view / view / view |  |
| R047 | `POST /api/assistant/ask` | manage / manage / manage | manage / manage / manage |  |
| R048 | `GET /api/assistant/conversations` | view / view / view | view / view / view |  |
| R049 | `POST /api/assistant/conversations` | manage / manage / manage | manage / manage / manage |  |
| R050 | `DELETE /api/assistant/conversations/{conversation_id}` | manage / manage / manage | manage / manage / manage |  |
| R051 | `GET /api/assistant/conversations/{conversation_id}/messages` | view / view / view | view / view / view |  |
| R052 | `POST /api/assistant/conversations/{conversation_id}/messages` | manage / manage / manage | manage / manage / manage |  |
| R053 | `POST /api/assistant/messages/{message_id}/retry` | manage / manage / manage | manage / manage / manage |  |
| R054 | `GET /api/assistant/status` | view / view / view | view / view / view |  |
| R055 | `POST /api/auth/change-password` | manage / manage / manage | manage / manage / manage |  |
| R056 | `GET /api/auth/csrf` | public / public / public | public / public / public |  |
| R057 | `POST /api/auth/forgot-password` | public / public / public | public / public / public |  |
| R058 | `POST /api/auth/login` | public / public / public | public / public / public |  |
| R059 | `POST /api/auth/logout` | public / public / public | public / public / public |  |
| R060 | `GET /api/auth/me` | view / view / view | view / view / view |  |
| R061 | `POST /api/auth/register` | public / public / public | public / public / public |  |
| R062 | `POST /api/auth/reset-password` | public / public / public | public / public / public |  |
| R063 | `GET /api/businesses/me` | view / none / none | view / none / none |  |
| R064 | `PUT /api/businesses/me` | manage / none / none | manage / none / none |  |
| R065 | `GET /api/businesses/me/financials` | view / none / none | view / none / none |  |
| R066 | `POST /api/businesses/me/financials` | manage / none / none | manage / none / none |  |
| R067 | `DELETE /api/businesses/me/financials/{year}` | manage / none / none | manage / none / none |  |
| R068 | `PUT /api/businesses/me/financials/{year}` | manage / none / none | manage / none / none |  |
| R069 | `GET /api/businesses/me/fundability-report` | view / none / none | view / none / none |  |
| R070 | `POST /api/businesses/me/fundability-report/jobs` | manage / none / none | manage / none / none |  |
| R071 | `GET /api/businesses/me/interested-investors` | view / none / none | view / none / none |  |
| R072 | `GET /api/businesses/me/jobs` | view / none / none | view / none / none |  |
| R073 | `PATCH /api/businesses/me/registration` | - | manage / none / none | new route |
| R074 | `POST /api/businesses/me/return-exemption` | - | manage / none / none | new route |
| R075 | `GET /api/businesses/me/verification` | - | view / none / none | new route |
| R076 | `GET /api/businesses/me/versions` | view / none / none | view / none / none |  |
| R077 | `GET /api/businesses/me/versions/{version_id}` | view / none / none | view / none / none |  |
| R078 | `GET /api/businesses/{business_id}` | view / view / view | view / view / view |  |
| R079 | `GET /api/businesses/{business_id}/analytics` | view / view / view | view / view / view |  |
| R080 | `GET /api/businesses/{business_id}/assessment` | view / none / view | view / none / view |  |
| R081 | `GET /api/businesses/{business_id}/assessments` | view / none / view | view / none / view |  |
| R082 | `GET /api/businesses/{business_id}/charts/{chart_type}` | view / view / view | view / view / view |  |
| R083 | `GET /api/businesses/{business_id}/predictions` | view / view / view | view / view / view |  |
| R084 | `GET /api/businesses/{business_id}/reviews` | view / view / view | view / view / view |  |
| R085 | `POST /api/businesses/{business_id}/reviews` | none / manage / none | none / manage / none |  |
| R086 | `GET /api/businesses/{business_id}/tier` | view / view / view | view / view / view |  |
| R087 | `POST /api/businesses/{business_id}/tier/recompute` | none / none / manage | none / none / manage |  |
| R088 | `GET /api/businesses/{business_id}/v3-assessment` | view / none / view | view / none / view |  |
| R089 | `POST /api/businesses/{business_id}/v3-assessment` | manage / none / manage | manage / none / manage |  |
| R090 | `GET /api/businesses/{business_id}/v3-assessments` | view / none / view | view / none / view |  |
| R091 | `GET /api/businesses/{business_id}/verification-summary` | view / view / view | view / view / view |  |
| R092 | `GET /api/chat-keys/me` | view / view / none | view / view / none |  |
| R093 | `PUT /api/chat-keys/me` | manage / manage / none | manage / manage / none |  |
| R094 | `GET /api/compare/report` | none / view / none | none / view / none |  |
| R095 | `GET /api/conversations` | view / view / none | view / view / none |  |
| R096 | `POST /api/conversations` | manage / manage / none | manage / manage / none |  |
| R097 | `GET /api/conversations/{conv_id}/messages` | view / view / view | view / view / view |  |
| R098 | `POST /api/conversations/{conv_id}/messages` | manage / manage / manage | manage / manage / manage |  |
| R099 | `POST /api/conversations/{conv_id}/read` | manage / manage / manage | manage / manage / manage |  |
| R100 | `POST /api/documents` | manage / none / none | manage / none / none |  |
| R101 | `DELETE /api/documents/{document_id}` | manage / none / none | manage / none / none |  |
| R102 | `GET /api/documents/{document_id}/file` | view / none / none | view / none / none |  |
| R103 | `GET /api/health` | public / public / public | public / public / public |  |
| R104 | `GET /api/introductions` | view / view / none | view / view / none |  |
| R105 | `POST /api/introductions` | none / manage / none | none / manage / none |  |
| R106 | `POST /api/introductions/{intro_id}/respond` | manage / none / none | manage / none / none |  |
| R107 | `GET /api/investors/me` | none / view / none | none / view / none |  |
| R108 | `PUT /api/investors/me` | none / manage / none | none / manage / none |  |
| R109 | `GET /api/investors/me/portfolio` | none / view / none | none / view / none |  |
| R110 | `POST /api/investors/me/portfolio` | none / manage / none | none / manage / none |  |
| R111 | `DELETE /api/investors/me/portfolio/{entry_id}` | none / manage / none | none / manage / none |  |
| R112 | `PUT /api/investors/me/portfolio/{entry_id}` | none / manage / none | none / manage / none |  |
| R113 | `GET /api/investors/me/reviews` | none / view / none | none / view / none |  |
| R114 | `GET /api/investors/me/saved-businesses` | none / view / none | none / view / none |  |
| R115 | `DELETE /api/investors/me/saved-businesses/{business_id}` | none / manage / none | none / manage / none |  |
| R116 | `PUT /api/investors/me/saved-businesses/{business_id}` | none / manage / none | none / manage / none |  |
| R117 | `GET /api/investors/{investor_id}` | view / view / view | view / view / view |  |
| R118 | `GET /api/jobs/{job_id}` | view / none / view | view / none / view |  |
| R119 | `GET /api/jobs/{job_id}/report` | view / none / view | view / none / view |  |
| R120 | `GET /api/notifications` | view / view / view | view / view / view |  |
| R121 | `GET /api/notifications/preferences` | view / view / view | view / view / view |  |
| R122 | `PUT /api/notifications/preferences` | manage / manage / manage | manage / manage / manage |  |
| R123 | `POST /api/notifications/read-all` | manage / manage / manage | manage / manage / manage |  |
| R124 | `GET /api/notifications/unread-count` | view / view / view | view / view / view |  |
| R125 | `PATCH /api/notifications/{notification_id}/read` | manage / manage / manage | manage / manage / manage |  |
| R126 | `POST /api/notifications/{notification_id}/read` | manage / manage / manage | manage / manage / manage |  |
| R127 | `PATCH /api/notifications/{notification_id}/unread` | manage / manage / manage | manage / manage / manage |  |
| R128 | `POST /api/notifications/{notification_id}/unread` | manage / manage / manage | manage / manage / manage |  |
| R129 | `GET /api/rankings` | none / view / view | none / view / view |  |
| R130 | `GET /api/recommendations` | none / view / none | none / view / none |  |
| R131 | `GET /api/recommendations/feedback` | none / view / none | none / view / none |  |
| R132 | `DELETE /api/recommendations/{business_id}/feedback` | none / manage / none | none / manage / none |  |
| R133 | `PUT /api/recommendations/{business_id}/feedback` | none / manage / none | none / manage / none |  |
| R134 | `POST /api/reports` | manage / manage / none | manage / manage / none |  |
| R135 | `POST /api/reviews/{review_id}/report` | manage / manage / none | manage / manage / none |  |
| R136 | `GET /api/search` | view / view / view | view / view / view |  |
| R137 | `GET /api/sectors` | view / view / view | view / view / view |  |
| R138 | `POST /api/verification/appeal` | manage / none / none | manage / none / none |  |
| R139 | `PUT /api/verification/declarations` | manage / none / none | manage / none / none |  |
| R140 | `PUT /api/verification/details` | manage / none / none | manage / none / none |  |
| R141 | `GET /api/verification/history` | view / none / none | view / none / none |  |
| R142 | `POST /api/verification/recompute` | manage / none / none | manage / none / none |  |
| R143 | `GET /api/verification/review` | view / none / none | view / none / none |  |
| R144 | `GET /api/verification/status` | view / none / none | view / none / none |  |
