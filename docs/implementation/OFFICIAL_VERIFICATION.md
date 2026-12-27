# Official verification: SECP, FBR, NTN, tax (§7.6)

Status: source inventory started 27 December 2026. No provider has been contacted and no government
service has been queried with any identifier.

## Per-service decision

| Check | What official sources offer | Decision | Missing for an automatic check |
|---|---|---|---|
| SECP incorporation | No documented third-party API found. Search results (mostly unofficial) describe the eServices web portal | Official-portal review by an assigned administrator | A documented service and written permission from SECP |
| FBR taxpayer identity and NTN | IRIS web inquiry. The PRAL invoicing API returns only "Registered" or "unregistered", with no name | Official-portal review. The API cannot establish identity | An FBR service that returns the registered name, and an agreement allowing this use |
| Income-tax ATL | IRIS Active Taxpayer List (Income Tax) | Official-portal review, shown separately, no points | A documented income-tax ATL service |
| Return acknowledgment | No issuer validation service identified | Evidence review | An issuer validation method |
| Sales tax (only where claimed) | PRAL `statl` and `Get_Reg_Type` | Not integrated | A PRAL token and permission for non-invoicing use |

## What the PRAL document says

Source: [Technical Specification for DI API, version 1.12](https://download1.fbr.gov.pk/Docs/20257301172130815TechnicalDocumentationforDIAPIV1.12.pdf),
PRAL, 2025 (changelog to July 2025; a newer revision may exist).

- §3.1: a bearer token is issued by PRAL to "Supply Chain Operators" integrating digital invoicing,
  valid for five years.
- §5.11 `GET https://gw.fbr.gov.pk/dist/v1/statl`, request `{"regno", "date"}`, response a status code
  and "In-Active" or similar.
- §5.12 `GET https://gw.fbr.gov.pk/dist/v1/Get_Reg_Type`, request `{"Registration_No"}`, response
  `REGISTRATION_TYPE`. No taxpayer name.
- Title-page disclaimer: the information is intended solely for the DI API and may not be divulged
  outside the intended organisations without PRAL's written permission.

This project has no such token and does not call these addresses.

## Still to confirm

- The IRIS inquiry screens and what a reviewer can read there.
- SECP's current fee and access rules from an SECP page.

## Provider capability table (specification 7.6 G), 27 December 2026

No live government query was made, so no row has an observed response from a government service.

| Provider capability | Source | Access | Tested mode | Evidence and date | Missing | Next action |
|---|---|---|---|---|---|---|
| SECP company identity | SECP eServices | No documented API; no written permission | Portal review, synthetic records | `10-official-checks.spec.ts` 5/5, 27 Dec 2026 | Service and permission | Ask SECP whether an approved lookup exists |
| FBR registration status | PRAL DI API 1.12 `Get_Reg_Type` | Token for invoicing integrators only | Not called | PRAL document read 27 Dec 2026 | Token, permission, taxpayer name | Ask FBR/PRAL about non-invoicing use |
| FBR taxpayer identity and NTN | IRIS web inquiry | Manual | Portal review, synthetic records | Same demo | Confirmation of what the screen shows | A reviewer checks one consenting business |
| Income tax Active Taxpayer List | IRIS | Manual | Unit tests only | `test_ts2_workflow.py` | Documented service | Same as above |
| Return acknowledgment | Uploaded document | Manual | Unit tests only | `test_ts2_policy.py` | Issuer validation | Keep as evidence review |
| Sales tax status | PRAL DI API `statl` | Token for invoicing integrators only | Not integrated | PRAL document | Token and permission | Only if the scope claims sales tax |
| Automatic adapter interface | `app/trust/providers.py` | Internal | Test doubles only | `test_ts2_workflow.py` | A real provider | Register one when access is granted |
