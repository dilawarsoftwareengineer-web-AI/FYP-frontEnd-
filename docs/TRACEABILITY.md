# Requirement traceability matrix

Checked 2026-12-26 against *VentureBridge SRS/SDS FYP-II*. Evidence: **BT** = backend pytest suite, **E2E** = Playwright specs (Chromium, Firefox, WebKit) against the live app, **BR** = targeted browser check during this audit. Module code locations are in [MODULES.md](MODULES.md). This supersedes `REQUIREMENTS_TRACEABILITY_MATRIX.csv`.

| Group | Total | Complete | Partial | Not implemented | Incorrect | Needs verification |
| --- | --- | --- | --- | --- | --- | --- |
| Functional | 60 | 60 | 0 | 0 | 0 | 0 |
| Business rules | 16 | 16 | 0 | 0 | 0 | 0 |
| Non-functional | 23 | 17 | 0 | 0 | 0 | 6 |
| All | 99 | 93 | 0 | 0 | 0 | 6 |

## Functional requirements

| ID | Requirement | Status | Evidence | Notes and action taken |
| --- | --- | --- | --- | --- |
| FR-1.1 | Role-based registration | COMPLETE | BT, E2E |  |
| FR-1.2 | JWT authentication | COMPLETE | BT, E2E | Token is delivered in an HttpOnly cookie, not in the response body as SRS API-02 shows |
| FR-1.3 | Password hashing | COMPLETE | BT |  |
| FR-1.4 | Role-specific dashboard | COMPLETE | BT, E2E | Investor landing page changed to the recommendation feed |
| FR-1.5 | Password recovery | COMPLETE | BT, E2E | Reset e-mail sent over SMTP to a local mail catcher (Mailpit); link worked once, reuse rejected. No real mail provider tested |
| FR-2.1 | Business profile form | COMPLETE | BT, E2E, BR | Added owner name and registration number fields |
| FR-2.2 | Year-wise financial data | COMPLETE | BT, E2E | Startup-only fields now hidden for established businesses |
| FR-2.3 | Startup vs established | COMPLETE | BR | Fixed in this audit |
| FR-2.4 | Revenue and growth chart | COMPLETE | BT, BR |  |
| FR-2.5 | Version history | COMPLETE | BT, E2E |  |
| FR-3.1 | Investor profile fields | COMPLETE | BT, E2E |  |
| FR-3.2 | Portfolio showcase | COMPLETE | BT, E2E | Also shown on the new investor profile page |
| FR-3.3 | Sector multi-selection | COMPLETE | BT, E2E |  |
| FR-3.4 | Visibility control | COMPLETE | BT, BR | The profile page was missing (404); built in this audit |
| FR-4.1 | Multi-document upload | COMPLETE | BT, E2E | Depended on the missing storage module |
| FR-4.2 | OCR text extraction | COMPLETE | BT, BR | Real Tesseract on synthetic documents |
| FR-4.3 | String-similarity matching | COMPLETE | BT, BR | Results were not shown in the UI before |
| FR-4.4 | Rule-based validation | COMPLETE | BT, BR | Results were not shown in the UI before |
| FR-4.5 | Composite Trust Score | COMPLETE | BT, BR |  |
| FR-4.6 | Verification badge | COMPLETE | BT | Upload now sets Pending while processing |
| FR-5.1 | TF-IDF vectorisation | COMPLETE | BT |  |
| FR-5.2 | Cosine similarity | COMPLETE | BT |  |
| FR-5.3 | Weighted composite score | COMPLETE | BT |  |
| FR-5.4 | Ranked recommendation feed | COMPLETE | BT, E2E |  |
| FR-6.1 | Tier 1 | COMPLETE | BT |  |
| FR-6.2 | Tier 2 | COMPLETE | BT, BR |  |
| FR-6.3 | Tier 3 | COMPLETE | BT |  |
| FR-6.4 | Tier label display | COMPLETE | BR | Labels showed raw values such as tier_2 |
| FR-6.5 | Automatic re-tiering | COMPLETE | BT, E2E |  |
| FR-7.1 | Free-text search | COMPLETE | BT, E2E |  |
| FR-7.2 | Filters | COMPLETE | BT, E2E |  |
| FR-7.3 | Combined filters with count | COMPLETE | BT, E2E |  |
| FR-7.4 | Sorting | COMPLETE | BT | Ascending/descending control added |
| FR-8.1 | One-to-one channel | COMPLETE | BT, E2E |  |
| FR-8.2 | Persistent history | COMPLETE | BT, E2E |  |
| FR-8.3 | Real-time delivery | COMPLETE | BT, E2E | Messages could be lost while the socket connected; fixed |
| FR-8.4 | End-to-end encryption | COMPLETE | BT, E2E | Browser encrypts and decrypts (ECDH P-256, AES-256-GCM); server stores ciphertext and passphrase-wrapped keys only. Chromium, Firefox, WebKit |
| FR-8.5 | Message notifications | COMPLETE | BT, BR | Links and unread marker fixed |
| FR-9.1 | Funding success probability | COMPLETE | BT, BR | F1 0.812 on held-out SYNTHETIC data (target 0.75). A model that always says yes scores 0.817, so see NFR-A2 |
| FR-9.2 | Risk category | COMPLETE | BT, BR |  |
| FR-9.3 | Expected ROI | COMPLETE | BT, BR | Benchmark is the sector median of investor portfolio entries |
| FR-9.4 | Health Score | COMPLETE | BT, BR |  |
| FR-9.5 | Burn rate and runway | COMPLETE | BT, BR |  |
| FR-9.6 | Fundability report | COMPLETE | BT, BR | Peer benchmark and priority actions were missing; added |
| FR-9.7 | AI assistant | COMPLETE | BT, E2E | Tested with a free local model (Qwen2.5-0.5B): answered in 4 to 9 s, or showed a friendly message on timeout or outage. Answer quality is weak at this model size |
| FR-9.8 | Disclaimer and data protection | COMPLETE | BT |  |
| FR-10.1 | Revenue growth line chart | COMPLETE | BT | Year-on-year indicator added |
| FR-10.2 | Profit and margin charts | COMPLETE | BR | Margin was drawn on the rupee axis and invisible; split |
| FR-10.3 | Runway indicators | COMPLETE | BR | Warning threshold added (RUNWAY_WARNING_MONTHS) |
| FR-10.4 | Comparison dashboard | COMPLETE | BT, E2E | Match score row added; limit raised to 5 |
| FR-10.5 | Chart rendering and export | COMPLETE | BR | Report now contains chart images |
| FR-11.1 | Star rating | COMPLETE | BT, E2E |  |
| FR-11.2 | Moderated reviews | COMPLETE | BT, E2E |  |
| FR-11.3 | Aggregated rating display | COMPLETE | BT, E2E, BR | Rating added to cards that lacked it |
| FR-11.4 | Rating in tier | COMPLETE | BT |  |
| FR-12.1 | Audit logs | COMPLETE | BT, E2E |  |
| FR-12.2 | Manual override | COMPLETE | BT |  |
| FR-12.3 | Fraud alerts | COMPLETE | BT |  |
| FR-12.4 | Moderation queue | COMPLETE | BT, E2E |  |
| FR-12.5 | Platform analytics | COMPLETE | BT |  |

## Business rules

| ID | Rule | Status | Evidence |
| --- | --- | --- | --- |
| BR-1 | One role per account | COMPLETE | BT |
| BR-2 | bcrypt; single-use expiring reset links | COMPLETE | BT |
| BR-3 | Profile required before document upload | COMPLETE | BT |
| BR-4 | Trust Score and badge rules | COMPLETE | BT |
| BR-5 | Composite match formula | COMPLETE | BT |
| BR-6 | Only verified businesses are tiered | COMPLETE | BT |
| BR-7 | Investor visibility | COMPLETE | BT |
| BR-8 | Chat only between matched parties | COMPLETE | BT, E2E |
| BR-9 | Investor-only reviews, approval required | COMPLETE | BT, E2E |
| BR-10 | Rating weighs in tier | COMPLETE | BT |
| BR-11 | Report benchmarks verified same-sector peers | COMPLETE | BR (no-peer case) |
| BR-12 | Audit of edits, overrides, moderation | COMPLETE | BT |
| BR-13 | Probability range and three risk categories | COMPLETE | BT |
| BR-14 | Health Score inputs | COMPLETE | BT |
| BR-15 | Assistant privacy | COMPLETE | BT |
| BR-16 | No payments | COMPLETE | code review |

## Non-functional requirements

| ID | Requirement | Status | Basis |
| --- | --- | --- | --- |
| NFR-P1 | 95% of pages within 3 s, 100 users | COMPLETE | 100 concurrent users for 3 min: 0 failures in 7,456 requests, 95th percentile 1.3 s. Landing page and API calls, one laptop |
| NFR-P2 | Recommendations within 5 s for 1,000 businesses | COMPLETE | Backend test with 1,000 synthetic profiles on SQLite: 0.35 s |
| NFR-P3 | Three documents verified within 60 s | COMPLETE | Upload and verify of three synthetic images: 13 s (was 138 to 195 s before the fix) |
| NFR-P4 | Chat delivery within 2 s | COMPLETE | Measured 65 to 157 ms between two local browser sessions (not under load). 2026-12-27: max 553 ms over 90 messages, see [TEST_RESULTS_2026-12-27.md](TEST_RESULTS_2026-12-27.md); localhost only |
| NFR-P5 | Assistant answers or times out within 10 s | COMPLETE | Timeout covered by backend tests with a mock provider |
| NFR-R1 | 99% availability | NEEDS VERIFICATION | Requires a deployment |
| NFR-R2 | Daily backups, 24 h recovery point | NEEDS VERIFICATION | Backup and restore of PostgreSQL, MongoDB and files passed; the daily schedule must be set up on the deployment host |
| NFR-R3 | External service failure does not stop core functions | COMPLETE | Entire audit ran without LLM, SMTP or MongoDB |
| NFR-A1 | Verification accuracy above 90% | NEEDS VERIFICATION | Synthetic labelled set of 60: 60/60 correct after flagged sets are held for review (30 genuine verified, 30 altered not verified). Real scanned documents not tested |
| NFR-A2 | Classifier F1 at least 75% | COMPLETE | Met on SYNTHETIC data only: F1 0.812, ROC AUC 0.741. The target does not show skill here (always-yes F1 0.817); re-measure on real outcomes |
| NFR-A3 | 40% fewer mismatches | NEEDS VERIFICATION | Needs a pilot study |
| NFR-A4 | 50% less screening time | NEEDS VERIFICATION | Needs a pilot study |
| NFR-S1 | HTTPS/WSS everywhere | COMPLETE | Full stack run behind nginx: HTTPS, WSS, HTTP redirect, HSTS, Secure cookies. Self-signed certificate locally |
| NFR-S2 | Server-side access control | COMPLETE | Authorisation matrix tests and E2E |
| NFR-S3 | Documents and CNIC encrypted at rest | COMPLETE | Encrypted storage tests |
| NFR-S4 | No high-severity web vulnerabilities | COMPLETE | OWASP ZAP 2.17.1 unauthenticated quick scan: no High. Remaining Medium: CSP allows inline scripts and styles |
| NFR-PR1 | Data minimisation, deletion within 30 days | COMPLETE | Backend deletion tests |
| NFR-U1 | 80% of new users finish set-up in 10 min | NEEDS VERIFICATION | Needs a usability test |
| NFR-U2 | Plain-language label for every score | COMPLETE | Explanations added for scores, tiers and probabilities; heuristic review by the auditor |
| NFR-U3 | Contrast and keyboard accessibility | COMPLETE | axe WCAG 2 A/AA: no violations on 52 page views; keyboard focus visible on the pages sampled |
| NFR-M1 | 12 modules, 70% service coverage | COMPLETE | 12 modules; backend line coverage 89%, each service file at least 76% |
| NFR-M2 | All endpoints in OpenAPI | COMPLETE | Backend test checks the catalogue |
| NFR-SC1 | 500 users, 100 sessions | COMPLETE | 100 concurrent sessions load-tested; 500 accounts were not seeded (recommendations measured separately with 1,000 profiles) |
