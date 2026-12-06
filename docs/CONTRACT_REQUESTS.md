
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
