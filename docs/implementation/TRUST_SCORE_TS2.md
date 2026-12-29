# TS-2: proposed Trust Score (preview)

Policy version `TS-2.0-preview`. It is calculated beside the live score and never replaces it. The
numbers are the specification's suggested defaults, not approved requirements.

## Switching it on and off

`TRUST_POLICY_TS2=preview` in the backend environment; the default is `off`, and a production
environment refuses to start with `preview`. Rollback is setting it to `off`: live scores, badges,
tiers and existing records were never changed. Migration `0016_trust_preview` only adds tables.

## Old rule and new rule

| | Live rule (Algorithm 2) | TS-2 preview |
|---|---|---|
| Documents counted | Registration, NTN certificate, CNIC | All seven, fixed points |
| Formula | 100 × (0.45 × similarity + 0.35 × rules passed + 0.20 × readable of three) | Documents /80 + SECP /10 + investor ratings /10 |
| Acceptance | Automatic match, no flags | A reviewer approves each current file |
| Official check | None | SECP and FBR identity required for the badge |
| Three good core documents | 100, Verified | At most 15, not Verified |

The live rule reaches 100 with three documents because those three are all it reads.

## Weights and gates

Registration 20, CNIC 15, NTN certificate 15 (only with a confirmed FBR identity), bank 10, income tax
return 8, address 7, activity 5. SECP confirmation 10.

Verified needs: an SECP-registered legal form, SECP confirmed, FBR identity confirmed, registration,
CNIC, NTN, bank and address accepted, the return accepted or an approved and current exemption, at
least six accepted categories, no conflicting document and no undecided fraud flag.

- Investor points: `10 × ((average − 1) / 4) × min(investors / 5, 1)`, only once Verified. A rating
  counts when that investor and the business have each sent the other a message, and the investor's
  written review was not rejected.
- Not eligible: the smaller of documents + SECP and 15, labelled provisional.
- Only waiting for a registry or a reviewer: no public number.
- 100 is shown only for an exact 100; a rounded 100 becomes 99.
- A confirmed falsification publishes 0 and holds the badge.
- An official confirmation stops applying when the identifiers change, or after
  `TS2_CHECK_VALIDITY_DAYS` (365, suggested).

## Impact and rollback

`python -m scripts.compare_trust_policies` (from `backend/`) lists, per business id, the live score and
badge beside TS-2 and why they differ. It writes nothing.

On the isolated copy on 27 December 2026 (22 businesses, mostly synthetic test records): 7 are Verified
today, 0 would be under TS-2, and those 7 would lose their tier. None has a recorded SECP or FBR check
and their files were accepted automatically rather than approved by a reviewer. Activating TS-2 without
a re-review plan would therefore remove every current badge. This says nothing about your own database;
run the command there before deciding.

Rollback: set `TRUST_POLICY_TS2=off` and restart. Live values were never changed, so nothing is restored.

## Decisions still needed before release

Weights and the 15 cap; the rule for legal forms outside SECP; how ratings count and how to stop them
counting twice (the tier formula already uses ratings); how long a confirmation lasts; whether a second
reviewer is required for disputes; access to any automatic provider.

## Limitations

- Public tiers, ranking, recommendations and investor pages still use the live rule.
- An earlier valid TS-2 result is not yet carried forward during a registry outage.
- No document authenticity detector exists (see the checklist, S12): approval is by a reviewer.
- The daily sweep that catches expired checks runs only while the preview is on.

## Disputes and re-evaluation (preview only)

- A confirmed falsification (a confirmed `verification:` flag) can be appealed like a rejection: once per
  business, after uploading a new document. Granting it dismisses the flag.
- The appeal goes to a different administrator from the one who decided. With only one active
  administrator it is allowed, and the audit entry records `second_reviewer: false`.
- Document decisions, flags, ratings, moderation, appeals and registration changes queue a `ts2_reassess`
  job (migration 0017); only one waits per business. A result is stored only when it differs.
- With `TRUST_POLICY_TS2=off` none of this applies. Tests: `backend/tests/core/test_ts2_review_jobs.py`.

## Test results

27 December 2026, SQLite, mocked OCR, no registry contacted: `test_ts2_policy.py` (every worked case of
specification 7.5 and the bounds) and `test_ts2_workflow.py` (official checks, stale identifiers,
masking, exemption, switch off) pass, 29 tests.

## Demonstration (screens)

`e2e/specs/10-official-checks.spec.ts` passed 5/5 in Firefox on a production build against the isolated
backend with the preview on. All records are synthetic, no government site was contacted, and the
outcomes were typed in by the test acting as reviewer, so they show the workflow, not a real confirmation.

1. An owner saves a private limited company with an NTN that starts with 0; it is shown back unchanged.
2. A reviewer records SECP and FBR identity as confirmed from the admin screen.
3. The owner changes the NTN: the FBR confirmation is withdrawn, SECP stays.
4. A sole proprietor on a 390 px screen: no NTN field, the CNIC is masked for owner and reviewer.

## Two sets of official checks

The earlier "Checks, history and decisions" list (company registration and taxpayer list) still feeds the
live statement "Confirmed against official source". The TS-2 records are separate and both screens say they
do not change the live result. A reviewer may have to record the same lookup twice. Merging them changes
live behaviour, so it is left for your decision.
