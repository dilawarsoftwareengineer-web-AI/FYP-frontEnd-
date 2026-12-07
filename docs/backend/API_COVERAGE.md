# API Coverage - SRS Chapter 5 (Table 5.2) + MasterPrompt Phase 20

Produced by agent API-COVERAGE on 2026-12-07. The route inventory comes from `app.main.app.openapi()` (plus the WebSocket route in
`app.messaging.api`). Every row in the first table is checked by
`tests/core/test_api_coverage.py::test_every_catalogued_endpoint_is_registered_with_error_docs`.

Test paths are relative to `backend/`. "core" = `tests/core`, "intel" = `tests/intelligence`.

## 1. SRS Table 5.2 (API-01..API-31)
| ID | Method Path | Implementation | Tests |
|---|---|---|---|
| API-01 | POST /api/auth/register | app/auth/api.py | core/test_auth.py::test_register_login_me_logout, ::test_register_rejects_admin_role_duplicate_and_weak_password, core/test_business_rules.py::test_br1 |
| API-02 | POST /api/auth/login | app/auth/api.py (token in HttpOnly cookie, not body - CONTRACT 4) | core/test_auth.py::test_register_login_me_logout, ::test_login_generic_error_and_lockout |
| API-03 | POST /api/auth/forgot-password | app/auth/api.py | core/test_auth.py::test_password_reset_single_use_and_generic |
| API-04 | POST /api/auth/reset-password | app/auth/api.py | core/test_auth.py::test_password_reset_*, core/test_business_rules.py::test_br2 |
| API-05 | GET /api/auth/me | app/auth/api.py | core/test_auth.py::test_register_login_me_logout |
| API-06 | PUT /api/businesses/me | app/businesses/api.py | core/test_profiles.py::test_business_profile_validation, test_business_rules.py::test_br3, ::test_br12 |
| API-07 | GET /api/businesses/{id} | app/businesses/api.py | core/test_profiles.py::test_business_view_permissions_and_cnic_masking |
| API-08 | PUT /api/businesses/me/financials/{year} | app/businesses/api.py | core/test_profiles.py::test_financial_records_duplicate_year_and_decimal |
| API-09 | GET /api/businesses/me/versions | app/businesses/api.py | core/test_profiles.py::test_business_profile_versions_and_audit |
| API-10 | PUT /api/investors/me | app/investors/api.py | core/test_profiles.py::test_investor_profile_validation_and_portfolio |
| API-11 | GET /api/investors/{id} | app/investors/api.py (BR-7) | core/test_profiles.py::test_investor_visibility_br7, test_business_rules.py::test_br7 |
| API-12 | POST /api/documents | app/verification/api.py (INTELLIGENCE) | intel/test_api_integration.py::test_upload_without_ocr_engine_never_verifies, core/test_business_rules.py::test_br3 |
| API-13 | GET /api/verification/status | app/verification/api.py | core/test_business_rules.py::test_br4 |
| API-14 | GET /api/recommendations | app/recommendation/api.py (page/size per CONTRACT 5) | intel/test_api_integration.py::test_recommendations_only_verified, core/test_business_rules.py::test_br5 |
| API-15 | GET /api/search | app/search/api.py | core/test_search.py::test_search_filters_and_sort, ::test_investor_search_visibility |
| API-16 | GET /api/conversations | app/messaging/api.py | core/test_messaging.py::test_matched_chat_encrypted_history_and_unread |
| API-17 | POST /api/conversations | app/messaging/api.py (BR-8) | core/test_messaging.py::test_unmatched_conversation_refused_br8, test_business_rules.py::test_br8 |
| API-18 | GET /api/conversations/{id}/messages | app/messaging/api.py | core/test_messaging.py::test_matched_chat_encrypted_history_and_unread |
| API-19 | WS /ws/chat/{conv_id} | app/messaging/api.py | core/test_messaging.py::test_websocket_delivery_and_auth |
| API-20 | GET /api/notifications | app/notifications/api.py | core/test_api_coverage.py::test_notification_read_unread_cycle, ::test_pagination_bounds_enforced |
| API-21 | GET /api/businesses/{id}/analytics | app/analytics/api.py | intel/test_api_integration.py::test_analytics_and_tier, core/test_business_rules.py::test_br13_br14 |
| API-22 | GET /api/businesses/me/fundability-report | app/analytics/api.py | intel/test_api_integration.py::test_charts_and_report, core/test_business_rules.py::test_br11 |
| API-23 | GET /api/businesses/{id}/charts/{type} | app/visualization/api.py | intel/test_api_integration.py::test_charts_and_report |
| API-24 | POST /api/assistant/ask | app/assistant/api.py | intel/test_api_integration.py::test_assistant_without_key, core/test_business_rules.py::test_br15 |
| API-25 | POST /api/businesses/{id}/reviews | app/reviews/api.py | core/test_reviews_admin.py::test_rating_replace_and_moderation_flow, test_business_rules.py::test_br9 |
| API-26 | GET /api/businesses/{id}/reviews | app/reviews/api.py | core/test_reviews_admin.py::test_rating_replace_and_moderation_flow |
| API-27 | GET /api/admin/audit-logs | app/admin/api.py | core/test_reviews_admin.py::test_verification_override_requires_reason_and_audits |
| API-28 | POST /api/admin/verifications/{id}/override | app/admin/api.py | core/test_reviews_admin.py::test_verification_override_requires_reason_and_audits, test_business_rules.py::test_br12 |
| API-29 | GET /api/admin/alerts | app/admin/api.py | core/test_reviews_admin.py::test_admin_users_and_alerts |
| API-30 | PATCH /api/admin/moderation/{id} | app/admin/api.py | core/test_reviews_admin.py::test_rating_replace_and_moderation_flow |
| API-31 | GET /api/admin/analytics | app/admin/api.py (served by admin, not analytics module) | core/test_reviews_admin.py::test_admin_analytics_matches_counts |

## 2. Endpoints added by API-COVERAGE (this pass)
| Method Path | Requirement | Implementation | Tests |
|---|---|---|---|
| GET /api/investors/me/reviews | FR-11.1, FR-11.2, BR-9 (investor "my reviews"; ratings + review moderation status; paginated) | app/reviews/api.py::my_reviews | core/test_api_coverage.py::test_my_reviews_* (3) |
| POST /api/reports | FR-12.4 "profile reports" (business/investor reports a profile; self-report 400, duplicate open 409, admin 403) | app/reviews/api.py::report_profile, table `profile_reports` in app/reviews/models.py | core/test_api_coverage.py::test_profile_report_flow, ::test_admin_cannot_file_report |
| GET /api/admin/reports | FR-12.4 queue (status filter, paginated) | app/admin/api.py::list_reports | core/test_api_coverage.py::test_profile_report_flow |
| PATCH /api/admin/reports/{id} | FR-12.4, BR-12 (uphold/dismiss, reason required, ModerationRecord + AuditLog, reporter notified, 409 if already resolved) | app/admin/api.py::resolve_report | core/test_api_coverage.py::test_profile_report_flow |
| GET /api/admin/analytics/timeseries?period=&bucket=day\|week | FR-12.5 time series: registrations (total/business/investor), verifications (TrustScoreRecord badge=verified), documents uploaded, reviews, profile reports; zero-filled buckets from real rows only | app/admin/api.py::analytics_timeseries | core/test_api_coverage.py::test_admin_timeseries_* (3) |
| PATCH /api/notifications/{id}/read | CONTRACT 7.1 form (POST variant kept) | app/notifications/api.py | core/test_api_coverage.py::test_notification_read_unread_cycle |
| POST/PATCH /api/notifications/{id}/unread | FR-8.5 read/unread | app/notifications/api.py::mark_unread | core/test_api_coverage.py::test_notification_read_unread_cycle |

## 3. Other implemented routes (contract 7.1 / frontend requests)
auth: logout, csrf, change-password; businesses: GET me, versions/{id}, GET/POST financials, DELETE financials/{year};
investors: GET me, portfolio CRUD; search: /api/sectors; messaging: introductions (list/create/respond), POST messages, POST read;
notifications: unread-count, read-all; admin: users (list/patch), verifications (queue/evidence), documents/{id}/file, alerts PATCH,
moderation GET; verification: recompute; ranking: tier, tier/recompute; analytics: /api/analytics/model; assistant: status; /api/health.
Registration covered by test_api_coverage.py::test_every_catalogued_endpoint_is_registered_with_error_docs for the contract 7.1 subset.

## 4. Business rules BR-1..BR-16 (server-side)
All in `tests/core/test_business_rules.py` (one test per rule; BR-13/14 share one).
| BR | Enforcement | Test |
|---|---|---|
| BR-1 | `require_role`; admin not self-registrable | test_br1_single_role_and_role_isolation |
| BR-2 | bcrypt hashes; hashed single-use expiring reset tokens | test_br2_bcrypt_and_single_use_reset (+ core/test_auth.py reset tests) |
| BR-3 | document upload 409 without profile; profile schema requires name, CNIC, sector, year | test_br3_profile_fields_required_before_documents |
| BR-4 | badge domain; no documents -> not_verified; override reject -> not_verified | test_br4_trust_score_and_badge_domain (+ intel engine tests for formula/threshold) |
| BR-5 | recommendations investor-only, verified-only | test_br5_... (+ intel/test_recommendation.py for weights) |
| BR-6 | unverified -> unranked | test_br6_unverified_business_is_unranked (+ intel/test_ranking.py) |
| BR-7 | investor profile 403 unless viewer business is verified | test_br7_... |
| BR-8 | conversation 403 `not_matched` | test_br8_... |
| BR-9 | only investors rate (1-5); review hidden until approved | test_br9_... |
| BR-10 | rating updates aggregate and triggers tier recompute | test_br10_... |
| BR-11 | fundability report business-only | test_br11_... (peer-group restriction is in app/analytics, tested by INTELLIGENCE) |
| BR-12 | audit for profile edits, overrides, moderation, report resolution; reason mandatory | test_br12_..., test_api_coverage.py::test_profile_report_flow |
| BR-13/14 | success_prob in [0,1], success_percent in [0,100], risk in {Low, Moderate, High}, health 0-100 | test_br13_br14_analytics_domains |
| BR-15 | assistant requires auth (PII redaction tested in intel/test_analytics.py::test_redaction) | test_br15_assistant_requires_auth |
| BR-16 | no payment/transfer/wallet/checkout routes exist | test_br16_no_payment_or_fund_transfer_endpoints |

## 5. Cross-cutting
- Error envelope: `test_error_envelope_for_framework_errors` (404 unknown route, 401, 422 path validation, 405) and `_assert_envelope` on every negative case in test_api_coverage.py. `ErrorEnvelope` schema is published in OpenAPI via `responses=` on the new and reviews/notifications/admin-analytics routes.
- Pagination: `?page&size` (size <= 100) -> `{items,total,page,size}`; `test_pagination_bounds_enforced`.
- OpenAPI response models: `response_model` set on the new report and timeseries endpoints (`app/admin/schemas.py`). Most pre-existing routes still return untyped dicts (see open issues).

## 6. Results (run 2026-12-07, SQLite)
- `cd backend && .venv/Scripts/python.exe -m pytest tests/core -q -p no:cacheprovider` -> 59 passed (31 pre-existing + 13 test_api_coverage + 15 test_business_rules).
- `cd backend && .venv/Scripts/python.exe -m pytest tests/intelligence -q -p no:cacheprovider` -> 40 passed. In one earlier run, test_upload_without_ocr_engine_never_verifies failed once. It passed when run alone and in a full rerun. It was not investigated and may be flaky while other agents are editing.

## 7. Open issues
- `profile_reports` table needs an Alembic migration (requested in docs/CONTRACT_REQUESTS.md). The tests create it through `Base.metadata.create_all`.
- Upheld reports do not suspend the profile automatically. Admins use PATCH /api/admin/users/{id} (reason required).
- Pre-existing endpoints have no typed `response_model`, so their OpenAPI response schemas are generic.
- Not run against PostgreSQL. Time series bucketing is done in Python (UTC), which is portable but O(rows in period).
