# Business verification

Verification is not a guarantee that a business is legitimate or a recommendation to invest.

## What it covers

Six document sections and a CNIC section: seven cards in total. Each upload is checked for type, size and content, processed, and shows its extracted fields. A reviewer can correct a value; the original and the correction are both kept. A business is never rejected only because OCR failed or a document does not apply to it: it goes to review.

The Trust Score is computed as before, from the registration certificate, the NTN certificate and the CNIC front. The checks below do not change it. An unresolved flag only holds the Verified badge.

## Rule checks

Each result stores the check, the outcome (`pass`, `flag`, `not_checked`, `not_applicable`), the source, the evidence, who ran it and when. Older results are kept as history.

| Code | Check | Run by |
|---|---|---|
| `registration_secp` | Company registration | Reviewer, on the SECP site |
| `tax_status_fbr` | Active Taxpayer status | Reviewer, on the FBR list |
| `warning_list` | Name, former names and directors against imported lists | System |
| `cross_name`, `cross_ntn`, `cross_owner`, `cross_address`, `cross_account_title` | Documents agree with each other and the profile | System |
| `duplicate_cnic`, `duplicate_ntn`, `duplicate_account`, `duplicate_file` | Value already used by another business | System |

A flag asks a person to look. It never rejects a business and never means fraud. A reviewer can override a flag with a written reason; the override stands while the same thing is flagged.

A manual confirmation applies only to the business name and number it was made for. If either changes, the check reopens.

System checks run again when documents, key details, declarations or warning lists change. If a newer document arrives while a job is running, that job saves nothing.

### Name matching

Names are compared in lower case, without punctuation or legal suffixes (Private, Pvt, Limited, Ltd, SMC). Word order is ignored. `VERIFICATION_NAME_MATCH_THRESHOLD` (default `0.85`) sets the warning-list threshold. It is read from the process environment, so set it on the API and worker processes. Cross-document checks use a separate, looser mismatch threshold.

## Warning lists

An administrator imports a UTF-8 CSV (up to 2 MB and 5000 rows):

```csv
entity_name,list_type,source_url,list_date
Example Fake Traders (Private) Limited,unauthorised_activity,https://example.org/list,2026-01-15
```

The row above is fake. No list entries ship with the project. Import only an official or clearly attributed copy. Nothing is scraped. Repeated rows are skipped, and every business is screened after an import.

## Official sources

| Source | Address | Link check, December 2026 |
|---|---|---|
| FBR Active Taxpayer List | https://www.fbr.gov.pk/categ/active-taxpayer-list-income-tax/51147/30859/71169 | Loaded (HTTP 200) |
| SECP company data | https://www.secp.gov.pk/data-and-statistics/corporates/ | Not verified: the site refuses automated requests |
| SECP unauthorised activities list | https://www.secp.gov.pk/document/list-of-companies-indulged-in-unauthorized-activities-4/ | Not verified: same reason |

Open the SECP links in a browser before relying on them.

## Review workflow

1. A reviewer sees checks, flags, documents, corrections and history on one screen.
2. Approve, reject and resubmission requests need a reason code and a note. An internal note is optional.
3. Approval is refused (`409 unresolved_flags`) until each flag is overridden.
4. The business sees what to fix and decisions addressed to it, never evidence, internal notes or other businesses.
5. A rejection can be appealed once, after a new document is uploaded. The reviewer grants or upholds it.

Outcomes are stored as distinct values: `verified`, `failed_verification`, `incomplete`, `confirmed_fraud`. The last is recorded only through the confirmed-complaint endpoint.

Two labels are shown separately, with dates: **Documents checked** (uploads are readable and consistent) and **Confirmed against official source** (only what a reviewer checked on SECP or FBR). Investors see the badge, check names and dates.

## Endpoints

| Method and path (under `/api`) | Who | Purpose |
|---|---|---|
| `GET /verification/review` | Business | Items to fix, decisions, labels, appeal |
| `PUT /verification/declarations` | Business | Former names and directors |
| `POST /verification/appeal` | Business | Appeal once |
| `GET /businesses/{id}/verification-summary` | Signed-in users; a business sees only its own | Badge, check names, dates |
| `GET /admin/verifications/{id}/checks` | Admin | Checks, history, decisions, corrections |
| `POST /admin/verifications/{id}/checks/{code}` | Admin | Record an SECP or FBR result |
| `POST /admin/verifications/{id}/checks/{check_id}/override` | Admin | Override a flag |
| `POST /admin/documents/{id}/corrections` | Admin | Correct an extracted value |
| `POST /admin/verifications/{id}/appeal` | Admin | Decide an appeal |
| `POST /admin/verifications/{id}/complaint` | Admin | Record confirmed fraud |
| `GET`, `POST /admin/warning-lists` | Admin | List and import warning lists |

**Changed behaviour:** the existing admin override, batch override, document review and re-upload request calls now require `reason_code`. The admin evidence view masks the CNIC and writes an audit entry.

## Privacy

- CNIC numbers are encrypted at rest (AES-256-GCM) with the storage key, including profile history. **If the storage key is lost, they cannot be recovered.**
- Duplicate detection compares keyed hashes, not plain numbers.
- Uploads are private and access-checked. Views, decisions and changes are audited.

## Deployment

Migration `0014_business_verification` only adds tables, widens the CNIC column and encrypts existing values. It checks that each value reads back before committing.

1. Back up the database.
2. Run `alembic upgrade head`.
3. Check that profiles show the correct CNIC.
4. Run `python -m scripts.drop_cnic_backup` from `backend/`. Until then, plain copies remain in `cnic_plaintext_backup`.

This migration follows `0011_documents`. If another migration also follows `0011_documents` on the target branch, add an Alembic merge revision first.

## Limitations

- SECP and FBR results are entered by a reviewer. There is no automated lookup.
- OCR was tested on clean generated images, not real scans or photographs.
- Name matching can flag unrelated businesses with similar names, and can miss spellings that differ widely.
- Duplicate checks cover only businesses on this platform.
- No model is trained on the saved outcomes.
