# Architecture Decisions

Format: ID, decision, status, rationale, consequences. SRS ADR-1..ADR-6 (Table 4.2) are carried forward; VB-ADR entries record decisions made for this implementation, including deviations from the SRS.

## SRS decisions (carried forward)
| ID | Decision | Status | Notes for this implementation |
|---|---|---|---|
| ADR-1 | FastAPI (Python) backend | Accepted | Modular monolith at backend/app, one package per module (NFR-M1). |
| ADR-2 | PostgreSQL for transactional data, MongoDB for logs/analytics | **Amended** (VB-ADR-3) | Audit logs and benchmarks stored in relational tables (`AuditLog`, append-only by convention); MongoDB deferred. |
| ADR-3 | TF-IDF + cosine similarity for sector matching | Accepted | scikit-learn `TfidfVectorizer`; Algorithm 1 weights 0.5/0.3/0.2 (BR-5). |
| ADR-4 | Logistic regression for funding success | Accepted, gated | Model is only served if trained on a documented dataset and evaluated F1 >= 0.75 (NFR-A2); otherwise analytics returns "prediction unavailable". |
| ADR-5 | WebSockets for chat | Accepted | `/ws/chat/{conv_id}`, cookie-authenticated, close codes 4401/4403. |
| ADR-6 | Stateless JWT with role claims | Accepted, amended | JWT carried in HttpOnly cookie `vb_session` rather than bearer header (VB-ADR-2). |

## Implementation decisions
### VB-ADR-1 Next.js instead of a React SPA
The existing frontend is Next.js 16 / React 19 / TS / Tailwind 4. It satisfies CON-4's React+TypeScript+Tailwind intent; it is kept and extended rather than rewritten. Pages are client components calling the API.

### VB-ADR-2 Cookie session + CSRF double-submit
JWT in HttpOnly `vb_session` (not readable by JS, mitigates XSS token theft, SEC-2); CSRF protected by `vb_csrf` cookie echoed as `X-CSRF-Token` on mutating requests. Consequence: frontend uses `credentials: 'include'`; CORS must allow the exact frontend origin with credentials.

### VB-ADR-3 Single relational store; SQLite for dev, PostgreSQL for prod
`DATABASE_URL` default `sqlite:///./venturebridge.db`; Docker/prod uses PostgreSQL 15+. Audit log in a relational table instead of MongoDB (fewer moving parts for a small team; integrity with FKs). Deviation from ADR-2/SI-2, recorded here.

### VB-ADR-4 Shared model file and lazy service calls
All SQLAlchemy models in `backend/app/database/models.py`; intelligence services invoked through lazy imports so core runs if an ML dependency is absent. Extra columns are requested via `docs/CONTRACT_REQUESTS.md`.

### VB-ADR-5 Honest degradation
No random or placeholder scores. OCR without Tesseract installed -> document status `ocr_unavailable`, badge stays Pending. Prediction without an accepted model -> "not available". Assistant without an API key -> 503 with friendly message (NFR-R3).

> **Update 2026-12-27:** TBD-5 below is out of date. Chat is now end-to-end encrypted in the browser (ECDH P-256, HKDF, AES-256-GCM; code in `src/lib/e2e.ts` and `backend/app/messaging`) and the server refuses plaintext. A forgotten passphrase loses earlier messages, and there is no forward secrecy.

## SRS open decisions (Appendix B TBD list) with provisional defaults
| TBD | Topic | Provisional default adopted | Config key (proposed) | Revisit |
|---|---|---|---|---|
| TBD-1 | Trust Score Verified threshold | 70/100 with all three documents readable; below -> Pending/Not Verified per BR-4 | `TRUST_VERIFIED_THRESHOLD=70` | Supervisor sign-off |
| TBD-2 | Tier weights/thresholds | 0.35/0.30/0.15/0.10/0.10; Tier 1 >= 0.70 and >= 3 yrs data; Tier 2 >= 0.40; < 2 yrs -> Tier 3 | `TIER_*` | Tune after seed data |
| TBD-3 | Risk thresholds | Low p >= 0.80; Moderate 0.50-0.80; High < 0.50 (BR-13) | `RISK_LOW`, `RISK_HIGH` | After model eval |
| TBD-4 | Definition of "match" for chat (BR-8) | Matched if the business appears in the investor's current recommendation list, or an introduction request was accepted by the business. Admins cannot open chats. | - | Supervisor |
| TBD-5 | **Chat encryption level (FR-8.4)** | **TLS in transit (WSS/HTTPS in prod) + server-side AES-256-GCM encryption of message bodies at rest** (key from env `MESSAGE_ENCRYPTION_KEY`, random 96-bit nonce per message, ciphertext stored in `Message.ciphertext`). Client-side end-to-end encryption is **not** implemented; the UI must not claim "end-to-end". Local dev without TLS is plaintext on the wire. | `MESSAGE_ENCRYPTION_KEY` | If time allows |
| TBD-6 | NFR numeric targets | Values of SRS 3.4 used as-is; only reported as met when measured | - | Supervisor |
| TBD-7 | Prediction training data | No dataset available at start; model not served until a documented dataset exists. Synthetic data, if used, is labelled synthetic and metrics reported as such | - | Data owner |
| TBD-8 | LLM provider | Provider-agnostic adapter; Anthropic or OpenAI selected by env (`LLM_PROVIDER`, key). PII stripping (CNIC regex, emails, document content) before call (BR-15); 10 s timeout | `LLM_PROVIDER`, `LLM_API_KEY` | Before release |
| TBD-9 | Committee comments | Not applicable to code | - | - |
| TBD-10 | Sprint dates, hosting | No deployment performed by agents; Docker Compose + nginx artefacts only | - | Deployment partner |

## Other provisional defaults
- Password reset token: single-use, SHA-256 hashed at rest, 30 min expiry (BR-2). In dev without SMTP the link is logged server-side, never returned in the API response.
- Upload limits: PDF/JPEG/PNG, max 10 MB, MIME sniffed; stored outside web root, encrypted at rest when `STORAGE_ENCRYPTION_KEY` set (NFR-S3).
- Rating aggregation counted in tiering only with >= 3 approved reviews, else neutral 0.5 (Algorithm 3).
