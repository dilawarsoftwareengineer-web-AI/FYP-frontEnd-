# Existing model preservation report

Verified 2026-12-27.

## Artifacts

| File in `backend/ml/artifacts/` | SHA-256 before V3 (first 16) | After |
| --- | --- | --- |
| `funding_model_v1.joblib` | `0e367739abe4c001` | identical |
| `funding_model_v2.joblib` | `aedc3ef27b336ac4` | identical |

The full values are pinned in `backend/app/analytics/dual.py` and checked by the tests. Their metrics, comparison and evaluation files are also unchanged. V1 was not retrained and V2's preprocessing and configuration were not edited.

## What V3 added to the application
- New package `backend/app/assessment/`, one new table (migration `0013_v3_assessments`), three routes, one screen section.
- Edited existing files, additively: `app/main.py` (load the module), `app/database/models.py` (the table), the authorisation test, `types.ts`, `endpoints.ts`, the analytics page and `.dockerignore`.
- V3 imports nothing from the v1/v2 prediction code except the shared "may this user see this business" check.

## Behaviour
v1 remains the primary result and v2 the experimental one. They predict different events, so the comparison stays **Not comparable**; no score difference or agreement is shown.

## Regression checks
REGRESSION_PLACEHOLDER
