# Venture Bridge: dual-model prediction and comparison

## 1. Why two models

v1 is the model in production. v2 is an experiment trained on real filings, kept beside it so the two can be studied without changing what users rely on. Both run on the same business; v1 is always the primary result.

## 2. The models

| | v1 (production) | v2 (experimental) |
| --- | --- | --- |
| Files | `backend/ml/artifacts/funding_model_v1.joblib`, `.metrics.json` | `backend/ml/artifacts/funding_model_v2.joblib`, `.metrics.json` |
| Algorithm | Logistic regression | Gradient boosting |
| Data | 3,000 synthetic records (`ml/synthetic.py`) | 7,615 US Regulation Crowdfunding companies joined to later Form D notices (`ml/sec_dataset.py`) |
| Predicts | Funded within 12 months | Files a new Form D 61 to 730 days after the first Form C |
| Threshold | 0.5 | 0.126 |
| Held-out test | ROC-AUC 0.741, F1 0.812 (synthetic; always answering yes scores F1 0.817) | ROC-AUC 0.790, F1 0.276 (later filings) |
| Preprocessing | Standard scaling, one-hot sector and stage | Clipping to 1st and 99th percentile, median imputation with missing flags, scaling |
| Calibration | Not assessed against real outcomes | Measured by fifths on US test data; not on Pakistani businesses |

v1's F1 is no better than answering yes every time, and its data is invented. Neither model's figures show how it performs on Pakistani businesses.

## 3. Compatibility assessment

**Decision: incompatible for a combined or compared prediction.**

- **Target.** "Receives funding" and "files a new US private-offering notice" are different events. A company can be funded without filing Form D, and Pakistani companies do not file it at all.
- **Horizon.** 365 days against 730.
- **Labels.** v1's positive label comes from a hand-written rule with noise; v2's from a filing record.
- **Probabilities.** Different events, so the numbers are not on a common scale. No difference or average is shown.

### Features

| Feature | v1 | v2 | Note |
| --- | --- | --- | --- |
| Revenue growth | yes | yes | Same idea; v1 replaces unknown with 0, v2 leaves it unknown |
| Profit margin | yes | yes | Same replacement difference; in training v2 used net income over revenue |
| Company age | yes | yes | Whole years here; fractional years in v2 training |
| Trust Score, average rating, investor ticket fit, sector, stage | yes | | Platform-only; no SEC equivalent |
| Revenue size, amount sought | | yes | Converted from PKR at `USD_PKR` (default 280), an assumption |
| Cash runway | | yes | Needs cash and monthly expenses, collected for startups |
| Earlier funding | | yes | Recorded prior funding here; an earlier Form D in training, so only an approximation |

v1 reads the stored Trust Score as an input, as it did before. Nothing flows the other way.

## 4. How it works

`backend/app/analytics/dual.py`:

1. Derive figures from the financial records (`service.figures`, shared with the analytics page).
2. Build each model's own inputs (`profile_features`, `sec_model_features`).
3. Run each model separately, with its own error handling and a `MODEL_TIMEOUT_SECONDS` limit (default 10).
4. Compare using each model's declared target (`ModelSpec`).
5. Store the assessment if it differs from the last one.

v2 is not run when revenue, amount sought or any record of prior funding is missing (enter 0 if there was none). Other gaps are handled by v2's own trained imputer and listed on screen.

## 5. Comparison and final assessment rules

| Situation | Final status | Shown |
| --- | --- | --- |
| Targets differ (the current pair) | `not_comparable` | Both results separately; v1 primary |
| Same target, same class | `agreement` | v1 primary, v2 as supporting evidence |
| Same target, different class | `disagreement` | v1 primary, both shown; not a fraud signal |
| v2 missing inputs or failed | `experimental_unavailable` | v1 result and the reason |
| v1 failed | `primary_unavailable` | HTTP 503, logged; v2 is not substituted |
| No financial records | `insufficient_data` | Neither model runs; nothing stored |

With v1 and v2 as they are, **agreement and disagreement never appear**. Those paths are exercised by tests with stand-in model definitions, ready for a future model that shares v1's target.

No confidence score is produced. ROC-AUC and F1 are labelled as test results for the whole model.

### Why there is no averaging

The mean of two probabilities of different events is not the probability of anything.

## 6. Screens

- **Business:** "Dual-model prediction" on Predictive Analytics: final assessment, one card per model, compatibility reasons and history.
- **Admin:** "Prediction Models": definitions, test figures, file integrity, the comparison log with failures, and each comparison in detail.

## 7. Database and API

Migration `0012_model_comparisons` adds the table `model_comparisons`. It changes no existing table. Each row holds both inputs and outputs, versions, compatibility, agreement, final status and time. It is deleted with its business.

| Endpoint | Access |
| --- | --- |
| `GET /api/businesses/{id}/analytics` (unchanged; primary prediction) | As before |
| `GET /api/businesses/{id}/assessment` | Owner, admin |
| `GET /api/businesses/{id}/assessments` | Owner, admin |
| `GET /api/admin/models` | Admin |
| `GET /api/admin/model-comparisons?status=` | Admin |

There is no separate "experimental only" endpoint: v2 is returned inside the assessment. A separate model registry table was not added; definitions are in `dual.SPECS` and figures in the metrics files.

## 8. Errors

A v2 load, inference or timeout failure leaves v1 working. A v1 failure returns an error. Users see a plain message; the exception type is in the admin log and the detail in the server log. A history write failure does not block the result. A timed-out inference thread cannot be killed and finishes in the background.

## 9. Trust Score

The formula, the registration-certificate logic and the supporting-document badge hold are unchanged. The assessment does not write to the business profile.

## 10. Future ensemble (not built)

`compare` returns `combined_probability: null`. Before that changes, both models need one clearly defined target, compatible features, calibrated probabilities and a representative labelled Pakistani data set.

- **Weighted:** `P = w1·P1 + w2·P2`, `w1 + w2 = 1`, with weights fitted on validation data, never chosen by hand.
- **Stacking:** a meta-model trained on out-of-fold predictions, tested on separate data.

Either is promoted only if it beats v1 on an independent test set, is calibrated, is documented and is approved.

## 11. Limitations

- v1 rests on synthetic data; v2 on US data and is weak at finding positives.
- The two cannot be compared, so the second opinion is context, not confirmation.
- The PKR conversion rate is fixed, not live.
- History records a change in inputs or outcome, not every page view.

## 12. Test results

