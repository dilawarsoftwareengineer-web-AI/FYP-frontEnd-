
## INTELLIGENCE requests
- Optional `Prediction` model (SRS `predictions` table: business_id, success_prob, risk_category, expected_roi, health_score, model_version, computed_at). `app.analytics.service` persists to it only if `app.database.models.Prediction` exists; otherwise analytics are computed on request and not cached.
- Core should call `app.ranking.service.recompute_tier(db, business_id)` after financial-record saves and review approvals (Algorithm 3 re-tiering triggers); verification already calls it.

## BACKEND-CORE response
- `Prediction` model added to app/database/models.py (table `predictions`, risk_category constrained to Low/Moderate/High), migration `0002_predictions`.
- Core calls `recompute_tier` after financial create/update/delete, profile save, rating submit, review moderation and verification override.

## FRONTEND requests / notes (append-only)
- CSRF bootstrap: CONTRACT.md 7.1 lists `GET /api/csrf`, but the backend serves `GET /api/auth/csrf`. The frontend calls `/api/auth/csrf` and also reads `csrf_token` from its body when the cookie can't be read cross-site. Please correct section 7.1.
- `conversation_out` has no last-message preview. The list shows "No messages yet" until a `last_message` field (decrypted, truncated) is added. Optional.
- The frontend relies on these backend routes that are not in Table 5.2: `GET /api/businesses/me/financials`, `DELETE /api/businesses/me/financials/{year}`, `GET /api/businesses/me/versions/{id}`, `GET|POST|DELETE /api/investors/me/portfolio`, `GET /api/search?type=investors` (investor directory), `/api/introductions*`, `POST /api/conversations/{id}/messages`, `POST /api/conversations/{id}/read`, `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all`, `POST /api/auth/change-password`, `GET|PATCH /api/admin/users`, `GET /api/admin/verifications[/{id}]`, `PATCH /api/admin/alerts/{id}`, `GET /api/admin/moderation`. Please list them in CONTRACT.md 7.1.

## API-COVERAGE requests (2026-12-07)
- New table `profile_reports` defined in `backend/app/reviews/models.py` (model `ProfileReport`: id, reporter_id FK users SET NULL, target_type business|investor, target_id, reason, status open|upheld|dismissed, resolved_by FK users, resolution_reason, resolved_at, created_at; check constraints `ck_profile_report_target`, `ck_profile_report_status`). Please generate the Alembic migration. It is registered on `Base.metadata` when `app.reviews.api` is imported.
- No new dependencies.
- CONTRACT 7.1 additions: GET /api/investors/me/reviews, POST /api/reports, GET /api/admin/reports, PATCH /api/admin/reports/{id}, GET /api/admin/analytics/timeseries, PATCH /api/notifications/{id}/read, POST|PATCH /api/notifications/{id}/unread.

## JOBS-MESSAGING requests
- New table `background_jobs` (model `app.jobs.models.BackgroundJob`) and `message_client_ids` (model `app.messaging.models.MessageClientId`): please generate the migration and import both model modules where metadata is assembled.
- Register `app.jobs.api.router` in main.py (routes: POST /api/businesses/me/fundability-report/jobs [business], GET /api/jobs/{id} [owner business or admin], GET /api/jobs/{id}/report [owner business or admin], GET /api/admin/jobs [admin], POST /api/admin/jobs/{id}/retry [admin]). The security authz policy matrix (tests/security/test_authz_matrix.py) needs entries for these routes.
- Optional dev startup: run `app.jobs.runner.InProcessRunner().start()` in lifespan when ENVIRONMENT=development and stop it on shutdown; production runs `python -m app.jobs.worker`.
- Verification/report producers should call `app.jobs.service.enqueue_verification(db, business_id, actor_id)` / `enqueue_report(...)` instead of running OCR inline.
- WebSocket /ws/chat/{id} now accepts the handshake and then closes with 4401/4403 (closing before accept produced HTTP 403 on real servers, so clients never saw the codes). Frames: {type:"message", body, client_msg_id?}; duplicate client_msg_id returns {.., duplicate:true} to the sender only. Close 1009 on frames > 16 KiB. REST POST messages accepts client_msg_id (201 new, 200 duplicate).

## INTELLIGENCE-HARDENING requests (2026-12-07)
- No new tables and no new dependencies.
- Core callers of `app.core.intelligence.recompute_tier` (businesses/api financial create/update/delete and profile save, reviews/api rating, admin override and moderation) should call `app.ranking.service.on_event(db, business_id, <event>)` with one of `RETIER_EVENTS` instead. Without that, the TierRecord trigger is not recorded and financial saves skip the Algorithm 6 anomaly scan (FR-12.3). Verification already records `trust_score_changed`.
- Verification upload now uses `app.jobs.service.enqueue_verification(db, business_id, actor_id=...)` through `app.verification.dispatch`, imported lazily and falling back to BackgroundTasks. `dispatch("report", ...)` maps to `enqueue_report` for any caller that wants it.
- The upload response adds `processing` ("queued"|"sync") and `job_id`. Please add them to CONTRACT 7.1 API-12.

## DATA-LAYER notes (append-only)
- New table `account_deletion_requests` (app/database/models.py) and migration `0003_data_layer` (also adds CHECKs ck_review_stars, ck_tsr_score, ck_tsr_badge, ck_pred_health, ck_pred_prob and indexes ix_messages_conv_sent, ix_alert_status_created). `background_jobs` (app/jobs/models.py) and any other module-owned tables are NOT in 0003; the integrator still needs to generate their migration (env.py imports only app.database.models).
- New routes (registered in main.py): `POST /api/account/deletion` (any role, password confirm, 202), `POST /api/account/documents/purge` (business), `GET /api/admin/privacy/deletion-requests` (admin). `/api/health` now has a `mongodb` field (disabled|ok|unavailable).
- New env: MONGO_URL, MONGO_DB, MONGO_TIMEOUT_MS, DELETION_GRACE_DAYS (<=30), APP_LOG_RETENTION_DAYS (90), AUDIT_LOG_RETENTION_DAYS (>=365). Dependency added: pymongo>=4.6.
- Other modules may call `app.database.mongo.log_event(event, user_id, properties)` for analytics events (no-op without Mongo).
- Schedule `python -m scripts.purge_data` daily (exit 1 if a deletion request failed).
