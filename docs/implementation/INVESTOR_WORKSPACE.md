# Investor workspace (specification 7.4)

Updated 28 December 2026. Sources read: SRS and SDS "VentureBridge_SRS_SDS_FYP-II_Complete (1).docx".
Existing routes are kept (the specification's `/investor/*` routes were suggestions).

## Cause of the wrong landing page

The account bar and cached data could keep the previous account after a switch. Identity is now switched
before anything renders, a return path is followed only if the role may open it, and investors land on
the Discovery Feed (`08-account-switch.spec.ts`, `07-role-navigation.spec.ts`).

## Traceability

"API" tests are in `backend/tests`, "UI" tests in `e2e/specs`. Run results are in
`docs/testing/ADMIN_ACCESS_AI_TEST_REPORT.md`.

| Requirement | Screen | Endpoint | Test | State |
|---|---|---|---|---|
| Landing, navigation, boundaries (FR-1.4, BR-1) | sidebar, `/dashboard/recommendations` | `/api/auth/me` | UI 07, 08; authorization matrix | built |
| Preferences and portfolio (FR-3, BR-7) | `/dashboard/investor-profile`, `/dashboard/portfolio` | `/api/investors/me*` | `test_investor_profile_validation_and_portfolio`; UI W10 | built |
| Recommendations (FR-5, BR-5) | Discovery Feed | `/api/recommendations` | `test_br5_recommendations_investor_only_and_verified_only`; UI W11 | built; formula unchanged |
| Search, filters, sort (FR-7) | `/dashboard/discover` | `/api/search` | `test_search_filters_and_sort`; UI W12 | built |
| Business view (FR-2.4, FR-9, FR-10) | `/dashboard/businesses/{id}` | business, analytics, verification summary, reviews | UI W12/W13 | built |
| Compare 2 to 5 (FR-10.4) | `/dashboard/compare` | `/api/compare/report` | `test_compare_pdf`; UI W12/W13 | built; sixth selection refused |
| Matched chat (FR-8, BR-8) | `/dashboard/messages` | conversations, `/ws/chat` | `test_matched_chat_encrypted_history_and_unread`, `test_e2e_chat.py`; UI W14, W15 | built |
| Ratings and moderation (FR-11, BR-9, BR-10) | business view, admin moderation | reviews | `test_rating_replace_and_moderation_flow`; UI W16-W18 | built |
| Assistant privacy and introductions only | `/dashboard/assistant` | assistant | `test_investor_sees_only_verified_businesses_by_name` | built |

**Match rule used for chat (open item TBD-4):** a recommendation above 0, or an accepted introduction.
Please confirm.

**Chat protection:** message text is encrypted in the browser and the server stores only ciphertext
(`test_server_cannot_read_messages_or_private_keys`). The server still delivers the public keys, so this
does not protect against a server that replaces them.

## Timings

| Target | Measured | Condition |
|---|---|---|
| Feed within 5 s for 1,000 profiles | 1.5 s first run, 0.6 s after | service function, SQLite, synthetic profiles (`recommendation_perf.json`) |
| Result count updates within 1 s | not measured | |
| Online message delivery within 2 s | not measured | the two-browser test passes but does not time it |

## Gaps

- Search text, sort and page on the Discovery Feed are not kept when you open a business and go back;
  Discover keeps its filters in the address. Scroll position is not restored on either.
- The business view's back link goes to Discover, also when you came from the feed or Compare.
- The two-investor demonstration with the specification's example preferences and before/after
  screenshots has not been run.
