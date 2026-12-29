# Verification summary

**FAILED: 5 suite(s) and 9 requirement(s) need work**

Run 20261229T125612Z on revision `dc98c33ef5e6b01018f6ee8af0536d7c767f2c23` with uncommitted changes. Command: `python scripts/verify_all.py --browsers chromium,firefox,webkit`.

## Suites

| Suite | Result | Passed | Failed | Skipped | Seconds |
|---|---|---:|---:|---:|---:|
| preflight | passed |  |  |  | 3 |
| collect | passed |  |  |  | 13 |
| backend | failed | 3275 | 1 | 3 | 2518 |
| frontend-unit | passed | 94 | 0 | 0 | 38 |
| typecheck | passed |  |  |  | 26 |
| lint | passed |  |  |  | 34 |
| backend-mongo | passed | 1 | 0 | 0 | 11 |
| backend-real-ocr | passed | 1 | 0 | 0 | 27 |
| migrations-postgres | passed |  |  |  | 4 |
| backend-postgres | failed | 2533 | 1 | 2 | 3634 |
| build | passed |  |  |  | 81 |
| seed-chromium | passed |  |  |  | 95 |
| e2e-chromium | failed | 91 | 2 | 33 | 826 |
| seed-firefox | passed |  |  |  | 102 |
| e2e-firefox | failed | 100 | 2 | 24 | 1468 |
| seed-webkit | passed |  |  |  | 109 |
| e2e-webkit | failed | 87 | 9 | 30 | 1770 |

## Requirements

| Module / group | Required | Already passed | Tests added only | Fixed | Newly implemented | Failed / flaky | Blocked / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|
| M01 Authentication | 5 | 3 | 1 | 0 | 0 | 1 | 0 |
| M02 Business profile | 5 | 0 | 3 | 2 | 0 | 0 | 0 |
| M03 Investor profile | 4 | 1 | 1 | 2 | 0 | 0 | 0 |
| M04 Document verification | 6 | 5 | 0 | 0 | 0 | 1 | 0 |
| M05 Recommendation | 4 | 0 | 4 | 0 | 0 | 0 | 0 |
| M06 Tier ranking | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| M07 Search | 4 | 0 | 0 | 2 | 0 | 2 | 0 |
| M08 Chat | 5 | 2 | 2 | 0 | 0 | 1 | 0 |
| M09 Predictive analytics | 6 | 5 | 1 | 0 | 0 | 0 | 0 |
| M10 Visualisation | 5 | 0 | 3 | 1 | 0 | 1 | 0 |
| M11 Ratings and reviews | 4 | 1 | 1 | 2 | 0 | 0 | 0 |
| M12 Administration | 5 | 1 | 3 | 1 | 0 | 0 | 0 |
| Extensions | 10 | 3 | 2 | 0 | 0 | 1 | 4 |
| Specification sections | 10 | 3 | 1 | 0 | 1 | 2 | 3 |
| **Total** | **78** | **29** | **22** | **10** | **1** | **9** | **7** |

Verified coverage: 62 of 78 applicable requirement IDs (79%). Open, failed and blocked requirements stay in the denominator.

## Not verified

| ID | Status | Rule | Why |
|---|---|---|---|
| M01-FE01 | FAILED | Business and investor register; duplicates refused; admin cannot self-register | 32 passed, 1 failed |
| M04-FE02 | FAILED | Real OCR reads known fields; blank or unreadable never passes | 4 passed, 1 failed |
| M07-FE02 | FAILED | Each filter at its boundary | See DEFECT_LOG D008. |
| M07-FE03 | FAILED | Combined filters and result count; under one second | See DEFECT_LOG D008. Timed against the small seeded data set, not at production scale. |
| M08-FE03 | FAILED | Online delivery within two seconds; reconnect | 5 passed, 1 failed |
| M10-FE04 | FAILED | Compare two to five; duplicates and six refused | 2 passed, 1 failed |
| EXT-03 | FAILED | Manual upload through worker, alert, review, decision | A disabled worker is covered by job tests, not by a browser run. |
| EXT-05 | BLOCKED | SECP, NTN, ATL and return as separate capabilities | No authorised SECP or FBR access: only the manual official-portal path and test doubles are verified. No government site has been queried. |
| EXT-06 | BLOCKED | Authenticity screening and labelled examples | No labelled genuine/forged data; no detector is trained. Manual review is the path. |
| EXT-07 | PENDING DECISION | Ten questions, speed, quality, Stop and Retry | The 3 s first-word target is missed for model replies (60-80 s on this PC). See AI_ASSISTANT_PERFORMANCE.md options. |
| EXT-10 | UNVERIFIED | Builds, migrations, CI, secrets, verified remote | CI runs only for main and pull requests, so it has not run for this branch. |
| S7.2 | FAILED | Uploads reach extraction, review and feedback | 3 passed, 1 failed |
| S7.4 | FAILED | Investor workspace end to end | See DEFECT_LOG D010 and D011. Seeded demo data; no before screenshots of the old landing page. |
| S7.5 | PENDING DECISION | TS-2 weights, gates and cap | Weights, the 15-point cap and re-review of verified businesses need your approval before release. |
| S8-S10 | PENDING DECISION | Assistant benchmark and optimisation | Speed target missed; options await your choice. |
| S13-S17 | BLOCKED | Pakistani data and V3 research | Funding prediction cannot be trained on the available data (no follow-up labels). |

## Fields

| Kind | Discovered | With passing field tests |
|---|---:|---:|
| request | 165 | 162 |
| query | 79 | 0 |
| column | 454 | 0 |

Database columns and URL parameters are inventoried in FIELD_COVERAGE.csv; they are exercised by feature tests but have no per-field boundary tests of their own.

## Evidence

- Requirement by requirement: REQUIREMENTS_MATRIX.csv
- Field by field: FIELD_COVERAGE.csv
- Defects: DEFECT_LOG.md
- Raw logs and JUnit files (not committed): `.verify\20261229T125612Z`
