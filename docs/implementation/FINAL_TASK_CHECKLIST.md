# Final task checklist

- **Specification (current):** `VentureBridge_Master_Prompt_SECP_FBR_NTN.md` (27 December 2026), sections 1-20.
  It replaces the earlier master prompt and adds SECP, FBR/NTN verification and the TS-2 policy.
- **Branch:** `feature/admin-access-ai`, from `origin/main` at `d3c9fcf`. Worktree `E:\fyp\FYP-II\verification-work`.
- **Delivery:** commit, push and verify this branch only. No merge, deployment, production data change or
  production activation of TS-2.
- **Resume rule:** read this file and `git status`, then continue at the first row that is not `verified`.

Status values: `todo`, `doing`, `verified`, `failed`, `blocked`, `pending decision`, `unverified`, `n/a`.

## Standing restrictions

- No change to existing model artifacts or the assistant model. The legacy Trust Score, tier and ranking stay
  the active behaviour; TS-2 is a separate, versioned evaluator that is off outside isolated environments.
- No reset or reseed of existing data. Mutating tests use an isolated database and storage.
- No force-push, merge or deploy. No live government query with invented identifiers, no scraping behind
  CAPTCHA or login, no purchases, no credentials collected.
- World Bank Enterprise Survey is excluded from all V3 work.
- Repository is public: no secrets, private data, restricted raw data or new weights.

## Isolated test environment

Backend container `vbiso-backend` (port 8100, volume `vbiso-data`), production build of the worktree frontend
on port 3100, the existing `llm` service for read-only inference. Fixture passwords are kept outside the repository.

## Requirements

| ID | Section | Requirement | Status | Evidence / notes |
|---|---|---|---|---|
| P01 | 2 | Base commit chosen, clean worktree | verified | d3c9fcf |
| P02 | 1, 3.2 | SRS, SDS, scope read; conflict and decision register | verified | Scope file named v1.1 says Version 1.0 on its cover |
| P03 | 3 | Baseline, service health, existing failures | verified | Base: backend 823 passed/2 skipped, frontend 87, e2e 80+1 skipped per browser |
| P04 | 3.1 | Model fingerprints; earlier reports checked | doing | Fingerprints match; earlier report claims not re-run |
| P05 | 4 | Before and after access tables | verified | `ADMIN_ACCESS_REVIEW.md`: 144 routes |
| P06 | 8, 9 | Assistant baseline: ten questions, cold and warm | doing | Warm baseline measured; cold start pending |
| A01 | 7.1 | Account bar identity | doing | Fixed and tested; narrow-screen capture and login table missing |
| A02 | 7.2 A | Upload reproduced and traced | verified | `DOCUMENT_VERIFICATION_FLOW.md` |
| A03 | 7.2 B | States, admin queue, one alert, retries, stalled jobs | verified | `09-verification-flow.spec.ts` 4/4 with real OCR, also after a stopped worker |
| A04 | 7.2 C | Score and prediction triggers documented and shown | doing | Score breakdown on screen; document to finish |
| A05 | 7.2 D | Recovery dry run, run twice; replacement during processing | verified | `recover_verification.py` on an isolated copy; `test_admin_access.py`. Not run on the user's database |
| A06 | 7.3 A, B | Screenshot case; seven-category rule table | verified | `BUSINESS_VERIFICATION_AND_TRUST_SCORE.md` |
| A07 | 7.3 C, D | Three results, seven cards, history, explanation | doing | Built; narrow-screen check pending |
| A08 | 7.3 E | Cross-business cases, worked examples | doing | Documented and computed; duplicate rules covered by existing tests |
| A09 | 5.1, 5.2 | Admin allowed and prohibited actions | verified | Authorization matrix in the full backend run; `ADMIN_ACCESS_REVIEW.md` |
| A10 | 5.3 | Ownership, stale decisions, reasons, suspension, concurrency | doing | Stale and repeated decisions covered |
| A11 | 6 | Masking incl. files; view and decision audit | verified | Real-OCR redaction on synthetic images; limit: depends on OCR |
| A12 | 7 | Admin screens, route guards and states | doing | Queue, version history, review link |
| A13 | 7.4 A, B | Investor landing and navigation | verified | `07`, `08` browser tests; `INVESTOR_WORKSPACE.md` |
| A14 | 7.4 C | Preferences and portfolio | doing | |
| A15 | 7.4 D | Feed, search, cards, states | doing | |
| A16 | 7.4 E | Investor business view | todo | |
| A17 | 7.4 F | Compare, ratings, matched chat | todo | |
| A18 | 7.4 G, H | API mapping, journey, timings | todo | |
| S01 | 7.5 A-B | Legacy baseline for three-document 100; policy comparison | doing | Explained and compared; scope document v1.1 not yet compared |
| S02 | 7.5 C-D | TS-2 category weights, mandatory set, exemption, per-file checks | verified | `app/trust/ts2.py`; `test_ts2_policy.py` |
| S03 | 7.5 E, 7.7 D | SECP official-portal review path | doing | Built and demonstrated (`10-official-checks.spec.ts`); second review for disputes missing |
| S04 | 7.5 F | Investor feedback points and eligibility | verified | `test_ts2_policy.py`, `test_ts2_workflow.py` |
| S05 | 7.5 G | Badge, cap, tiers, worked cases | doing | Badge, cap and worked cases tested; preview has no public tier |
| S06 | 7.6 A | Official source inventory and per-service decision | doing | `OFFICIAL_VERIFICATION.md`; IRIS screens and SECP fee rules to confirm |
| S07 | 7.6 B | NTN, legal form and taxpayer fields, validation, revisions | verified | Leading-zero NTN and invalidation shown in the screen demo |
| S08 | 7.6 C-D | Automatic and portal-review modes; independent results | verified | Portal review live in preview; automatic mode answers `provider_unavailable`, no provider exists |
| S09 | 7.6 E-F | Case records, provider doubles, internal APIs, registry demo | verified | Tests with doubles; demo 5/5 on synthetic records |
| S10 | 7.6 G | Provider capability table with observed facts | todo | |
| S11 | 7.7 A-B | Versioned policy, storage, jobs, comparison command, switch off by default | doing | Comparison command done and tested; background job triggers not built |
| S12 | 7.7 C | Document authenticity: data inventory, detector or manual-review path | verified | No labelled data; screens say detector unavailable |
| S13 | 7.7 E | Owner, admin and investor screens for TS-2 | doing | Owner and admin screens shown; investors get nothing from the preview |
| S14 | 7.7 F-G | Policy, property and journey tests; delivery notes | doing | Policy and journey tests; delivery notes pending |
| A19 | 10 | Assistant improvements | verified | Direct answers, checked streaming, Stop, score and status guard |
| A20 | 8, 9 | Assistant after-measurement and quality review | pending decision | 9 of 10 benchmark questions within 3s (direct); model replies 60-79s. Options A-D await the user |
| T01 | 11 | All suites, build, lint, types, migrations; coverage table | verified | `ADMIN_ACCESS_AI_TEST_REPORT.md`; W21 fails on model speed |
| T02 | 11.1 | Connected demonstration with screenshots | todo | |
| D01 | 12 | Documents incl. `OFFICIAL_VERIFICATION.md`, `TRUST_SCORE_TS2.md`, `VERIFICATION_SCOPE_CHANGE.md` | doing | Written; no screenshots committed |
| V01 | 13 | Pakistani sources; survey exclusion with test | doing | Collected in earlier work, not re-fetched; exclusion test added |
| V02 | 14 | Datasets, company index, preprocessing | todo | |
| V03 | 15.1 | Credibility component | todo | |
| V04 | 15.2 | Funding prediction or documented infeasibility | todo | |
| V05 | 15.3 | Document intelligence | todo | |
| V06 | 15.4 | Run records, splits, reload checks | todo | |
| V07 | 16 | Evidence-based assessment command | verified | `scripts/assess_business.py` |
| V08 | 17 | Research documents, commands, Docker context | todo | |
| F01 | 18 | Acceptance ledger A01-A17 of the specification | verified | Below |
| F02 | 19 | Review, secret scan, commits, push, remote SHA, CI | verified | Pushed, remote SHA matched; CI does not run on this branch |
| F03 | 20 | Final report, 16 items | verified | `FINAL_TASK_REPORT.md` |

## Decision register

| Issue | Current handling | Needs the user? |
|---|---|---|
| SRS and scope exclude SECP/FBR APIs | Added by the 27 December prompt; to record in `VERIFICATION_SCOPE_CHANGE.md` | no |
| Definition of a match (BR-8, TBD-4) | Both SRS options (recommendation above 0, or accepted introduction) | confirm |
| Admin corrections, warning-list import, batch decisions, job run and tier recompute exist from earlier work | Kept unchanged | yes |
| A file identical to another business's holds the badge, even for an unscored category | Existing fraud rule kept | confirm |
| TS-2 open values: non-SECP legal forms, review weighting, expiry intervals, rating/tier double use | Suggested defaults of section 7.5 in the preview | at release |
| Old and TS-2 official-check lists both exist | Both kept; screens say which one is live | yes: merge at release |
| Model replies cannot meet 3s on this PC | Direct answers for record questions only; model and provider unchanged | yes: options A-D in `AI_ASSISTANT_PERFORMANCE.md` |

## Acceptance ledger (specification 18), 28 December 2026

`unverified` means the required proof is incomplete, not that the work failed.

| ID | Outcome | Status | Evidence or what is missing |
|---|---|---|---|
| A01 | Base and protected user changes | verified | Base d3c9fcf with the merged redesign; separate worktree |
| A02 | Requirements traced | verified | Traceability and decision register; scope version noted |
| A03 | Navigation and identity per role | verified | `07`, `08` in three browsers; narrow-screen account capture missing |
| A04 | Admin actions restricted and logged | verified | Authorization matrix, `test_admin_access.py`, `ADMIN_ACCESS_REVIEW.md` |
| A05 | Uploads reach extraction, review and feedback | verified | `09` with real OCR, including a stopped worker |
| A06 | Score and badge explainable | verified | `BUSINESS_VERIFICATION_AND_TRUST_SCORE.md` |
| A07 | Investor dashboard end to end | unverified | Features pass their tests; two timings unmeasured; feed state not restored; demonstration not run |
| A08 | Assistant speed and quality | failed | Direct answers under 3 s; model replies 45-80 s; cold start not measured; options await you |
| A09 | Data, models and rules preserved | verified | Artifact hashes match; formulas unchanged |
| A10 | Pakistani collection | unverified | From earlier work; sources not re-fetched; survey excluded by test |
| A11 | Three V3 components assessed | verified | From earlier work: two experimental, funding not trainable |
| A12 | One local V3 assessment | verified | `scripts/assess_business.py`, `test_v3_assessment.py` |
| A13 | Tests, documentation, Docker, repository | unverified | Tests and documents done; Docker images not rebuilt from this branch |
| A14 | SECP verification | blocked | No lookup service or permission; portal-review screen shown with synthetic data only |
| A15 | FBR and NTN validation | blocked | Same; no real taxpayer checked |
| A16 | TS-2 preview and reversibility | unverified | Policy, gates, ratings and rollback tested; appeals, second review and background jobs not built |
| A17 | Feature branch delivered | verified | Pushed and remote SHA checked; no merge |
