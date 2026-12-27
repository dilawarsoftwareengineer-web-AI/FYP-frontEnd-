# Unified business assessment (V3)

Three dimensions are reported side by side, then one category. There is no combined score and no weighting, because nothing exists to validate one. Trust Score, Health Score, tier and the v1/v2 results stay separate and unchanged.

| Dimension | Content |
| --- | --- |
| A. Business credibility | Ratio anomaly check, arithmetic rules, statement against declared figures |
| B. Funding potential | "Not trainable"; never a probability |
| C. Document reliability | Which figures were read, their pages and confidence |
| D. Overall | Category, confidence, strengths, risks, missing information, explanation |

## Category rules, first match wins
| Category | When |
| --- | --- |
| Unable to assess | No declared financial records and no readable statement |
| Elevated risk indicators | An open data alert, a flagged or rejected platform document, or the statement clearly contradicting declared revenue (more than 10%) |
| Insufficient evidence | No readable statement and not Verified |
| Strong evidence | Verified, revenue matches, nothing to check, ratios typical, business name found in the document |
| Promising but requires verification | Everything else |

A low-confidence reading, or a document without the business name, never counts against a business: it becomes "to check". "Elevated risk" means a person should look; it is not a finding of fraud. **Confidence** is "medium" at most (verified documents plus clearly read revenue and assets), otherwise "low".

## API
Owner or administrator only; investors and anonymous users are refused. Changing requests need the CSRF header like the rest of the API.

| Method and path | Purpose |
| --- | --- |
| `GET /api/businesses/{id}/v3-assessment` | Current assessment; reuses the last figures read |
| `POST /api/businesses/{id}/v3-assessment` | Multipart `file` (PDF) and `fiscal_year`; reads it and reassesses |
| `GET /api/businesses/{id}/v3-assessments` | History, newest first |

Errors: 400 empty file or bad year, 413 too large, 415 not a PDF, 422 unreadable PDF, 429 too many uploads. A scan returns 200 with status `no_text_layer`. A missing model file returns 200 with `model_unavailable` in that dimension. A history row is added only when the outcome or the statement changes.

The business screen is **Analytics → Business assessment (V3, experimental)**.

## Command line

From `backend/`: `python -m scripts.assess_business <business id> [--statement report.pdf --year 2024]`.
Prints the same assessment as the API and stores nothing. Tested in `test_v3_assessment.py`.
