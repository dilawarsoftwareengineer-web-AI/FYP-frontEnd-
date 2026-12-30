"""SRS/SDS edits, Chapters 4 and 5. Numbers refer to the ORIGINAL document.

`ctx` gives: schema (table -> [[column, type, key, required]]), routes ([method, path, name, tag]),
diagrams (folder), shots (folder), status(fr), results (measured evidence).
"""
from edit_part1 import add_row, cell, row_by_key

MAX_H = 6_400_000  # EMU, about 7 inches: keeps a tall figure on one page with its caption

ENTITY_NOTE = {
    "users": "Registered accounts and their role.", "business_profiles": "Business identity, funding need, current Trust Score, badge and tier. Owner CNIC is encrypted.",
    "business_profile_versions": "Snapshot of the profile after every saved change.", "financial_records": "Year-wise figures; one row per business and year.",
    "investor_profiles": "Investor identity, stages, ticket range and visibility.", "investor_sectors": "Sectors an investor selected.",
    "portfolio_entries": "Optional past investments.", "verification_documents": "Uploaded files (by storage key), type, hash and state.",
    "verification_results": "OCR engine, extracted fields, similarities and rule results.", "verification_decisions": "Administrator decisions with reasons.",
    "document_events": "State history of each document.", "field_corrections": "Reviewer corrections of extracted fields.",
    "verification_checks": "Rule checks: cross-document agreement, duplicates, warning lists.", "verification_declarations": "Declarations made by the business.",
    "verification_appeals": "Appeals against a decision.", "official_checks": "Results a reviewer records from official portals.",
    "registration_details": "Legal form and registration identifiers.", "return_exemptions": "Approved exemption from the income tax return.",
    "identifier_digests": "Keyed digests used to find reused identifiers.", "warning_entries": "Imported warning-list entries.",
    "atl_snapshots": "Imported releases of the Active Taxpayer List.", "atl_entries": "Keyed digests of listed numbers.",
    "trust_score_records": "Every computed or overridden score and badge.", "ts2_assessments": "Preview results of the proposed TS-2 policy.",
    "tier_records": "Tier score history.", "recommendations": "Cached match scores with explanation.", "recommendation_feedback": "Dismissed recommendations.",
    "saved_businesses": "Businesses an investor saved.", "predictions": "Model outputs with model version and input hash.",
    "model_comparisons": "Production and experimental model results side by side.", "v3_assessments": "Experimental V3 assessments.",
    "conversations": "One conversation per investor and business.", "conversation_participants": "Per-user conversation state.",
    "messages": "Ciphertext and nonce of each message.", "message_client_ids": "Prevents duplicate sends.", "chat_keys": "Public key and passphrase-wrapped private key.",
    "introductions": "Introduction requests and responses.", "ratings": "Star ratings.", "reviews": "Moderated written reviews.",
    "review_reports": "Reports against reviews.", "profile_reports": "Reports against profiles.", "moderation_records": "Moderation actions.",
    "notifications": "In-app notifications.", "notification_preferences": "Per-user notification settings.", "fraud_alerts": "Anomaly and document alerts.",
    "audit_logs": "Append-only actions; also mirrored to MongoDB.", "background_jobs": "Queued and finished jobs with retries.",
    "worker_heartbeats": "Liveness of job workers.", "platform_snapshots": "Periodic platform totals.",
    "assistant_conversations": "Assistant threads.", "assistant_messages": "Encrypted assistant messages.",
    "password_reset_tokens": "Hashed single-use reset tokens.", "account_deletion_requests": "Requested deletions.",
}

ALGORITHMS = {
    91: """Input : investor I (interest text, stages, ticket range [tmin, tmax]); set B of verified businesses
Output: businesses of B ranked by composite score
1  corpus <- sector text of every b in B, plus interest text of I
2  V <- TfidfVectorizer(ngram_range = (1,2)).fit_transform(corpus)
3  for each business b in B do
4      S <- cosine_similarity(V[I], V[b])                       // 0..1
5      T <- 1.0 if stage(b) in I.stages; 0.5 if adjacent stage; else 0
6      gap <- 0 if tmin <= b.funding_sought <= tmax else distance to nearest bound
7      A <- max(0, 1 - gap / tmax)                              // amount compatibility
8      score(b) <- 0.5*S + 0.3*T + 0.2*A                        // BR-5
9  end for
10 return B sorted by score, then Trust Score, then id
Stage of b: early if a startup or younger than 3 years, growth if 3 to 7 years, established if older.
Implementation: backend/app/recommendation/scoring.py.""",
    92: """Input : latest documents D of a business; profile P        Output: Trust Score (0..100), badge
1  for each document d in D do
2      text <- OCR(preprocess(d))                               // Tesseract
3      fields <- extract(text);  check category of text
4      sim(f) <- similarity(fields[f], P[f])                    // name, owner, CNIC, registration no.
5      rule(f) <- format rule for f passes
6  end for
7  C <- min(1, readable core documents / 3);  S <- mean(sim);  V <- passed rules / total rules
8  score <- round(100 * (0.45*S + 0.35*V + 0.20*C))
9  flags <- document inconsistencies, reused files, failed cross-checks, wrong category
10 if no document then badge <- Not Verified
11 else if administrator decided on this document set then badge <- decision
12 else if flags or score < 70 or readable < 3 then badge <- Pending
13 else badge <- Verified
14 store record; raise alerts; recompute tier; drop cached recommendations
Core documents: registration certificate, tax certificate, owner CNIC.
Implementation: backend/app/verification/engine.py and service.py.""",
    93: """Input : business b; ratings of b          Output: Tier 1, 2, 3 or Unranked
1  if b.badge <> Verified then return Unranked                                  // BR-6
2  R <- min(1, latest_revenue / 50,000,000);  G <- min(1, max(0, revenue_CAGR) / 0.5)
3  Ag <- min(1, age_in_years / 5);  Tr <- trust_score / 100
4  Q <- average_stars / 5 if ratings >= 3 else 0.5                             // BR-10
5  TS <- weighted mean of the available factors with weights
         R 0.35, G 0.30, Ag 0.15, Tr 0.10, Q 0.10  (missing factors are left out, not counted as 0)
6  if years_of_financial_data < 2 then return Tier 3
7  if TS >= 0.70 and years_of_financial_data >= 3 then return Tier 1
8  if TS >= 0.40 then return Tier 2 else return Tier 3
Ranking order: tier, TS, Trust Score, older business, id. Weights and limits are configurable.
Implementation: backend/app/ranking/tiering.py.""",
    94: """Training (production model V1):
1  data <- 3,000 synthetic rows (seed 42); target: funded within 12 months (0/1)
2  split 80/20, stratified; impute, scale numeric features, one-hot sector and stage
3  model <- LogisticRegression; choose C by 5-fold cross-validated log loss (C = 0.1)
4  compare with class-prior baseline, random forest and gradient boosting
Inference for business b:
5  p <- model.predict_proba(x(b));  show round(100*p) percent and the model version
6  risk <- Low if p >= 0.80; Moderate if 0.50 <= p < 0.80; High otherwise           // BR-13
7  contribution of input k <- p(x) - p(x with k replaced by its training median)
8  expected ROI <- median ROI of verified same-sector businesses, else "Not available"
Features: revenue growth, profit margin, age, Trust Score, average rating, investors whose range fits,
sector, stage. Implementation: backend/app/analytics, backend/ml.""",
    95: """Input : latest and previous financial records      Output: runway (months), Health Score (0..100)
1  runway <- cash_balance / monthly_expenses if monthly_expenses > 0 else not applicable
2  g <- min(1, max(0, revenue_growth) / 0.5);  cg <- min(1, max(0, customer_growth) / 0.5)
3  m <- min(1, max(0, margin) / 0.20)
4  st <- m for established businesses; 0.5*m + 0.5*min(1, runway / 18) for startups
5  f <- 1.0 if previous_funding > 0 else 0.3
6  health <- round(100 * (0.35*g + 0.25*cg + 0.25*st + 0.15*f))                       // BR-14
Growth is year on year: (current - previous) / previous. Runway below 6 months is highlighted.
Example (illustrative): cash PKR 1,200,000 and monthly expenses PKR 100,000 give 12 months.
Implementation: backend/app/analytics/metrics.py.""",
    96: """Input : financial record x of business b; verified peers of the same sector
Output: alert with severity, or none
1  for each metric m in {revenue growth, profit margin, revenue per customer} do
2      mu, sigma <- mean and standard deviation of m over peers (all sectors if fewer than 10)
3      z <- (x[m] - mu) / sigma
4      if |z| > 4 then raise High alert; else if |z| > 3 then raise Medium alert
5  end for
6  if year-on-year revenue increase > 300% then raise Medium alert
7  queue alerts for administrators; a badge is never changed automatically
Implementation: backend/app/verification/anomaly.py.""",
}

LIBRARIES = [
    ["Next.js 16 and React 19 (TypeScript)", "Web framework and UI library", "All pages of the web application", "App Router pages under src/app"],
    ["Astryx 0.7.36 and Tailwind CSS 4", "Component library and styling", "Consistent components, light and dark themes", "@astryxdesign/core; theme src/theme"],
    ["TanStack Query, React Hook Form, Zod", "Data fetching, forms and validation", "Server state and client-side checks", "useQuery, useForm, z.object"],
    ["Chart.js 4 (react-chartjs-2)", "Browser chart library", "Revenue, profit, growth and runway charts (M-10)", "Line and Bar components"],
    ["FastAPI with Uvicorn and Pydantic 2", "Python web framework", "REST endpoints, WebSocket chat, validation", "APIRouter, WebSocket, Depends"],
    ["SQLAlchemy 2, Alembic, psycopg 3", "Database access and migrations", "PostgreSQL persistence", "Session, migrations in backend/alembic"],
    ["PyMongo and GridFS", "MongoDB driver", "Encrypted file storage and logs", "GridFSBucket"],
    ["bcrypt, PyJWT, cryptography", "Security libraries", "Password hashing, sessions, AES-GCM encryption", "hashpw, jwt.encode, AESGCM"],
    ["Tesseract OCR with pytesseract, OpenCV, pypdfium2", "OCR and image processing", "Text extraction from documents (FR-4.2)", "image_to_data"],
    ["scikit-learn 1.9, pandas, NumPy, joblib", "Machine-learning libraries", "TF-IDF, cosine similarity, prediction models", "TfidfVectorizer, LogisticRegression"],
    ["ReportLab and Matplotlib", "PDF and chart generation", "Fundability Diagnostic Report", "analytics/report.py"],
    ["llama.cpp server with a Qwen2.5 1.5B GGUF, or an external API", "Language-model server", "Assistant free-text answers (FR-9.7)", "OpenAI-compatible /v1/chat/completions or Anthropic Messages"],
    ["SMTP (Mailpit in development)", "Email delivery", "Password recovery", "smtplib over STARTTLS"],
    ["Playwright, Vitest, pytest", "Test tools", "Browser, frontend and backend tests", "e2e, src/**/*.test.ts, backend/tests"],
]

API_ROWS = [  # method, endpoint, purpose, auth, request, success, errors
    ("POST", "/api/auth/register", "Register account (FR-1.1)", "None", "email, password, role", "201 account", "409 duplicate, 422 invalid"),
    ("POST", "/api/auth/login", "Log in (FR-1.2)", "None", "email, password", "200 and session cookies", "401, 429"),
    ("POST", "/api/auth/forgot-password", "Request recovery link (FR-1.5)", "None", "email", "200 generic message", "422, 429"),
    ("POST", "/api/auth/reset-password", "Set new password (FR-1.5)", "Recovery token", "token, new password", "200", "400 expired or used"),
    ("GET", "/api/auth/me", "Current user (FR-1.4)", "Session", "none", "200 user and role", "401"),
    ("PUT", "/api/businesses/me", "Create or update business profile (FR-2.1)", "Business", "profile fields", "200 profile", "403, 422"),
    ("POST", "/api/businesses/me/financials", "Add a financial year (FR-2.2)", "Business", "year and figures", "201 record", "409 duplicate year, 422"),
    ("GET", "/api/businesses/me/versions", "Version history (FR-2.5)", "Business", "none", "200 list", "403"),
    ("GET", "/api/businesses/{id}", "Business profile (FR-4.6, FR-6.4)", "Session", "none", "200 profile", "403, 404"),
    ("PUT", "/api/investors/me", "Create or update investor profile (FR-3.1)", "Investor", "profile fields", "200 profile", "403, 422"),
    ("POST", "/api/documents", "Upload a verification document (FR-4.1)", "Business", "multipart: doc_type, file", "202 document", "413, 415"),
    ("GET", "/api/verification/status", "Score, badge and document states (FR-4.6)", "Business", "none", "200 sections", "403"),
    ("GET", "/api/recommendations", "Ranked recommendations (FR-5.4)", "Investor", "paging", "200 list with explanation", "403"),
    ("GET", "/api/search", "Search, filter and sort (FR-7.1 to FR-7.4)", "Session", "q, sector, tier, ranges, sort", "200 count and results", "422"),
    ("GET", "/api/rankings", "Tier ranking (M-6)", "Session", "filters", "200 list", "401"),
    ("POST", "/api/introductions", "Request an introduction (FR-8.6)", "Investor", "business id, note", "201", "409"),
    ("POST", "/api/conversations", "Open a conversation (FR-8.1)", "Session", "counterpart", "201", "403 not matched"),
    ("GET", "/api/conversations/{id}/messages", "History (FR-8.2)", "Participant", "paging", "200 ciphertext list", "403, 404"),
    ("WS", "/ws/chat/{conversation_id}", "Real-time chat (FR-8.3)", "Participant", "ciphertext frame", "pushed frame", "closed if unauthorised"),
    ("GET", "/api/businesses/{id}/analytics", "Estimate, risk, ROI, health, runway (FR-9.1 to FR-9.5)", "Session", "none", "200 metrics", "403, 404"),
    ("GET", "/api/businesses/me/fundability-report", "Fundability Diagnostic Report (FR-9.6)", "Business", "none", "200 PDF", "403, 409"),
    ("POST", "/api/assistant/conversations/{id}/messages", "Ask the assistant (FR-9.7)", "Session", "question", "200 reply", "429, 503"),
    ("POST", "/api/businesses/{id}/reviews", "Rate and review (FR-11.1, FR-11.2)", "Investor", "stars, text", "201 pending review", "403, 422"),
    ("GET", "/api/admin/audit-logs", "Audit logs (FR-12.1)", "Administrator", "filters", "200 list", "403"),
    ("GET", "/api/admin/verifications", "Review queue (FR-12.6)", "Administrator", "badge, sort, reason", "200 list", "403"),
    ("POST", "/api/admin/verifications/{id}/override", "Approve or reject (FR-12.2)", "Administrator", "decision, reason", "200 badge", "409, 422"),
    ("GET", "/api/admin/alerts", "Fraud alerts (FR-12.3)", "Administrator", "status", "200 list", "403"),
    ("PATCH", "/api/admin/moderation/{id}", "Moderate a review (FR-12.4)", "Administrator", "action, reason", "200", "403, 404"),
    ("GET", "/api/admin/analytics", "Platform analytics (FR-12.5)", "Administrator", "period", "200 totals", "403"),
    ("POST", "/api/admin/atl/imports", "Import taxpayer list (FR-4.8)", "Administrator", "CSV file", "201 staged release", "422"),
    ("GET", "/api/health", "Service health", "None", "none", "200 ok or degraded", "-"),
]

SCREENS = {  # original image paragraph -> screenshot, in the figure order of Section 4.5 and 5.4
    397: "Public_Website/public_login.png", 399: "Business_Portal/business_profile.png", 401: "Business_Portal/business_verification_centre.png",
    403: "Investor_Portal/investor_recommendations.png", 405: "Investor_Portal/investor_business_view.png", 407: "Business_Portal/business_analytics.png",
    409: "Investor_Portal/investor_conversation.png", 411: "Admin_Portal/admin_dashboard.png",
    456: "Public_Website/public_register_role_selection.png", 459: "Business_Portal/business_financials.png", 462: "Business_Portal/pending_pending_verification_upload.png",
    465: "Investor_Portal/investor_discover.png", 468: "Investor_Portal/investor_business_financials.png", 471: "Business_Portal/business_tier_ranking.png",
    474: "Business_Portal/business_messages.png", 477: "Admin_Portal/admin_review_evidence.png",
}
CAPTIONS = {
    398: "Login screen", 400: "Business profile", 402: "Document verification", 404: "Discovery feed", 406: "Business profile, investor view",
    408: "Predictive analytics", 410: "Secure messages", 412: "Administrator overview",
    457: "Registration and role selection", 460: "Financial records", 463: "Figure 5.3: Screen S3: document verification with a pending badge",
    466: "Figure 5.4: Screen S4: business discovery", 469: "Figure 5.5: Screen S5: business financials, investor view",
    472: "Figure 5.6: Screen S6: tier and ranking", 475: "Figure 5.7: Screen S7: conversation list", 478: "Figure 5.8: Screen S8: review of a verification case",
}
DIAGRAMS = {101: "context", 278: "usecase", 348: "architecture", 362: "class", 366: "seq_verification", 369: "seq_recommendation",
            372: "seq_chat", 375: "activity_verification", 378: "state_badge", 381: "dfd", 385: "erd", 414: "navigation", 487: "deployment"}


def apply(d, ctx):
    P, schema = d.set, ctx["schema"]
    for n, name in DIAGRAMS.items():
        d.picture(d.P[n], str(ctx["diagrams"] / f"{name}.png"), max_height_emu=MAX_H)
    for n, rel in SCREENS.items():
        d.picture(d.P[n], str(ctx["shots"] / rel), max_height_emu=MAX_H)
    for n, text in CAPTIONS.items():
        P(n, text)

    # ---------------- 4.1 and 4.2
    P(344, "Venture Bridge was developed with the Scrum framework [4], an iterative and incremental Agile process. The product backlog was the functional requirement catalogue of Chapter 3, ordered by priority. A requirement is treated as done when its acceptance criteria pass in automated tests. No staging server was available, so increments were verified on a local Docker Compose stack.")
    P(350, "Architecture style. Venture Bridge uses a three-tier layered client-server architecture behind an Nginx reverse proxy. The presentation layer is a Next.js application using React and TypeScript. The application layer is a modular FastAPI service exposing a REST API and a WebSocket endpoint, with session, CSRF and role checks in front of every protected route, and a separate worker process that runs background jobs. The data and AI layer contains PostgreSQL, MongoDB (GridFS files and logs), the scikit-learn models and the Tesseract OCR pipeline. The backend is a modular monolith: each functional area is its own package with its routes, services and data access.")
    P(351, "Communication. The browser talks to the application over HTTP (HTTPS when deployed) for REST calls and WebSocket for chat. Uploads queue a job; the worker runs OCR and verification and records the result. The language model and the e-mail server are called with timeouts (NFR-P5, NFR-R3).")
    for key, resp, tech in [("Web client", None, "Next.js, React, TypeScript, Tailwind CSS, Astryx, Chart.js"),
                            ("API layer", "Routing, validation, session and CSRF checks, role-based authorisation, rate limiting, error mapping", "FastAPI, Pydantic, PyJWT, bcrypt"),
                            ("Verification pipeline", "Preprocessing, OCR, category check, similarity, rules, Trust Score, review hold", "Tesseract, OpenCV, Python"),
                            ("ML engine", None, "scikit-learn, pandas, NumPy"),
                            ("Assistant adapter", "Stored-record answers, prompt construction, private-data removal, model call, timeouts", "HTTP client, llama.cpp or external API"),
                            ("Data stores", "Relational data, encrypted files, audit and application logs", "PostgreSQL, MongoDB GridFS"),
                            ("Report and chart export", None, "ReportLab, Matplotlib")]:
        row_by_key(d, 84, key, [None, resp, tech])
    add_row(d, 84, ["Job worker", "M-4, M-6, M-10", "Runs OCR, verification, report, ranking and maintenance jobs with retries", "Python worker process"])
    for key, decision, why in [("ADR-2", "Use PostgreSQL for transactional data and MongoDB for files (GridFS) and logs", "Profiles, scores and messages need relational integrity; files and append-only logs suit MongoDB and are backed up together."),
                               ("ADR-4", None, "Works with small datasets, gives probabilities and can be explained (BO-5). It had the lowest cross-validated log loss on the synthetic data."),
                               ("ADR-6", "Use signed JWT sessions in HTTP-only cookies with CSRF tokens", "Keeps the token away from page scripts; a per-user token version allows revocation.")]:
        row_by_key(d, 85, key, [decision, why, None])
    add_row(d, 85, ["ADR-7", "Encrypt chat end to end in the browser (ECDH P-256, AES-GCM)", "The server never holds message text (FR-8.4).", "Server-side encryption only"])
    add_row(d, 85, ["ADR-8", "Store uploaded files in MongoDB GridFS, encrypted with AES-GCM", "No file is written to application disk; one backup covers files and logs.", "Encrypted disk volume"])
    add_row(d, 85, ["ADR-9", "Send every flagged verification to a person", "Automatic checks cannot prove authenticity.", "Automatic rejection"])

    # ---------------- 4.3 design models text
    P(361, "Class diagram. The class diagram shows the main domain classes and services. A User has one role and owns at most one BusinessProfile or InvestorProfile. A BusinessProfile has financial records and verification documents whose results the verification service combines into the Trust Score and badge. The recommendation, ranking and analytics services read profiles to produce match scores, tiers and estimates. Conversations connect an investor with a business and hold encrypted messages.")
    P(365, "Document verification (FR-4.1 to FR-4.9, UC-3). The business user uploads a document; the API validates and stores it encrypted and queues a job; the worker runs OCR, compares the text with the profile, applies the rules, stores the Trust Score and badge and notifies the user.")
    P(368, "Recommendation feed (FR-5.1 to FR-5.4, UC-4). The API loads the investor's preferences and the verified businesses, the engine computes TF-IDF similarity and the composite score, caches the result and returns a ranked list with an explanation.")
    P(371, "Secure chat (FR-8.1 to FR-8.6, UC-6). The sender's browser encrypts the message and sends it; the server checks the session and the match rule, stores only ciphertext and pushes it to the recipient, whose browser decrypts it.")
    P(374, "Activity diagram. The activity diagram models the verification workflow from upload to badge assignment, including invalid files, unreadable text and flagged sets held for review.")
    P(377, "State diagram. The state diagram models the verification badge defined by BR-4 and BR-17: Not Verified, Pending and Verified, with transitions caused by scoring, flags, administrator decisions and changes to identity data.")
    P(380, "Data flow diagrams. Level 0 of the data flow diagram is the context diagram in Figure 2.1. Level 1 below decomposes Venture Bridge into its main processes, data stores and external entities.")

    # ---------------- 4.4 data design
    P(384, f"The information domain consists of accounts, profiles, financial records, documents and verification results, recommendations and predictions, conversations, reviews, jobs and audit records. PostgreSQL holds {len(schema)} tables with foreign keys and constraints. MongoDB holds the uploaded files and extracted text in the GridFS bucket 'vault', application logs and a mirror of the audit log. A PostgreSQL row stores the storage key of its GridFS file; the file bytes are encrypted with AES-GCM before they are written. Documents and CNIC data are removed within 30 days of a deletion request (NFR-PR1); audit logs are kept for at least 12 months and application logs for 90 days. Figure 4.9 shows the main entities.")
    P(387, "Data dictionary. Table 4.3 lists every PostgreSQL table with its columns (PK: primary key; FK: foreign key) and the MongoDB collections.")
    rows = []
    for name, cols in sorted(schema.items()):
        text = ", ".join(f"{c} ({'PK' if k == 'PK' else 'FK' if k.startswith('FK') else t.lower()})" for c, t, k, _ in cols)
        rows.append([name, text, ENTITY_NOTE.get(name, "")])
    rows += [["vault.files, vault.chunks (MongoDB)", "_id (storage key), length, chunkSize, uploadDate, chunk data", "GridFS bucket of encrypted uploads, extracted text and generated reports."],
             ["audit_logs (MongoDB)", "actor_id, action, entity, entity_id, details, timestamp", "Mirror of the audit trail."],
             ["app_logs (MongoDB)", "timestamp, level, logger, message", "Application logs without personal content."]]
    d.rows(86, rows)
    P(390, "Normalization. The relational schema separates profiles, financial records, documents, results, messages and reviews into tables linked by foreign keys. The current Trust Score, badge and tier are cached on the profile and recomputed when their inputs change; their history is kept in separate record tables.")
    P(391, "Constraints. Email is unique; stars are between 1 and 5; scores are between 0 and 100; the minimum ticket may not exceed the maximum; a business has one financial record per year; there is one conversation per investor and business. A file is written to GridFS and read back before its database row is saved; if MongoDB is unavailable the upload is refused.")
    P(392, "Indexes. Unique indexes on user e-mail and on the natural keys above; indexes on the foreign keys and on the columns used to filter and order the review queue, message history, notifications and jobs.")

    # ---------------- 4.5 human interface
    P(394, "Users work from a role-specific side navigation, a top bar with search, assistant panel, theme switch and notifications, and pages built from the same components. Forms validate next to each field, uploads show progress and state, and consistent colours mark badges and tiers. The layout adapts from phone to wide desktop widths. Table 4.4 lists the main screens, followed by screenshots of the implemented screens.")
    for key, main in [("S3 Document Verification", "Category sections with drag and drop, progress and state, check cards, Trust Score ring, badge"),
                      ("S4 Discovery Feed", "Match count, ranked cards with 'Why this match?', save and dismiss, search and filters on the discovery page"),
                      ("S8 Admin Console", "Overview, review queue with filters and redacted preview, fraud alerts, moderation, audit logs, analytics")]:
        row_by_key(d, 87, key, [None, None, main, None])
    P(413, "Navigation flow. The navigation flow shows how each role moves between screens after login.")

    # ---------------- 4.6 security
    sec = {
        "SEC-1": ("bcrypt [10] with cost 12; password strength rule; 5 failed logins lock the account for 15 minutes; per-address rate limit; generic error text", "Warning log for lockouts"),
        "SEC-2": ("Signed JWT [11] in an HTTP-only cookie, 60-minute expiry, revocation by token version; Secure cookie flag and HTTPS when deployed", None),
        "SEC-3": ("Role dependency on every route plus ownership checks; an automated test fails if a route has no declared policy", None),
        "SEC-4": ("Parameterised queries through the ORM, Pydantic validation, React output encoding, CSRF token on changing requests, security headers", "Validation failures logged"),
        "SEC-5": ("Content sniffing allows only JPG, PNG and PDF; 10 MB limit; server-generated storage key; nothing written to application disk", None),
        "SEC-6": ("AES-GCM encryption of files and CNIC values; access limited to owner and administrators; CNIC masked; administrators see a redacted preview by default", "Audit entry for document access"),
        "SEC-7": ("End-to-end encryption in the browser; only ciphertext and nonces stored", None),
        "SEC-9": ("Errors caught per document; document marked unreadable with capture advice; bounded job retries", "Warning log with document id"),
        "SEC-10": ("Timeouts and friendly errors; core functions continue without the model or e-mail server", None),
        "SEC-13": ("Backup and restore scripts for PostgreSQL and MongoDB; restore rehearsed into throwaway containers", "Script output"),
    }
    for key, (control, log) in sec.items():
        row_by_key(d, 88, key, [None, control, log, None])
    P(421, "Logging levels and protection. Logs use INFO for normal events, WARNING for rejected or suspicious requests and ERROR for failures. Passwords, tokens, CNIC numbers, document text and message content are not written to logs. Application logs are stored in MongoDB and are readable only by administrators.")
    P(422, "Retention and monitoring. Application logs are kept for 90 days and audit logs for at least 12 months. A health endpoint reports database and storage state; external uptime monitoring awaits public deployment.")
    P(427, "Sprints were planned as two-week units. The status column records what each sprint's scope reached at the time of this revision.")
    for key, value in [("Sprint 1 (weeks 1-2)", "Implemented"), ("Sprint 2 (weeks 3-4)", "Implemented; no staging host"), ("Sprint 3 (weeks 5-6)", "Implemented"),
                       ("Sprint 4 (weeks 7-8)", "Implemented"), ("Sprint 5 (weeks 9-10)", "Implemented"), ("Sprint 6 (weeks 11-12)", "Implemented on synthetic data"),
                       ("Sprint 7 (weeks 13-14)", "Implemented"), ("Sprint 8 (weeks 15-16)", "Testing done locally; no load target met at 100 users, no pilot, no deployment")]:
        row_by_key(d, 90, key, [None, None, None, None, value])

    # ---------------- Chapter 5
    P(432, "This chapter documents how the design is implemented and deployed. It presents the algorithms, components, interfaces and operational configuration needed to understand and evaluate the system.")
    P(435, "This section gives the pseudocode of the core algorithms as implemented. Weights and thresholds are default values held in the code or configuration; they are not yet validated with real outcome data.")
    for t, body in ALGORITHMS.items():
        cell(d, t, 1, 0, body)
    cell(d, 92, 0, 0, "Algorithm 2: Trust Score and verification badge (M-4, FR-4.2 to FR-4.7)")
    d.rows(97, LIBRARIES)
    P(450, f"Table 5.2 specifies the main REST endpoints and the chat WebSocket. The delivered API has {len(ctx['routes'])} REST operations; every one is listed in Appendix F and in the generated OpenAPI description. All use JSON unless stated and return a consistent error body.")
    d.rows(98, [[f"API-{i:02d}", *row] for i, row in enumerate(API_ROWS, 1)])
    P(454, "This section shows the implemented screens of each subsystem, captured from the running application with fictional demonstration data. Chapter 7 presents the complete set.")
    for n, text in {455: "Registration. The user chooses a role and enters e-mail and password; errors appear beside the fields.",
                    458: "Financial records. The business user records figures by year; saving refreshes charts, tier and estimates.",
                    461: "Document verification. Each category shows its file, progress and result; the badge stays Pending until the requirements are met.",
                    464: "Business discovery. Users search, filter and sort businesses by sector, tier, status and financial ranges.",
                    467: "Business profile for investors. Financial charts, verification summary, funding need, estimates and reviews.",
                    470: "Tier and ranking. Shows the tier, ranking score, the weight of each factor and how to move up.",
                    473: "Secure messages. Matched users exchange end-to-end encrypted messages; unread counts clear on opening.",
                    476: "Verification review. The administrator sees extracted fields beside profile values, checks and a redacted preview, and decides with a reason."}.items():
        P(n, text)

    # ---------------- 5.5 deployment
    row_by_key(d, 99, "Development", ["Developer machine with Docker Compose", "PostgreSQL and MongoDB with seeded synthetic data", "Feature work and tests"])
    row_by_key(d, 99, "Testing and staging", ["Throwaway containers on the developer machine; GitHub Actions runners", "Synthetic data and generated documents", "Automated integration, browser and security tests"])
    row_by_key(d, 99, "Production", ["Planned: Linux server hosted by Alright Tech behind Nginx with TLS", "Not yet deployed", "Live use after release approval"])
    P(483, "Server setup. Docker Compose runs Nginx, the Next.js frontend, the FastAPI backend, the job worker, PostgreSQL 15, MongoDB 7 and, in the development profile, a local language-model server and Mailpit. Database data are kept in named volumes; uploaded files are inside MongoDB. Secrets are supplied as environment variables kept out of the repository.")
    P(484, "CI/CD. A GitHub Actions workflow runs type checking, lint, unit tests, build and dependency audit for the frontend; migrations, tests and dependency audit for the backend; then starts the Compose stack, seeds synthetic data and runs the browser tests. It runs for the main branch and pull requests, and can publish container images. Automatic deployment to a server is not configured.")
    P(485, "Backup and monitoring. Scripts back up PostgreSQL and MongoDB, including the files, and restore them; scheduling them and external monitoring are tasks for deployment.")
    P(486, "Deployment diagram. Figure 5.9 shows the Compose topology.")
    P(488, "Figure 5.9: Deployment diagram")
    P(489, "Chapter Summary. This chapter described the algorithms, libraries, AI components, REST API, user interface and deployment. Chapter 6 records how the implementation was tested and traced to the requirements.")
