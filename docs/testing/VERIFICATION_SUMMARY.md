# Verification summary

**Local checks passed • external verification incomplete**

Run 20261228T035222Z on revision `fa2ea4818eeed3ae464d9508db5fca264a7c0b38` with uncommitted changes. Command: `python scripts/verify_all.py --browsers chromium,firefox,webkit`.

## Suites

| Suite | Result | Passed | Failed | Skipped | Seconds |
|---|---|---:|---:|---:|---:|
| preflight | passed |  |  |  | 2 |
| collect | passed |  |  |  | 7 |
| backend | passed | 3086 | 0 | 3 | 2025 |
| frontend-unit | passed | 94 | 0 | 0 | 66 |
| typecheck | passed |  |  |  | 9 |
| lint | passed |  |  |  | 37 |
| backend-mongo | passed | 1 | 0 | 0 | 11 |
| backend-real-ocr | passed | 1 | 0 | 0 | 27 |
| migrations-postgres | passed |  |  |  | 4 |
| backend-postgres | passed | 2365 | 0 | 2 | 1879 |
| build | passed |  |  |  | 44 |
| seed-chromium | passed |  |  |  | 50 |
| e2e-chromium | passed | 95 | 0 | 0 | 281 |
| seed-firefox | passed |  |  |  | 46 |
| e2e-firefox | passed | 95 | 0 | 0 | 418 |
| seed-webkit | passed |  |  |  | 49 |
| e2e-webkit | passed | 95 | 0 | 0 | 483 |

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
| M08 Chat | 5 | 3 | 2 | 0 | 0 | 0 | 0 |
| M09 Predictive analytics | 6 | 5 | 1 | 0 | 0 | 0 | 0 |
| M10 Visualisation | 5 | 0 | 4 | 1 | 0 | 0 | 0 |
| M11 Ratings and reviews | 4 | 1 | 1 | 2 | 0 | 0 | 0 |
| M12 Administration | 5 | 1 | 3 | 1 | 0 | 0 | 0 |
| Extensions | 10 | 4 | 1 | 0 | 0 | 0 | 5 |
| Specification sections | 10 | 4 | 1 | 0 | 0 | 0 | 5 |
| **Total** | **78** | **33** | **23** | **12** | **0** | **0** | **10** |

Verified coverage: 68 of 78 applicable requirement IDs (87%). Open, failed and blocked requirements stay in the denominator.

## Not verified

| ID | Status | Rule | Why |
|---|---|---|---|
| EXT-05 | BLOCKED | SECP, NTN, ATL and return as separate capabilities | No authorised SECP or FBR access: only the manual official-portal path and test doubles are verified. No government site has been queried. |
| EXT-06 | BLOCKED | Authenticity screening and labelled examples | No labelled genuine/forged data; no detector is trained. Manual review is the path. |
| EXT-07 | PENDING DECISION | Ten questions, speed, quality, Stop and Retry | The 3 s first-word target is missed for model replies (60-80 s on this PC). See AI_ASSISTANT_PERFORMANCE.md options. |
| EXT-09 | UNVERIFIED | Pakistani research: manifests, partitions, exclusion | Exclusion and combined output are tested; the full local data snapshot was not reconciled in this audit. |
| EXT-10 | UNVERIFIED | Builds, migrations, CI, secrets, verified remote | CI runs only for main and pull requests, so it has not run for this branch. |
| S7.4 | UNVERIFIED | Investor workspace end to end | Feed filters and scroll are not restored on Back; the single seven-step demonstration was not run. |
| S7.5 | PENDING DECISION | TS-2 weights, gates and cap | Weights, the 15-point cap and re-review of verified businesses need your approval before release. |
| S7.7 | UNVERIFIED | Appeals, second reviewer and re-evaluation jobs under TS-2 | Not implemented for TS-2: appeals, second reviewer, background re-evaluation jobs. |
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
- Raw logs and JUnit files (not committed): `.verify\20261228T035222Z`
