# Manual document verification: flow, causes and recovery (§7.2)

## What happens to one upload

1. `POST /api/documents` (business only) validates type and size, stores the file encrypted, records
   the document as `uploaded`, writes an audit entry and one notification per active administrator,
   commits, then queues one `verification` job for the business.
2. The worker (`python -m app.jobs.worker`, or `JOB_RUNNER=inprocess`) claims the job, reads the
   newest file of each category with Tesseract, compares it with the profile and stores the results.
3. The Trust Score, badge, tier and cached recommendations are updated (Algorithm 2, unchanged).
   Success prediction uses financial records and is not triggered by a document.
4. If a newer file arrived while step 2 ran, the results are discarded and the newer file's job decides.
5. An administrator opens the alert, sees the masked comparison and a redacted image, and records a
   decision with a reason. The business is notified.

Jobs have a 300 s timeout and three attempts with back-off. The owner sees a "taking longer than
expected" message after two minutes, with **Read it again**.

## Why uploads looked stuck

| Finding | Evidence | Change |
|---|---|---|
| The worker container had been created but not started, so queued jobs waited. This is the most likely cause; it cannot be proved for past uploads | Container state on the local PC; jobs ran within 15 s once it was running | Delayed state, retry button, recovery command |
| No administrator was ever told about an upload | 0 administrator notifications in the local database | One alert per upload, saved with the document |
| The queue listed only businesses with a Pending badge, so a Verified business's new file was invisible | Query in the queue endpoint | "Awaiting review" tab |
| Cards said "Under review" without saying who had to act | The FinTech NTN certificate waited for the owner to enter the NTN | Separate reading stage, review state and next step |

## Who is read and who is redacted

An administrator never receives the stored file. Each page is rendered to a flat image with numbers
of nine or more digits blacked out; CNIC and bank files are withheld if no number is found. The
check depends on OCR: on a poor photograph it could find one number and miss another. It was tested
on synthetic images only (clear and small, tilted text).

## Recovering stuck submissions

From `backend/`:

```
python -m scripts.recover_verification            # dry run, writes nothing
python -m scripts.recover_verification --apply    # queue missing jobs and alerts
```

It takes only the newest file per category that is still `uploaded` or `processing` after ten
minutes, has no decision and has no queued or running job. Run twice on a copy of the isolated
database: dry runs left 10 jobs and 8 notifications unchanged; the first apply added one job and
one alert; the second found nothing. It has not been run against your local database.

## Evidence (isolated stack, synthetic data, real Tesseract, Firefox)

Test: `e2e/specs/09-verification-flow.spec.ts`. Fixtures are screenshots, so their text exists only as pixels.

| Case | Owner status | Extraction | Admin alert and queue | Decision | Score outcome |
|---|---|---|---|---|---|
| CNIC, registration, NTN certificate | Pending to Verified | Read and matched | One alert per upload | None needed | 100, Verified |
| Bank certificate with no account title | Waiting for an administrator | Partly read | Alert opens the business; listed as awaiting | Approved with reason; owner notified | Stays 100 |
| Image with no text | Action needed from the business | Unreadable | Listed | None | Stays 100 |
| Another business, an investor | n/a | n/a | 403 on evidence and file | n/a | n/a |
| Same file or identifier as another business | Held Pending | Read | Fraud flag raised | Administrator decides | Score 100, badge Pending |

The last row was seen when a rerun of the test reused an earlier run's files. It is the existing fraud
rule: it also applies to a supporting document that does not count toward the score.

Tests with mocked OCR (`backend/tests/core/test_admin_access.py`) cover replacement during
processing, recovery being repeatable, masking, stale and repeated decisions and permissions.

## Stopped worker then recovery

Backend started with no worker (`E2E_STOPPED_WORKER=1`). The CNIC upload was accepted and its job
stayed `queued` with 0 attempts; after two minutes the page showed the delayed message and **Read it
again**. The worker was then started: the job succeeded on the first attempt and the rest of the flow
passed (4 of 4).

## Document authenticity (specification 7.7 C)

**Status: detector unavailable; manual evidence review required.** Nothing in the system says a document
is genuine.

| Data looked for | Found (27 December 2026) | Use for a detector |
|---|---|---|
| Genuine Pakistani CNIC, registration, NTN, bank, tax or address documents, with permission | none | required, missing |
| Altered or forged examples with labels | none | required, missing |
| Test images made by the end-to-end tests | synthetic text on a blank page | tests OCR and rules only; training on them would be meaningless |
| Company and financial datasets used for the funding model | not document images | unrelated |

No model was trained and no accuracy is claimed. What does run are rule checks: values against the
profile, formats, dates, and the same file or identifier on another business. None of them detects
alteration. To build a detector the project needs documents collected with consent, labelled by someone
able to judge forgery, split by issuer and business, and a measured false-accept rate before any use.
