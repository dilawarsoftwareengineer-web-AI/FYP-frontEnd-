# Venture Bridge: completion of four modules

Verified on a local Docker stack on 27 December 2026. This report supersedes the statements about these four modules in `docs/final-report/`, `docs/AUDIT_REPORT.md` and `docs/MODULES.md`, which were written before this work.

## 1. Status

| Module | Before | After | What is still open |
| --- | --- | --- | --- |
| Predictive analytics (funding model) | Prototype | **Application features complete; model still trained on synthetic data** | A real dataset has not been downloaded (section 8) |
| AI assistant | Prototype | **Working end to end; answer quality limited by the local model** | No hosted-model API key (section 8) |
| Background jobs | Partial | **Complete** | Email or push notifications are not implemented (in-app only) |
| M-6 ranking and tiers | Partial | **Complete** | Weights follow the SRS; they are not fitted to outcome data |

## 2. Predictive analytics

**Purpose.** Estimate a business's chance of funding and show its risk, expected ROI, Health Score and runway.

**Architecture.** `ml/train.py` trains and saves a scikit-learn pipeline and its metadata. `app/analytics/predictor.py` loads it once; nothing is retrained per request. `app/analytics/service.py` builds the inputs from the database.

**Model.** Logistic regression with standard scaling and one-hot encoding, C chosen by 5-fold cross-validation on log loss. No class re-weighting, so the percentage stays calibrated.

**Data.** `ml/synthetic.py`: 3,000 generated rows, seed 42, 80/20 stratified split. **It is not real funding data.**

**Results on the synthetic test set (600 rows).**

| Measure | Model | Always predict "funded" |
| --- | --- | --- |
| Accuracy | 0.713 | 0.690 |
| Precision | 0.741 | 0.690 |
| Recall | 0.899 | 1.000 |
| F1 | 0.812 | **0.817** |
| ROC-AUC | 0.741 | 0.500 |

Confusion matrix (rows actual, columns predicted): `[[56, 130], [42, 372]]`. The model passes the SRS target of F1 ≥ 0.75, but so does the trivial classifier, so F1 is not evidence of usefulness here. ROC-AUC is the better measure, and even it only reflects the rule that generated the data.

**Algorithm comparison** (`python -m ml.compare`, same split, tuned by 5-fold cross-validation on training data).

| Model | CV log loss | Accuracy | F1 | ROC-AUC | PR-AUC | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| Class prior (baseline) | 0.619 | 0.690 | 0.817 | 0.500 | 0.690 | 0.214 |
| **Logistic regression** | **0.536** | 0.713 | 0.812 | 0.741 | 0.853 | 0.180 |
| Random forest | 0.554 | 0.720 | 0.821 | 0.712 | 0.837 | 0.189 |
| Gradient boosting | 0.548 | 0.705 | 0.811 | 0.719 | 0.836 | 0.186 |

Logistic regression is kept (lowest CV log loss). Its most influential inputs by permutation importance are revenue growth, Trust Score and profit margin. XGBoost was not tried. This ranking is expected, since the synthetic data was generated from a logistic rule. Calibration and sector-held-out results are in `backend/ml/artifacts/evaluation_v1.json`.

**Added in this work.**
- Prediction history. A row is stored only when the inputs or the model version change (`GET /api/businesses/{id}/predictions`).
- "What moved this estimate": the change in probability when one input is replaced by the typical training value. Effects do not add up to the total.
- Model version, data notice and computation date on the analytics page.

**Limitations.** Synthetic training data. The comparison has to be repeated on real data before it means anything about real businesses. A probability is an estimate, not an outcome, and no actual funding outcomes are recorded to check it against.

**Planned real dataset.** SEC Regulation Crowdfunding (Form C) filings joined to later Form D filings; US government data. `ml/sec_download.py` fetches it. It is US data, so it would not describe the Pakistani market directly.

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

## 6. Database and API changes

| Migration | Change |
| --- | --- |
| `0007_ranking` | `business_profiles.tier_score` |
| `0008_jobs` | New job kinds, `worker_heartbeats`, `platform_snapshots` |
| `0009_assistant` | `assistant_conversations`, `assistant_messages` |
| `0010_predictions` | `predictions.input_hash`, `features`, `contributions` |

New or extended endpoints:
- `GET /api/businesses/{id}/predictions`
- `GET /api/businesses/{id}/tier` (extended), `GET /api/rankings`, `GET /api/search?sort=rank`
- `GET|POST /api/assistant/conversations`, `DELETE /api/assistant/conversations/{id}`, `GET|POST .../{id}/messages`, `POST /api/assistant/messages/{id}/retry`
- `GET /api/businesses/me/jobs`, `POST /api/admin/jobs/run/{kind}`, `GET /api/admin/platform-snapshots`

## 7. Test evidence

| Check | Result |
| --- | --- |
| Backend tests (SQLite) | 649 passed, 2 skipped |
| Frontend type check | No errors |
| Frontend lint | 0 errors, 6 warnings |
| Frontend unit tests | 73 of 73 passed |
| Migrations on PostgreSQL 15 | Database at `0010_predictions` |
| Live journey through HTTPS | No failed checks on the last complete run |
| Six new or changed screens in Chromium | No console errors, no HTTP errors, no overflow at 390 px |
| Worker restart | Stopped cleanly, restarted healthy |

The live journey registers a business, an investor and an admin; enters three years of figures; checks prediction, explanations and history; uploads a document processed by OCR in the worker; approves it; checks tier, position, rankings, search and recommendations; asks the assistant two questions; checks access refusals; and runs platform jobs.

**Intermittent fault seen.** Two of the live runs stopped partway while the local model was generating; one of them showed the connection to the local proxy being reset, the other showed no error. The host had about 600 MB of free memory. The cause has not been confirmed.

**Not run.** The Playwright specs in `e2e/` (the installed browser version does not match, and they need seeded demo accounts). CI has not run, because nothing has been committed. The backend suite was not run against PostgreSQL.

Screenshots are in [screenshots/](./screenshots/).

## 8. Remaining blockers

1. **Real training data.** The SEC requires automated downloads to carry a contact address. From `backend/`:
   ```powershell
   $env:SEC_CONTACT_EMAIL="you@example.com"; python -m ml.sec_download
   ```
   The ZIP files can also be saved from a browser into `ml/data/raw/form_c` and `ml/data/raw/form_d`. Then the pipeline, model comparison and evaluation can be built.
2. **Hosted language model.** `.env` has no `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` value.

## 9. Running it

```bash
docker compose -f docker-compose.yml -f docker-compose.free-services.yml up -d --build
```

Put the chat model file in `./models/` first. Open https://localhost. Retrain the funding model with `python -m ml.train` from `backend/`, then rebuild the backend image.
