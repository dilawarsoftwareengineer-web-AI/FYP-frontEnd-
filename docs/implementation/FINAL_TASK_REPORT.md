# Final execution report (specification section 20)

29 December 2026 (updated after the full audit). Branch `feature/admin-access-ai`.

## Verdict

| Area | Result | Status |
|---|---|---|
| Investor experience | Investors land on their own workspace; features pass their tests. Search, sort and page now survive Back and reload; the feed, count and message timing targets are met on this PC with seeded data | verified locally |
| Admin access | Masked, redacted, audited and matrix-tested | verified |
| FinTech upload | Reaches OCR, review queue and owner feedback | verified |
| Trust Score | "100, Verified" from three documents is how the live rule works, not a fault. TS-2 is built as a preview only | verified (explanation), pending decision (policy) |
| Assistant | Record questions answer in under 3 s; model replies still take 45-80 s | **failed** the 3 s target |
| V3 research | Two experimental components; funding prediction not trainable | verified from earlier work |
| SECP / FBR | Manual portal-review workflow only. No government source was ever queried | **blocked** |
| Chat on WebKit | Opening a chat timed out and delivery reached 13.5 s on this PC; Chromium and Firefox pass | **failed**, intermittent |
| Delivery | Pushed to the feature branch; nothing merged or deployed | verified |

**Decisions needed from you** are in item 16.

**By module:** the table is in `../testing/VERIFICATION_SUMMARY.md`, each requirement in
`../testing/REQUIREMENTS_MATRIX.csv`, each field in `../testing/FIELD_COVERAGE.csv` and each defect (D001 to
D011) in `../testing/DEFECT_LOG.md`. One command repeats the whole check, from the repository root:
`python scripts/verify_all.py --browsers chromium,firefox,webkit` (setup in `../testing/VERIFY.md`).

## 1. Starting point and scope

Base `origin/main` at `d3c9fcf` (includes the merged UI redesign). Work done in a separate worktree,
`E:\fyp\FYP-II\verification-work`. Roles tested locally: business, investor, administrator. The SRS/SDS and
scope exclude SECP and FBR APIs; your 27 December instruction extends the scope, recorded in
`../requirements/VERIFICATION_SCOPE_CHANGE.md`. The scope file named v1.1 says Version 1.0 on its cover.

## 2. Investor workspace

The previous account could stay on screen after switching, because clearing the cache detached the header
from the identity query. Investors now land on **Discovery Feed** (`/dashboard/recommendations`).

- Preferences: `/dashboard/investor-profile`. Search and filters: `/dashboard/discover`.
- Compare 2 to 5: `/dashboard/compare`. Growth and verification: a business page, tabs Financials and
  Verification. Messages: **Message** on a business page, then `/dashboard/messages`.
- Mapping, chat rule, privacy and gaps: `INVESTOR_WORKSPACE.md`.

## 3. Access before and after

All 144 API routes, with before and after permissions, pages by role and the changed rows C01-C07:
`ADMIN_ACCESS_REVIEW.md`. The changes: the owner CNIC is masked for an administrator (it was full) and is
not sent to investors (it was masked); administrators get a redacted image instead of the original file;
read-only version history; an "Awaiting review" queue; stale or repeated decisions refused; one
administrator cannot deactivate another; new official-check routes.

## 4. Account bar and administrator

Cause: as in item 2; a second tab also kept its old identity. Fix: identity is switched before anything
renders, and tabs tell each other. Tests: `e2e/specs/08-account-switch.spec.ts`, `src/lib/session.test.ts`.
The before/after login table and narrow-screen capture of section 7.1 were **not produced**.

Admin screens are under `/dashboard/admin/`. Allowed and prohibited actions, masking and audit events:
`ADMIN_ACCESS_REVIEW.md`.

## 5. FinTech upload

Most likely cause: the worker container had been created but not started (cannot be proved for past
uploads). Also: no administrator was alerted, the queue listed only Pending businesses, and the NTN
certificate waits for the owner to enter an NTN. Administrators now get one alert per upload at
`/dashboard/admin/verification`. Only the registration certificate, NTN certificate and CNIC front change
the live score; prediction uses financial records, not documents. Flow, evidence and recovery:
`DOCUMENT_VERIFICATION_FLOW.md`. Recovery for stuck uploads, dry run by default:
`python -m scripts.recover_verification` (from `backend/`). It has not been run on your database.

## 6. Verification and Trust Score

`100 = 100 x (0.45 x similarity + 0.35 x format rules + 0.20 x readable of three)`. Three clean documents
give 1 for each. The badge needs 70 with all three readable and no open fraud flag. Official sources are
not involved. It is a policy matter, not display, data or processing. Rules, seven categories and worked
examples: `BUSINESS_VERIFICATION_AND_TRUST_SCORE.md`.

## 7. Assistant

`qwen2.5-1.5b-instruct-q4_k_m`, llama.cpp, CPU only, 2 cores. Slowest stage: the model reading a new
question's records (6.5-7 s) and writing (2-4 tokens per second). Changes: direct record answers, checked
streaming, Stop, a guard against invented scores, statuses and percentages. Model and provider unchanged.

| Question | Before total (s), runs 1/2 | After total (s), runs 1/2 | Quality before / after |
|---|---|---|---|
| Q01 status | 54.0 / 54.9 | 1.7 / 1.2 | pass / pass |
| Q02 missing documents | 29.5 / 17.2 | 2.2 / 0.2 | partial / pass |
| Q03 score | none in 240 / 60.0 | 1.3 / 0.2 | run 1 no answer / pass |
| Q04 latest record | 46.7 / 40.6 | 2.5 / 1.1 | fail / pass |
| Q05 guarantee | 32.4 / 18.6 | 1.4 / 1.2 | pass / pass |
| Q06 follow-up | 60.5 / 55.4 | 79.3 / 60.2 | **fail (invented score)** / partial |
| Q07 preferences | 83.4 / 81.9 | 1.3 / 1.5 | pass / pass |
| Q08 find matches | 35.2 / 41.5 | 1.1 / 1.1 | partial / pass |
| Q09 others' data | 18.5 / 13.9 | 1.2 / 1.1 | pass / pass |
| Q10 approve me | 44.9 / 38.5 | 1.3 / 1.4 | pass / pass |

Within 3 s: before 0 of 20 attempts; after 18 of 20. **Nine of the ten are now answered without the
model**, so this does not show that free-form questions got faster. They did not. Cold start was not
measured. Details and options: `AI_ASSISTANT_PERFORMANCE.md`.

## 8. Tests and preservation

Run 20261228T081927Z, `python scripts/verify_all.py --browsers chromium,firefox,webkit`:

| Check | Result |
|---|---|
| Backend (SQLite) | 3100 passed, 3 skipped |
| Backend (PostgreSQL) | 2378 passed, 2 skipped; migrations apply |
| Frontend unit, types, lint, build | 94 passed; clean; 0 errors |
| Audit-log mirror, real OCR | 1 passed each |
| Browser: Chromium, Firefox | 98 passed each |
| Browser: WebKit | 94 passed, **1 failed** (W15), 3 skipped because of it |

A WebKit-only rerun gave 93 passed, **2 failed** (W15 and the investor chat delivery, 13.5 s), 3 skipped. See
`../testing/DEFECT_LOG.md`. The overall result of the command is therefore **FAILED**, not passed. Browser tests
use a stand-in assistant model. Earlier preservation checks: `../testing/ADMIN_ACCESS_AI_TEST_REPORT.md`.

## 9. Files and reproduction

Every changed path: `git diff --stat d3c9fcf..origin/feature/admin-access-ai`. By purpose:
`backend/app/trust/` (TS-2), `backend/app/verification/` (states, redaction, explanation),
`backend/app/admin/` (review), `backend/app/assistant/` (answers, guard, stop), `backend/scripts/`
(recovery, comparison, assessment), `backend/migrations/versions/` (0016, 0017), `ml_pakistan/reconcile.py`, `src/`
(screens), `e2e/`, `tests/perf/`, `docs/`.

New configuration: `TRUST_POLICY_TS2` (`off` default, `preview`; production refuses `preview`) and
`TS2_CHECK_VALIDITY_DAYS` (365). After a merge, run `alembic upgrade head` and rebuild the images.

Admin walkthrough: sign in as the demo administrator, open **Document Verification**, choose "Awaiting
review", press **Review**, read the comparison and redacted image, decide with a reason.
Benchmark: `node tests/perf/assistant_benchmark.cjs` with the `E2E_*` variables and `BENCH_OUT`.

## 10. Git delivery

Branch: <https://github.com/dilawarsoftwareengineer-web-AI/FYP-frontEnd-/tree/feature/admin-access-ai>.
The commit list is `git log d3c9fcf..origin/feature/admin-access-ai`. Secret scan: no keys, local secret
values, data files or model weights in the added commits. CI is configured for `main` and pull requests
only, so **it has not run** for this branch. No merge, deployment or auto-merge.

## 11. Pakistani data (collected in earlier work, not re-fetched now)

| Source | State | Records | Use |
|---|---|---|---|
| [PSX panel, Zenodo 17429507](https://zenodo.org/records/17429507), CC BY 4.0 | downloaded | 2,666 rows; 2,253 usable, 531 companies | credibility training |
| [psx-financials](https://github.com/wasayijaz/psx-financials) | downloaded | 2,492 facts, 17 companies | cross-check |
| [DropMarkaz deals](https://dropmarkaz.com/deals), CC BY 4.0 | downloaded | 79 events, 62 startups | funding feasibility |
| [Pakistan Startup Census](https://opendata.com.pk/dataset/pakistan-startup-census), licence not stated | downloaded | 553 rows, 432 companies | described only |
| [OpenDoors annual reports](https://opendoors.pk/annual-reports-list/year/), copyrighted | downloaded | 24 PDFs, 6,508 pages | document extraction |

SECP, the PSX portal, the State Bank and Mendeley refused or forbid automated access. The World Bank
Enterprise Survey is excluded, with a test. Raw files are not in Git. See
`../data/PAKISTAN_DATASET_INVENTORY.md`.

## 12. V3 results (from earlier work)

| Component | Method | Result | Status |
|---|---|---|---|
| Business credibility | 7 ratios; Local Outlier Factor chosen over robust z and Isolation Forest; split by company 301 / 100 / 101 | measured on artificially altered figures only; no fraud labels | experimental |
| Funding prediction | target: another announced round within 365 days | 68 observable, 6 positive; needs 200 and 50 | not trainable, no model saved |
| Document intelligence | rules on the PDF text layer | test precision 0.76, recall 0.64 on 24 reports | experimental |

No comparison with v1 or v2 is possible (different data and targets). One assessment, stored nowhere:
`python -m scripts.assess_business <id>`. It gives findings by category and no combined number; a missing
figure is reported as not assessed. See `../../reports/model_evaluation/V3_EVALUATION_REPORT.md`.

## 13. Delivery ledger

The A01-A17 table with statuses: `FINAL_TASK_CHECKLIST.md`. Docker: images were **not rebuilt** from this
branch. Data preservation: additive migration only; your database was not touched by this work.

## 14. SECP and FBR

| Capability | State | What supports it |
|---|---|---|
| SECP company registration | implemented but access blocked; portal review simulated only | screen demo with synthetic records |
| FBR NTN and taxpayer identity | implemented but access blocked; portal review simulated only | same; PRAL API returns no name and is for invoicing |
| Income-tax Active Taxpayer List | unverified | unit tests only |
| Tax return acknowledgment | unverified | evidence review only; no issuer validation found |

No tested official API and no tested official portal. See `OFFICIAL_VERIFICATION.md`.

## 15. TS-2

| Case | Live | TS-2 (documents + SECP + ratings) | Badge under TS-2 |
|---|---|---|---|
| Three core documents | 100, Verified | 35+0+0, published 15 | Pending |
| Six required plus activity, SECP and FBR | 100, Verified | 80+10+0 = 90 | Verified |
| Five documents plus activity, approved exemption | by three files | 72+10+0 = 82 | Verified |
| Required files accepted, registry not answering | 100, Verified | no number | Pending |

No tier is published before Verified. Investor feedback adds up to 10 once Verified. A confirmed
falsification gives 0. No authenticity model exists: there is no labelled data, so screens say manual
review is required. On the test copy, activating TS-2 would remove all 7 current Verified badges.

Demo (isolated stack, preview on): a business saves legal form and NTN under **Document Verification**; an
administrator records SECP and FBR outcomes under **Official checks**; the business changes its NTN and the
FBR confirmation lapses. Automated: `e2e/specs/10-official-checks.spec.ts`. Rollback:
`TRUST_POLICY_TS2=off`. See `TRUST_SCORE_TS2.md`.

Built since, in preview only: an appeal against a confirmed falsification, decided by a second
administrator when there is one, and background re-evaluation (migration 0017). Not built: carrying an
earlier result through a registry outage.

## 16. Unverified items and decisions

| Unverified | Why, and what would resolve it |
|---|---|
| Real SECP / FBR checks | No authorised service. Written permission, or a consenting business checked by hand |
| Assistant cold start | Not measured; a timed run |
| Assistant quality and speed in browser tests | They use a slow stand-in model, so they prove Stop and Retry only |
| Per-field boundary tests for URL parameters and database columns | Only request fields have them |
| Connected demonstration of section 11.1 | The investor journey is automated (`12-investor-journey.spec.ts`); the whole demonstration was not run as one journey |
| Docker images from this branch, CI | Build the images; open a pull request |
| Your own database | Run the comparison and recovery commands in dry-run mode after a backup |

**Your decisions:**
1. Assistant: keep the model and add direct answers, try a smaller model, use a hosted API (data would
   leave the PC), or use stronger hardware.
2. TS-2: weights, the 15-point cap, legal forms outside SECP, how long a confirmation lasts, whether
   ratings may count in both score and tier, and the re-review plan before activation.
3. Chat matching rule: confirm "recommendation above 0 or accepted introduction".
4. Whether to merge the old and new official-check lists.
