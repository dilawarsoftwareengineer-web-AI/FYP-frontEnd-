# Verification summary

**FAILED: 1 suite(s) and 1 requirement(s) need work**

Run 20261228T081927Z on revision `1593a1e851c35e6855acac9dc602d4bb51272e0a` with uncommitted changes. Command: `python scripts/verify_all.py --browsers chromium,firefox,webkit`.

## Suites

| Suite | Result | Passed | Failed | Skipped | Seconds |
|---|---|---:|---:|---:|---:|
| preflight | passed |  |  |  | 5 |
| collect | passed |  |  |  | 19 |
| backend | passed | 3100 | 0 | 3 | 56749 |
| frontend-unit | passed | 94 | 0 | 0 | 70 |
| typecheck | passed |  |  |  | 19 |
| lint | passed |  |  |  | 78 |
| backend-mongo | passed | 1 | 0 | 0 | 21 |
| backend-real-ocr | passed | 1 | 0 | 0 | 113 |
| migrations-postgres | passed |  |  |  | 11 |
| backend-postgres | passed | 2378 | 0 | 2 | 2653 |
| build | passed |  |  |  | 40 |
| seed-chromium | passed |  |  |  | 61 |
| e2e-chromium | passed | 98 | 0 | 0 | 285 |
| seed-firefox | passed |  |  |  | 43 |
| e2e-firefox | passed | 98 | 0 | 0 | 424 |
| seed-webkit | passed |  |  |  | 45 |
| e2e-webkit | failed | 94 | 1 | 3 | 520 |

## Requirements

| Module / group | Required | Already passed | Tests added only | Fixed | Newly implemented | Failed / flaky | Blocked / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|
| M01 Authentication | 5 | 3 | 2 | 0 | 0 | 0 | 0 |
| M02 Business profile | 5 | 0 | 3 | 2 | 0 | 0 | 0 |
| M03 Investor profile | 4 | 1 | 1 | 2 | 0 | 0 | 0 |
| M04 Document verification | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| M05 Recommendation | 4 | 0 | 4 | 0 | 0 | 0 | 0 |
| M06 Tier ranking | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| M07 Search | 4 | 0 | 0 | 4 | 0 | 0 | 0 |
| M08 Chat | 5 | 2 | 2 | 0 | 0 | 1 | 0 |
| M09 Predictive analytics | 6 | 5 | 1 | 0 | 0 | 0 | 0 |
| M10 Visualisation | 5 | 0 | 4 | 1 | 0 | 0 | 0 |
| M11 Ratings and reviews | 4 | 1 | 1 | 2 | 0 | 0 | 0 |
| M12 Administration | 5 | 1 | 3 | 1 | 0 | 0 | 0 |
| Extensions | 10 | 4 | 2 | 0 | 0 | 0 | 4 |
| Specification sections | 10 | 4 | 1 | 1 | 1 | 0 | 3 |
| **Total** | **78** | **32** | **24** | **13** | **1** | **1** | **7** |

Verified coverage: 70 of 78 applicable requirement IDs (89%). Open, failed and blocked requirements stay in the denominator.

## Not verified

| ID | Status | Rule | Why |
|---|---|---|---|
| M08-FE03 | FAILED | Online delivery within two seconds; reconnect | 5 passed, 1 failed |
| EXT-05 | BLOCKED | SECP, NTN, ATL and return as separate capabilities | No authorised SECP or FBR access: only the manual official-portal path and test doubles are verified. No government site has been queried. |
| EXT-06 | BLOCKED | Authenticity screening and labelled examples | No labelled genuine/forged data; no detector is trained. Manual review is the path. |
| EXT-07 | PENDING DECISION | Ten questions, speed, quality, Stop and Retry | The 3 s first-word target is missed for model replies (60-80 s on this PC). See AI_ASSISTANT_PERFORMANCE.md options. |
| EXT-10 | UNVERIFIED | Builds, migrations, CI, secrets, verified remote | CI runs only for main and pull requests, so it has not run for this branch. |
| S7.5 | PENDING DECISION | TS-2 weights, gates and cap | Weights, the 15-point cap and re-review of verified businesses need your approval before release. |
| S8-S10 | PENDING DECISION | Assistant benchmark and optimisation | Speed target missed; options await your choice. |
| S13-S17 | BLOCKED | Pakistani data and V3 research | Funding prediction cannot be trained on the available data (no follow-up labels). |

## Fields

| Kind | Discovered | With passing field tests |
|---|---:|---:|
| request | 157 | 157 |
| query | 76 | 0 |
| column | 437 | 0 |

Database columns and URL parameters are inventoried in FIELD_COVERAGE.csv; they are exercised by feature tests but have no per-field boundary tests of their own.

## Evidence

- Requirement by requirement: REQUIREMENTS_MATRIX.csv
- Field by field: FIELD_COVERAGE.csv
- Defects: DEFECT_LOG.md
- Raw logs and JUnit files (not committed): `.verify\20261228T081927Z`
