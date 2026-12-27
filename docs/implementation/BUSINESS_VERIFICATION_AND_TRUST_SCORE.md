# Business verification and Trust Score

Updated 27 December 2026. Details elsewhere: upload flow in `DOCUMENT_VERIFICATION_FLOW.md`, rule checks
and name matching in `BUSINESS_VERIFICATION.md`, the proposed policy in `TRUST_SCORE_TS2.md`, official
sources in `OFFICIAL_VERIFICATION.md`.

## Three results that are not the same thing

1. **Documents checked**: the uploaded files are readable and consistent. Nothing official is implied.
2. **Trust Score and badge**: the number and Verified or Pending, from the live rule below.
3. **Confirmed against official source**: only what a reviewer recorded after looking at SECP or FBR.

None of them is a guarantee that a business is legitimate or a recommendation to invest.

## Why three documents give Verified 100

The live rule (Algorithm 2) is `100 × (0.45 S + 0.35 V + 0.20 C)`. S is how closely the values read from
a document match the profile, V is the share of format rules passed, and C is readable documents out of
three. It reads only the registration certificate, the NTN certificate and the CNIC front. Three clean,
matching files therefore give S = V = C = 1, a score of 100 and Verified (70 or more with all three
readable). This is the behaviour of the rule, not a fault in the upload. TS-2 is the proposed change.

## Seven categories

| Category | Read and compared | Sends it to a reviewer | Live score | TS-2 points | TS-2 required |
|---|---|---|---|---|---|
| Business registration certificate | business name, owner, CNIC, registration number against the profile; format rules | a value that only partly matches, or cannot be read | yes | 20 | yes |
| Owner CNIC (front; back optional) | name, CNIC number, expiry | mismatch, expiry, bad format | front only | 15 | yes |
| NTN certificate | name, registration number, NTN against the entered NTN | NTN missing, not entered or different | yes | 15, only with FBR identity confirmed | yes |
| Business bank certificate | account title, bank, masked account | title missing or different, no date, older than a year | no | 10 | yes |
| Income tax return | taxpayer name, NTN, tax year | no year, old year, NTN problem | no | 8 | yes, unless an exemption is approved |
| Business address proof | address against the profile, date | different address, none in profile, old | no | 7 | yes |
| Business activity evidence | business name on the page, date | name not found, old | no | 5 | no |

A fraud flag in any category, including a file already used by another business, holds the badge at
Pending until an administrator decides. It never rejects a business on its own.

## Worked examples

"Live" is today's rule. "TS-2" was computed with `app/trust/ts2.py` on the stated evidence; D is documents
(of 80), S is SECP (of 10), R is investor ratings (of 10).

| Case | Evidence | Live | TS-2 (D + S + R) | TS-2 result |
|---|---|---|---|---|
| The reported upload | registration, NTN, CNIC; no official check | 100, Verified | 35 + 0 + 0 | 15, Pending (provisional cap) |
| Same, SECP and FBR confirmed | as above | 100, Verified | 50 + 10 + 0 | 15, Pending |
| New founder, registration in progress | CNIC only | not Verified | 15 + 0 + 0 | 15, Not verified |
| Verified startup, no return due | five documents and activity, exemption, SECP, FBR | depends on the three core files | 72 + 10 + 0 | 82, Verified |
| Established company | all seven, SECP, FBR | 100, Verified | 80 + 10 + 0 | 90, Verified |
| Established, five investors rating 4 of 5 | as above | 100, Verified | 80 + 10 + 7.5 | 98, Verified |
| Registry not answering | six required documents accepted | 100, Verified | 60 + 0 + 0 | no number, Pending |

Under TS-2 a document counts only after a reviewer approves it, so an automatic read is not enough.

## Across businesses

The same CNIC, NTN, bank account or file on two businesses raises a flag on the later check. One person
may legitimately own two businesses, so the reviewer decides and writes the reason. Each business sees
only a neutral sentence, never which other business was involved.
