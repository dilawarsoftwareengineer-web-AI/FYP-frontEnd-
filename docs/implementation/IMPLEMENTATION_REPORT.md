# Venture Bridge: completion of four modules

Verified on a local Docker stack on 27 December 2026. This report supersedes the statements about these four modules in `docs/final-report/`, `docs/AUDIT_REPORT.md` and `docs/MODULES.md`, which were written before this work.

## 1. Status

| Module | Before | After | What is still open |
| --- | --- | --- | --- |
| Predictive analytics (funding model) | Prototype | **Complete with the original model; SEC model ready as an experiment** | Your approval is needed to switch models |
| AI assistant | Prototype | **Working end to end; answer quality limited by the local model** | No hosted-model API key (section 8) |
| Background jobs | Partial | **Complete** | Email or push notifications are not implemented (in-app only) |
| M-6 ranking and tiers | Partial | **Complete** | Weights follow the SRS; they are not fitted to outcome data |
| Business document verification | Three upload slots | **Six requested sections plus the registration certificate** | Document-based only; not confirmed with any authority |

## 2. Predictive analytics

**Purpose.** Show an estimate of funding success with risk, expected ROI, Health Score and runway.

### 2.1 Production model (v1, unchanged)

Logistic regression on 3,000 **synthetic** rows (`ml/synthetic.py`); not real funding data. Test results: accuracy 0.713, precision 0.741, recall 0.899, F1 0.812, ROC-AUC 0.741. Always answering "funded" gets F1 0.817, so F1 says little here. The model file is byte-identical to the one in commit `4bf5032`; only its metadata gained the typical input values used for explanations.

Added around it: stored prediction history (a row only when inputs or model change), "What moved this estimate", model version and data notice.

### 2.2 Experimental model (v2, SEC filings)

Not used unless `ML_MODEL_VERSION=v2` is set. **It should not replace v1 without your approval.** The two cannot be compared by their scores: they predict different things from different data.

**What was inspected.** 42 quarterly Form C ZIPs (2016 Q2 to 2026 Q3, downloaded 27 December 2026), 36,478 filings: 11,123 offering statements (C), 11,823 amendments, 5,668 progress updates, 5,370+ annual reports, 1,095 withdrawals, 1,004 terminations. No duplicate filing numbers. 9,168 companies; 1,271 filed more than one offering, so only each company's first is used.

| Table | Contents |
| --- | --- |
| FORM_C_SUBMISSION | Filing number, type, date, company number (CIK) |
| FORM_C_ISSUER_INFORMATION | Name, legal form, incorporation date, address |
| FORM_C_DISCLOSURE | Target and maximum amount, deadline, employees, two years of balance-sheet and income figures |
| Co-issuer, jurisdiction and signature tables | Not used |

The structured fields do **not** record the amount actually raised or whether an offering succeeded (progress updates hold free text), which is why the target comes from later Form D notices. Revenue growth is missing for 61% of rows, profit margin for 47%, cash runway for 28%.

**Suitability.** Usable for research on follow-on private funding of US crowdfunding companies. Not suitable as evidence about Pakistani businesses, and nothing in it verifies a business's legitimacy.

**Other sources.** A Crunchbase export on Kaggle was looked at and not used (no financial figures, and the outcome leaks into the inputs). UCI, Hugging Face and World Bank were not searched in depth.

**Data.** US SEC Regulation Crowdfunding (Form C) data sets 2016 Q2 to 2026 Q3, joined by company number to Form D notices 2008 Q1 to 2026 Q3. US government public data. `ml/sec_download.py` fetches it (117 files); the raw files are not committed.

**Target.** One row per company, from its first Form C. Positive if it filed a new Form D 61 to 730 days later. Only filings up to 30 September 2024 are used, so every outcome is fully observed. 7,615 companies, 588 positive (7.7%).

**Inputs.** Revenue size, revenue growth, profit margin, company age, amount sought, cash runway, earlier funding. Unknown values are not treated as zero: they are imputed with the training median plus a "was missing" flag, after clipping outliers to the 1st and 99th percentiles (`app/analytics/preprocessing.py`). PKR figures are converted at `USD_PKR` (default 280).

**Split.** Trained on 5,618 companies filing before 2023, tested on 1,997 filing from 2023. Tuning, model choice and threshold use 5-fold cross-validation on the training part only.

**Comparison on the test set** (base rate 5.4%).

| Model | CV log loss | Precision | Recall | F1 | ROC-AUC | PR-AUC | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Base rate | 0.292 | 0.054 | 1.000 | 0.102 | 0.500 | 0.054 | 0.052 |
| Logistic regression | 0.272 | 0.165 | 0.523 | 0.251 | 0.786 | 0.155 | 0.049 |
| Random forest | 0.270 | 0.179 | 0.467 | 0.258 | 0.791 | 0.170 | 0.049 |
| **Gradient boosting** | **0.270** | 0.189 | 0.514 | 0.276 | 0.790 | 0.186 | 0.048 |

Gradient boosting (lowest CV log loss) is the experimental model. Confusion matrix at threshold 0.126: `[[1654, 236], [52, 55]]`. XGBoost was not tried.

**What this means.** The model ranks companies usefully: in the fifth it scores highest, 15.3% raised again, against 0.5% in the lowest fifth. **It does not meet the SRS target of F1 ≥ 0.75**: the outcome is rare, and these inputs cannot identify it that precisely. It also predicts somewhat high on newer filings (for example 2.0% predicted against 0.5% observed in the lowest fifth).

**Risk bands.** Probabilities rarely exceed 20%, so the SRS rule BR-13 (Low from 80%, Moderate from 50%) would call every business High risk. For this model: Low from 17.1% (twice the training base rate), Moderate from 8.6% (the base rate), otherwise High. **This departs from BR-13 and should be agreed with your supervisor.**

**Features of the app.** Stored prediction history (a row only when inputs or model change), "What moved this estimate", model version and data notice, and `GET /api/analytics/model`.

**Limitations.**
- US crowdfunding companies, not Pakistani businesses.
- A Form D records a private securities sale; funding by loan, grant or unfiled investment counts as "not raised".
- Amount sought and earlier funding carry most of the signal. Revenue, growth and margin add little.
- Asking for a larger amount raises the estimate. This is a correlation in the data, not advice, and a business could exploit it.
- The model does not use Trust Score, ratings or sector.
- Amounts in rupees convert to small dollar sums compared with the training companies (PKR 5,000,000 is about USD 18,000), so typical Pakistani requests score very low. The demo business scores 1.5%.

## 3. AI assistant

**Purpose.** Answer questions about the user's own scores, ranking, predictions, matches and how to use the platform.

**Flow.** Question → redaction and prompt-injection screen → authorised facts from the database (`context.py`) plus help articles found by TF-IDF (`knowledge.py`) → language model → checks (`answer.py`) → stored encrypted (AES-GCM).

**Model.** Any OpenAI-compatible or Anthropic endpoint. The local default is Qwen2.5-1.5B-Instruct (Q4_K_M, Apache-2.0) served by llama.cpp. No model was trained.

**Checks on each reply.** A reply is replaced by one composed from platform records, and labelled as such, if it quotes a figure not found in the sources, puts the user in a different tier from the recorded one, is empty, or the model fails or times out. Replies cut off at the token limit are trimmed to the last full sentence.

**Access rules.** A business sees its own data; an investor sees their preferences and public data of Verified businesses; an admin sees queue counts. CNIC, owner name, email and documents are never sent. Another user's conversation returns 404. Limit: 20 questions per hour.

**Measured with the local model.** Replies took 43 to 79 seconds on 4 CPU threads; the timeout is 90 seconds.

**Important limitation.** The 1.5B model still states wrong things that the checks cannot catch. From live runs:
- "Tier 2 is the lowest tier that requires at least two years of revenue figures" and "you have not provided revenue figures" (three years had been entered).
- "Tier 2 ... indicating it has a revenue of less than PKR 1,000,000" (no such rule).

It is suitable for development only. For a demonstration or real use, configure a hosted model (`ASSISTANT_PROVIDER` and its API key).

## 4. Background jobs

**Purpose.** Run slow or periodic work outside web requests.

**Architecture.** A queue in the `background_jobs` table. In Docker a separate `worker` container runs it (`JOB_RUNNER=external`); in development it runs inside the API process. No new dependency.

| Job | Trigger |
| --- | --- |
| `verification` (OCR, trust score) | Document upload |
| `report` | Fundability report request |
| `tier_recalc`, `analytics_refresh` | Changes to a business |
| `rank_all` | Every 24 hours or on admin request |
| `maintenance` (retention, expired tokens, old jobs, model check) | Every 24 hours or on request |
| `analytics_rollup` (daily platform totals) | Every hour or on request |

**Behaviour.** States queued → running → succeeded or failed, shown as Pending, Processing, Completed, Failed. Idempotency keys prevent duplicates; failures retry up to 3 attempts; stopping the worker finishes the current job first. Heartbeats appear on the admin Background Jobs page.

**Not included.** Scheduled model retraining, because the training data is static.

## 5. Ranking and tiers (M-6)

**Formula (SRS).** `S = 0.35·Revenue + 0.30·Growth + 0.15·Age + 0.10·Trust + 0.10·Rating`, each factor scaled to 0–1. Revenue is capped at PKR 50,000,000, compound yearly growth at 50%, age at 5 years.

**Missing data.** An unavailable factor is left out and the other weights are re-scaled; it is not counted as zero. With no financial data there is no score and no position. Fewer than 3 ratings gives the neutral value 0.5.

| Tier | Rule |
| --- | --- |
| Tier 1 | S ≥ 0.70 and at least 3 years of figures |
| Tier 2 | S ≥ 0.40 and at least 2 years |
| Tier 3 | Otherwise |

**Order.** Tier, then score, then Trust Score, then year established, then id. Only Verified businesses are ranked. Weights and thresholds can be set with `TIER_*` variables (for example `TIER_W_REVENUE`, `TIER_TIER1_SCORE`); invalid values stop the application at start-up.

**Kept separate.** Trust Score (document checks), funding probability (model), match score (recommendations), ranking score and tier are five different values.

**Screens.** Business "Tier and Ranking" (breakdown, position, what to improve, history); investor and admin "Rankings"; a rank column and sort in Discover.

## 6. Business document verification

**Sections.** Each has its own upload, status and result (PDF, JPG, PNG, up to 10 MB; files encrypted).

| Section | Requirement | Read and checked | Counts toward Trust Score |
| --- | --- | --- | --- |
| NTN registration certificate | Required | NTN, name, owner, CNIC against the profile | Yes (as before) |
| Income tax return | Where applicable | NTN, taxpayer name, tax year, filing date; an exception reason can be given instead | No |
| Bank account certificate | Recommended | Account title, bank, account number (last 4 kept), date | No |
| Address proof | Recommended | Address against profile, date | No |
| Business activity evidence | Optional | Business name present, date | No |
| CNIC front and back | Where applicable | Number and name against profile | Front only (as before) |
| Business registration certificate | Existing requirement | Name, registration number | Yes (as before) |

Your brief lists six sections and does not include the registration certificate. It is kept as a seventh card because the Trust Score depends on it.

**Trust Score.** The formula and its three inputs are unchanged. Supporting documents add evidence only: a real mismatch (NTN, taxpayer name, account holder, address, CNIC back, or one file used twice) holds the badge at Pending until an administrator decides.

**Statuses.** Pending, Processing, Under Review, Verified (Document-Based), Rejected, Resubmission Required. A document is Verified only if at least one value matched your details and nothing was questioned.

**Review and history.** Administrators approve, reject or request resubmission for one document (`POST /api/admin/documents/{id}/review`) or decide the business badge as before. Every upload, processing result, decision and removal is recorded. Flagged or reviewed documents cannot be removed, only replaced.

**Limitations.** This checks uploaded images against what the business typed. It does not contact FBR, SECP, NADRA or a bank, and a forged but consistent document would pass. Extraction relies on labelled English text; Urdu text, handwriting and unusual layouts will often give "Under Review". Tests used generated documents, not real ones.

## 7. Database and API changes

| Migration | Change |
| --- | --- |
| `0007_ranking` | `business_profiles.tier_score` |
| `0008_jobs` | New job kinds, `worker_heartbeats`, `platform_snapshots` |
| `0009_assistant` | `assistant_conversations`, `assistant_messages` |
| `0010_predictions` | `predictions.input_hash`, `features`, `contributions` |
| `0011_documents` | Five new document categories, per-document review, `document_events`, NTN and address on the profile |

New or extended endpoints:
- `GET /api/businesses/{id}/predictions`
- `GET /api/businesses/{id}/tier` (extended), `GET /api/rankings`, `GET /api/search?sort=rank`
- `GET|POST /api/assistant/conversations`, `DELETE /api/assistant/conversations/{id}`, `GET|POST .../{id}/messages`, `POST /api/assistant/messages/{id}/retry`
- `PUT /api/verification/details`, `GET /api/verification/history`, `GET|DELETE /api/documents/{id}[/file]`, `POST /api/admin/documents/{id}/review`
- `GET /api/businesses/me/jobs`, `POST /api/admin/jobs/run/{kind}`, `GET /api/admin/platform-snapshots`

## 8. Test evidence

| Check | Result |
| --- | --- |
| Backend tests (SQLite) | 683 passed, 2 skipped |
| Frontend type check | No errors |
| Frontend lint | 0 errors, 6 warnings |
| Frontend unit tests | 73 of 73 passed |
| Migrations on PostgreSQL 15 | Database at `0011_documents` |
| Live document test (real Tesseract) | 8 generated documents processed in 50 s; all checks passed |
| Live journey through HTTPS (model v1) | 34 checks passed; 2 status requests had to be retried |
| Six new or changed screens in Chromium | No console errors, no HTTP errors, no overflow at 390 px |
| Worker restart | Stopped cleanly, restarted healthy |

The live journey registers a business, an investor and an admin; enters three years of figures; checks prediction, explanations and history; uploads a document processed by OCR in the worker; approves it; checks tier, position, rankings, search and recommendations; asks the assistant two questions; checks access refusals; and runs platform jobs.

The live document test uploads every section, checks that card and account numbers are masked, that a wrong bank account holder holds the badge without changing the Trust Score, that an administrator can ask for a resubmission and the replacement verifies, that the owner can preview a file and an anonymous request cannot, and that the history is recorded. The images were clean and generated, so it says nothing about accuracy on real scans.

**Intermittent fault seen.** Several live runs lost a connection to `https://localhost` while the server was busy with OCR or the local model. The requests did not appear in the nginx log, so they did not reach the application; Docker Desktop's port forwarding is the suspect, not confirmed. The test script now retries read-only requests. One assistant reply also exceeded the 90-second limit and was answered from platform records, as designed.

**Not run.** The Playwright specs in `e2e/` (the installed browser version does not match, and they need seeded demo accounts). CI passed on commit `674ba93`; it has not run on the SEC model and document verification changes made after it, which are not committed. The backend suite was not run against PostgreSQL.

Screenshots are in [screenshots/](./screenshots/). `analytics.png` was taken while the experimental v2 model was serving; production serves v1.

## 9. Remaining blockers

1. **Local outcome data.** No Pakistani funding outcomes exist to train or check the model against.
2. **Hosted language model.** `.env` has no `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` value.

## 10. Running it

```bash
docker compose -f docker-compose.yml -f docker-compose.free-services.yml up -d --build
```

Put the chat model file in `./models/` first. Open https://localhost. To retrain the funding model, from `backend/`: `python -m ml.sec_download` (needs `SEC_CONTACT_EMAIL`), `python -m ml.sec_dataset`, `python -m ml.train_sec`, then rebuild the backend image.

## Update 2026-12-27

Chat screens redesigned on `feature/ui-redesign`. Test results: [TEST_RESULTS_2026-12-27.md](../TEST_RESULTS_2026-12-27.md). The sections above are unchanged.
