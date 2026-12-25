# VentureBridge: module reference (FYP-II, SRS modules M-1 to M-12)

Updated 2026-12-25. Requirement status is in [TRACEABILITY.md](TRACEABILITY.md); test evidence is in [AUDIT_REPORT.md](AUDIT_REPORT.md).

Shared technology: Next.js 16 / React 19 / TanStack Query (`src/`), FastAPI / SQLAlchemy 2 / Alembic (`backend/app/`), PostgreSQL 15 (SQLite for local development), optional MongoDB 7 for logs. All API paths below are under `/api`.

How the two halves connect: the browser calls `NEXT_PUBLIC_API_URL` through `src/lib/api/client.ts`. The session is an HttpOnly `vb_session` cookie. Mutating requests echo the `vb_csrf` value in `X-CSRF-Token`. Backend response shapes are mapped to UI types in `src/lib/api/adapters.ts`.

## M-1 Authentication and roles
- **Code:** `backend/app/auth`, `backend/app/security`; `src/app/(auth)`, `src/providers/auth-provider.tsx`, `src/lib/navigation.ts`.
- **API:** `GET /auth/csrf`, `GET /auth/me`, `POST /auth/register|login|logout|forgot-password|reset-password|change-password`.
- **Data:** `users`, `password_reset_tokens`.
- **How it works:** bcrypt password hashes, signed JWT in a cookie, role checks on the server for every protected route. After login a business lands on `/dashboard`, an investor on the recommendation feed, an administrator on `/dashboard/admin`.
- **Changed 2026-12-25:** investors now land on `/dashboard/recommendations` (FR-1.4).
- **Limitations:** reset e-mails are only logged unless `SMTP_HOST` is set. SMTP delivery was tested with the Mailpit mail catcher, not with a real mail provider.

## M-2 Business profile and financials
- **Code:** `backend/app/businesses`; `dashboard/business-profile`, `financials`, `versions`.
- **API:** `GET|PUT /businesses/me`, `/businesses/me/financials[/{year}]`, `/businesses/me/versions[/{id}]`, `GET /businesses/{id}`.
- **Data:** `business_profiles`, `financial_records`, `business_profile_versions`.
- **How it works:** each profile save records a version. A financial change triggers re-tiering.
- **Changed 2026-12-25:** added the owner name and registration number fields (they are compared during verification and were being cleared on every save); monthly expenses and cash balance are shown only for startups (FR-2.2).

## M-3 Investor profile
- **Code:** `backend/app/investors`; `dashboard/investor-profile`, `portfolio`, `investors`, `investors/[investorId]`.
- **API:** `GET|PUT /investors/me`, `/investors/me/portfolio[/{id}]`, `GET /investors/{id}`.
- **Data:** `investor_profiles`, `investor_sectors`, `portfolio_entries`.
- **How it works:** only verified businesses can open an investor profile (BR-7), subject to the investor's visibility setting.
- **Changed 2026-12-25:** created the investor profile page. "Interested investors" linked to it and returned 404.

## M-4 Document verification
- **Code:** `backend/app/verification`, `backend/app/storage`; `dashboard/verification`, `dashboard/admin/verification`.
- **API:** `POST /documents`, `GET /verification/status`, `POST /verification/recompute`, `/admin/verifications...`, `GET /admin/documents/{id}/file`.
- **Data:** `verification_documents`, `verification_results`, `trust_score_records`.
- **How it works:** upload (PDF/PNG/JPEG, 10 MB), AES-256-GCM encrypted storage, OpenCV preprocessing, Tesseract OCR, field similarity and rule checks, Trust Score = 100 x (0.45 S + 0.35 V + 0.20 C). Verified means a score of at least 70 with all three documents readable.
- **Changed 2026-12-25:** rebuilt the missing `app/storage` module (see the audit report); the status API now returns similarity and rule checks; the page counts documents correctly; an upload now shows the Pending badge while processing.
- **Limitations:** verification is document matching only, not confirmed with SECP or FBR. A document set with any fraud indicator is held at Pending until an administrator approves or rejects it; the decision stands until the documents or identity details change (changed 2026-12-26).

## M-5 Recommendations
- **Code:** `backend/app/recommendation`; `dashboard/recommendations`.
- **API:** `GET /recommendations`, `/recommendations/{id}/feedback`, `/investors/me/saved-businesses`.
- **Data:** `recommendations`, `recommendation_feedback`, `saved_businesses`.
- **How it works:** match = 0.5 sector similarity (TF-IDF cosine) + 0.3 stage + 0.2 amount fit. Verified businesses only.
- **Changed 2026-12-25:** cards show the average rating; tier labels read "Tier 2" instead of "tier_2"; up to five can be compared.

## M-6 Fundability tiers
- **Code:** `backend/app/ranking`.
- **API:** `GET /businesses/{id}/tier`, `POST /businesses/{id}/tier/recompute`.
- **Data:** `tier_records`.
- **How it works:** weighted revenue, growth, age, Trust Score and rating. Unverified businesses are unranked. Re-tiering runs on financial, verification and rating changes.

## M-7 Search and filtering
- **Code:** `backend/app/search`; `dashboard/discover`, `investors`, `compare`.
- **API:** `GET /search`, `GET /sectors`, `GET /compare/report`.
- **Changed 2026-12-25:** ascending/descending control (FR-7.4); rating column; a link nested inside a link on small screens removed.

## M-8 Secure messaging
- **Code:** `backend/app/messaging`; `dashboard/messages`, `src/lib/ws/chat-socket.ts`.
- **API:** `/introductions`, `/conversations`, `/conversations/{id}/messages|read`, WebSocket `/ws/chat/{id}`.
- **Data:** `conversations`, `conversation_participants`, `messages`, `message_client_ids`, `introductions`.
- **How it works:** only matched pairs can open a conversation (BR-8). Messages are end-to-end encrypted: ECDH P-256, HKDF-SHA256, AES-256-GCM in the browser (`src/lib/e2e.ts`). Each user sets a chat passphrase; the server keeps the public key and the passphrase-encrypted private key (`/chat-keys/me`, table `chat_keys`). The private key is held non-extractable on the device and cleared at sign-out.
- **Changed 2026-12-25:** counterpart names showed as "[object Object]"; messages sent before the recipient's socket joined were never shown; the unread marker did not clear on opening.
- **Limitations:** a forgotten passphrase means earlier messages cannot be read. Someone must set up secure chat before they can be sent a message (they are notified). Messages sent before 2026-12-26 remain server-encrypted. The server distributes public keys and serves the app code, so it is trusted not to substitute either; users can compare the security code shown in a conversation. No forward secrecy. The WebSocket registry is per process, so running several API instances needs a message broker.

## M-9 Predictive analytics and assistant
- **Code:** `backend/app/analytics`, `backend/app/assistant`, `backend/ml`; `dashboard/analytics`, `fundability-report`, `assistant`.
- **API:** `GET /businesses/{id}/analytics`, `GET /businesses/me/fundability-report`, `/jobs...`, `GET /assistant/status`, `POST /assistant/ask`.
- **Data:** `predictions`, `background_jobs`.
- **How it works:** logistic regression gives success probability and risk band. Health score and runway are formulas from the SRS. The report compares the business with the median of verified businesses in the same sector (BR-11) and lists actions in priority order.
- **Configuration:** `RUNWAY_WARNING_MONTHS` (default 6); `ASSISTANT_PROVIDER`, `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`; `OPENAI_BASE_URL` and `ASSISTANT_MAX_TOKENS` for an OpenAI-compatible server such as the local one in `docker-compose.free-services.yml`.
- **Changed 2026-12-25:** peer benchmark and charts added to the PDF; startups and established businesses see different panels (FR-2.3); runway warning (FR-10.3).
- **Limitations:** the model is trained on synthetic data. F1 0.812 meets the 75% target (BO-4), but a model that always says yes scores 0.817 on the same test set; ROC AUC 0.741 is the better measure of skill. Class re-weighting was removed on 2026-12-26, which cut calibration error from 0.154 to 0.036. The assistant was tested with a free local model only; no paid provider has been tested.

## M-10 Charts and comparison
- **Code:** `backend/app/visualization`; `src/components/charts`, `dashboard/compare`.
- **API:** `GET /businesses/{id}/charts/{revenue|profit|burn|growth|customers}`.
- **Changed 2026-12-25:** series with different units are drawn on separate axes (margin % and runway months were invisible next to rupee amounts); year-on-year indicator (FR-10.1); match score and rating rows in comparison (FR-10.4).

## M-11 Ratings and reviews
- **Code:** `backend/app/reviews`; `dashboard/reviews`.
- **API:** `GET|POST /businesses/{id}/reviews`, `GET /investors/me/reviews`, `POST /reviews/{id}/report`.
- **Data:** `ratings`, `reviews`, `review_reports`, `profile_reports`, `moderation_records`.
- **How it works:** investors only, one rating per business (a second replaces the first), written reviews are public after approval.

## M-12 Administration
- **Code:** `backend/app/admin`, `notifications`, `engagement`; `dashboard/admin/*`.
- **API:** `/admin/users|verifications|alerts|moderation|audit-logs|analytics|reports|jobs`, `/notifications...`.
- **Data:** `audit_logs`, `fraud_alerts`, `notifications`, `notification_preferences`, `account_deletion_requests`.
- **Changed 2026-12-25:** notification links pointed to routes that do not exist; they now point to `/dashboard/...`. Notifications stored before this change keep their old links.

## Testing each module
```bash
# backend (the image includes Tesseract)
docker build -t venturebridge-backend:dev backend
docker run --rm venturebridge-backend:dev python -m pytest -q
# frontend
npm run typecheck && npm run lint && npm test && npm run build
# end to end: needs both servers and seeded demo data, see e2e/README.md
npx playwright test --project=chromium
```
Unit tests need Node 22.22.2 or later (jsdom 31). On older Node: `npx -y node@24 node_modules/vitest/vitest.mjs run`.
