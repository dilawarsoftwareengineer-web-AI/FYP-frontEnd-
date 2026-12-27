# Scope change: SECP, FBR and NTN verification

Requested by the project owner on 27 December 2026. It extends the scope document's §6, which
excludes SECP and FBR API integration. The approved SRS, SDS and scope documents are not rewritten,
and this note does not claim university or agency sign-off.

## Added

| Addition | Affects (SRS / scope) | Where |
|---|---|---|
| Legal form, taxpayer type, registered and trading name, authority, incorporation date, "registration in progress" | Business profile (Module 2), verification (Module 4) | `registration_details`, `PATCH /api/businesses/me/registration` |
| Official checks for SECP, FBR identity, income-tax ATL, return acknowledgment | Module 4, admin (Module 12) | `official_checks`, `/api/admin/official-checks/{id}` |
| Tax return exemption request and decision | Module 4 | `return_exemptions` |
| TS-2 score preview | BR-4, BR-6, Algorithm 2 (preview only, BR unchanged) | `app/trust/`, `TRUST_SCORE_TS2.md` |

Data flows: a business enters identifiers; an assigned administrator reads them and checks the official
portal by hand; only the outcome, a reference, the comparison, the date and the reason are stored. No
identifier is sent to any outside service by the application.

## Not included

No automatic government lookup exists (see `OFFICIAL_VERIFICATION.md`). Production keeps the current
score, badge and tier rules.

## Document versions

The scope file is named `Venture_Bridge_Scope_Document_v1.1.docx`, but its cover reads "Version 1.0".
Its out-of-scope statement ("integration with SECP or FBR APIs") is the one this change extends.
