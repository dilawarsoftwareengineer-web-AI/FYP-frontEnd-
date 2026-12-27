# Final task checklist (admin access, investor, verification, assistant, V3 research)

- **Specification:** `VentureBridge_Final_Master_Execution_Prompt.md` (26 December 2026 upload), sections 1-20.
- **Branch:** `feature/admin-access-ai`, created 27 December 2026 from `origin/main` at `d3c9fcf`.
- **Base evidence:** `origin/feature/ui-redesign` (16d9ac6) is an ancestor of `origin/main`.
- **Worktree:** `E:\fyp\FYP-II\verification-work`. The main folder stays on `main`.
- **Delivery:** commit, push and verify this branch only. No merge, deployment or production data change.
- **Resume rule:** read this file and `git status` first, then continue at the first row that is not done.

Status values: `todo`, `doing`, `verified`, `failed`, `blocked`, `pending decision`, `unverified`, `n/a`.

## Standing restrictions (sections 1, 17, 19)

- No change to existing model artifacts, assistant model, score formulas, weights, thresholds, ranking or tiers.
- No reset or reseed of existing data. Mutating tests use an isolated database and storage.
- No force-push, merge, auto-merge, deploy. Stop only programs started by this work.
- World Bank Enterprise Survey is excluded from all V3 work.
- No secrets, private data, raw restricted data or new model weights in Git (repository is public).

## Isolated test environment

| Item | Value |
|---|---|
| Backend | container `vbiso-backend` (image `venturebridge-backend`, worktree code mounted), port 8100 |
| Database and files | Docker volume `vbiso-data` (SQLite and storage) |
| Frontend | worktree `next` on port 3100, API `http://localhost:8100` |
| Assistant model | existing `llm` service, reached over the compose network (read-only inference) |
| Accounts | isolated fixtures only; passwords kept outside the repository |

## Requirements

| ID | Section | Requirement | Status | Evidence / notes |
|---|---|---|---|---|
| P01 | 2 | Base commit chosen and recorded, clean worktree | verified | d3c9fcf |
| P02 | 1, 3.2 | SRS, SDS, scope read; conflict and decision register | doing | SRS read: FR, BR, Algorithms 1-6, API table, TBD list |
| P03 | 3 | Local app baseline, service health, existing failures | verified | Base tree identical to 16d9ac6: backend 823 passed/2 skipped, frontend 87, e2e 80+1 skipped per browser (27 Dec) |
| P04 | 3.1 | Model and artifact fingerprint inventory; earlier reports checked | todo | |
| P05 | 3, 4 | Before-access table presented | todo | |
| P06 | 8, 9 | Assistant baseline: ten questions, cold and warm | todo | |
| A01 | 7.1 | Account bar shows current account; reproduced, fixed, regression tests | verified | Reproduced: header kept the first account after logout/login, and a stale tab kept its identity. Cause `qc.clear()` detaching the identity query. Fix `lib/session.ts`; `session.test.ts` (3) and `08-account-switch.spec.ts` (3, Firefox) pass. Narrow-screen capture pending |
| A02 | 7.2 A | FinTech manual upload reproduced and traced | todo | |
| A03 | 7.2 B | Visible processing states, admin queue, one durable alert, retries, stalled jobs | todo | |
| A04 | 7.2 C | Score and prediction triggers documented and shown | todo | |
| A05 | 7.2 D | Stuck-submission recovery, dry run, run twice; browser-to-worker test with image-only fixture | todo | |
| A06 | 7.3 A, B | Screenshot case reproduced; seven-category rule table | todo | |
| A07 | 7.3 C, D | Three separate results, seven cards, history, score explanation | todo | |
| A08 | 7.3 E | Cross-business cases, worked examples | todo | |
| A09 | 5.1, 5.2 | Admin allowed and prohibited actions enforced on the server | todo | |
| A10 | 5.3 | Ownership, stale decisions, reasons, suspension, concurrency | todo | |
| A11 | 6 | CNIC and account masking incl. files; view and decision audit; audit failure blocks disclosure | todo | |
| A12 | 7 | Admin screens: directories, detail, queue, status, reported reviews; route guards and states | todo | |
| A13 | 7.4 A, B | Investor landing and navigation | doing | `/dashboard` now sends investor to the feed; saved `next` page ignored when the role cannot open it |
| A14 | 7.4 C | Preferences and portfolio | todo | |
| A15 | 7.4 D | Feed, search, cards, filters, states | todo | |
| A16 | 7.4 E | Investor business view: overview, growth, verification, predictions, reviews | todo | |
| A17 | 7.4 F | Compare 2-5, ratings, moderation, matched chat | todo | |
| A18 | 7.4 G, H | API mapping; investor journey demonstrated; timings | todo | |
| A19 | 10 | Assistant: streaming, keep-ready, context, cache, direct answers, stop/retry, lifecycle | todo | |
| A20 | 8, 9 | Assistant after-measurement and quality review | todo | |
| T01 | 11 | Full backend, frontend, e2e, build, lint, types, migrations; coverage table | todo | |
| T02 | 11.1 | Connected end-to-end demonstration with screenshots | todo | |
| D01 | 12 | Application documents and evidence tables | todo | |
| V01 | 13 | Pakistani source inventory and acquisition; survey exclusion with test | todo | |
| V02 | 14 | Three datasets, company index, preprocessing and checks | todo | |
| V03 | 15.1 | Credibility component | todo | |
| V04 | 15.2 | Funding prediction component or documented infeasibility | todo | |
| V05 | 15.3 | Document intelligence component | todo | |
| V06 | 15.4 | Run records, splits, reload checks | todo | |
| V07 | 16 | One evidence-based assessment command with partial/conflicting cases | todo | |
| V08 | 17 | Research documents, reproducible commands, Docker context | todo | |
| F01 | 18 | Acceptance ledger A01-A14 of the specification | todo | |
| F02 | 19 | Change review, secret scan, commits, push, remote SHA, CI | todo | |
| F03 | 20 | Final report | todo | |

## Decision register

| Issue | Current handling | Needs the user? |
|---|---|---|
| Definition of a match (BR-8, TBD-4) | to be confirmed against the code | open |
