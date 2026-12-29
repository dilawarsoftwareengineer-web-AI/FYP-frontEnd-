# Document category check, local vision model, FBR list and SECP codes

Branch `feature/verification-ai`. Built from the "Qwen-VL, FBR and SECP verification" brief of 29 December 2026.
The Trust Score formula, its weights and the badge rule are unchanged.

## Capability status

| Capability | Status | Note |
|---|---|---|
| Wrong-category check from OCR text | Implemented and tested | synthetic text only; accuracy on real documents unmeasured |
| Holding a wrong-looking upload for review | Implemented and tested | default mode `shadow` |
| Automatic rejection of a wrong category | Implemented and tested, **off** | mode `enforce`, needs rules and model to agree |
| Local Qwen vision client | Implemented, **off**; live run failed to be useful | 0 of 19 invented pages named correctly; see [QWEN_EVALUATION.md](QWEN_EVALUATION.md) |
| FBR Active Taxpayer List import and lookup | Implemented; **real file format unverified** | tested with invented CSV files |
| Automatic ATL download or NTN registration check | Blocked | no authorised access |
| Capture advice when nothing can be read | Implemented and tested | blank, dark, small or blurred; limits are unmeasured heuristics |
| SECP QR and PDF link reading | Implemented and tested | read locally; nothing is opened |
| SECP online confirmation | Blocked | no authorised service; record format unverified |
| SECP transport guard (`secp_connector.py`), switched off | Implemented and tested | against a stand-in; no parser ships, so no check is automatic |
| Escalating a case | Implemented and tested | a marker with its own queue tab; badge and score unchanged; the business sees nothing |
| Local mode contacts only the configured server | Implemented and tested | socket-level test (T14); not a network capture of the whole deployment |
| Forgery or AI-generation detection | Deferred | no labelled data; a reviewer decides |

## Flow

```mermaid
flowchart LR
  U[Upload] --> V[Signature, size checks] --> E[Encrypted storage] --> Q[Job queue] --> O[OCR]
  O --> C[Category rules] --> D[Decision]
  Q --> M[Local vision model, optional] --> D
  O --> QR[QR and link reading, registration only] --> D
  D -->|flag| R[Pending: administrator reviews]
  D -->|no flag| S[Existing score and badge rule]
  R --> A[Admin: official portal, ATL result, decision]
```

## What the owner and reviewer see

- Owner: "This appears to be a bank statement. Please upload the front of your CNIC."
- Reviewer: the category check, the model's category if used, any code's host and verdict, and the ATL result.
- A wrong or suspicious upload is **not** recorded as a fraud alert; it waits in the review queue.

**One consequence of `shadow` mode:** until a reviewer decides, a wrong-category file in one of the three core
slots still counts as a readable document, so it can add up to a few points to the score (a statement in the CNIC
slot alone showed 7 of 100). The badge stays Pending. `enforce` mode removes it from the score.

## Rules of the category check (`backend/app/verification/classify.py`)

A type is named only with two separate signs of it and none of the requested type's signs. Anything less gives
no opinion. The activity-evidence slot is not checked. A screenshot or an unusual layout is never "wrong".

## Endpoints

| Route | Who | Purpose |
|---|---|---|
| `POST /api/documents` | owner | upload (unchanged contract) |
| `GET /api/admin/verifications/{id}` | admin | now includes `category` and `codes` per result |
| `GET /api/admin/official-checks/{id}` | admin | now includes `atl` |
| `POST /api/admin/verifications/{id}/escalate` | admin | set a case aside with a reason |
| `GET /api/admin/verifications?badge=escalated&sort=waiting&reason=&waiting_days=` | admin | queue order and filters |
| `GET /api/admin/atl` | admin | releases, age, freshness |
| `POST /api/admin/atl/imports` | admin | stage a CSV (up to 20 MB) |
| `POST /api/admin/atl/{id}/activate` | admin | activate or roll back, with the provenance review |
| `DELETE /api/admin/atl/{id}` | admin | remove a staged or retired release |

Screen: **Taxpayer List** in the administrator menu.

## Operator guide

```bash
cd backend
python -m alembic upgrade head                # adds 0017 and 0018
python -m alembic downgrade 0017_ts2_job      # removes only the two ATL tables
python -m scripts.import_atl FILE.csv --release-date 2026-12-01 --note "Downloaded from fbr.gov.pk by ..."
```

The CSV needs a column `NTN` (or `REGISTRATION_NO`) and may have `NAME`. A real FBR release has not been seen;
if its layout differs the import is refused and the parser needs a sample. Numbers are stored only as keyed
digests. More than 5% unreadable rows imports nothing.

**Switching off:** `DOCUMENT_CLASSIFICATION_MODE=off`, `QWEN_MODE=off`, `FBR_ATL_MODE=off`.

### Turning on a local vision model

The client needs any OpenAI-compatible server with image input, for example llama.cpp's `llama-server` started
with a Qwen vision GGUF and its `mmproj` file; the commands are in [QWEN_EVALUATION.md](QWEN_EVALUATION.md).
Check the model's licence and your free disk and memory first. **It is not usable on the project PC** (8 GB,
2 cores, no GPU): pages took minutes, every answer was wrong and the server ran out of memory.

```dotenv
QWEN_MODE=local
QWEN_BASE_URL=http://vision:8080/v1
QWEN_VISION_MODEL=<the name the server reports>
```

Pages are sent as image bytes inside the request; no public address is created, proxies from the environment are
ignored and redirects are not followed.

## Still to measure before `enforce`

A labelled set of real, consented documents per category: wrong-type acceptance, valid-upload rejection, review
rate, latency and model version. None of these has been measured.

## Demonstration (synthetic data only)

Start the application as the README describes, with demo accounts in a test database. Create the files, using the
demo business's NTN so the list lookup matches:

```bash
cd backend
python -m scripts.make_demo_documents ../.verify/demo-files --ntn <the demo business's NTN>
```

| Step | Who | Do | Expected on screen |
|---|---|---|---|
| 1 | Owner | Upload `demo_blank.png` as CNIC | Nothing could be read, the page looks blank |
| 2 | Owner | Upload `demo_bank_statement.png` as CNIC | "This appears to be a bank statement. Please upload the front of your CNIC." Badge Pending |
| 3 | Owner | Replace it with `backend/tests/fixtures/synthetic_docs/SYNTHETIC_cnic_clean_png.png` | The wrong-category message is gone |
| 4 | Owner | Upload `demo_certificate_lookalike_qr.png` as business registration | Held for review |
| 5 | Admin | Taxpayer List: import `demo_atl_list.csv` with a note saying it is invented, then activate | Release listed with its date and row count |
| 6 | Admin | Open the business in Verification | Category check, lookalike code warning, list result for the NTN |
| 7 | Admin | Ask for the certificate again, with a reason | Owner is notified; badge Pending |
| 8 | Owner, admin | Upload a readable replacement; admin records the decision | Score and badge refresh |

Say aloud at steps 4 to 6: the files and the taxpayer list are invented; no FBR or SECP service is contacted; a
score measures readability and consistency, not authenticity.

## Not built

| Item from the brief | Why |
|---|---|
| Authorised SECP or FBR connectors | No permission or documented access; manual review is the path |
| Automatic ATL refresh and its schedule | Same. The lookup is computed when a case is opened, so a new release applies at once |
| One common versioned result schema for every provider | Results are stored per check with their own versions |
| A second reviewer role for escalations | There is one administrator role |
| Forgery detector and accuracy on real documents | No labelled or consented data |

## Verification run

`python scripts/verify_all.py --browsers chromium,firefox,webkit`, run folder `.verify/20261229T045427Z`
(29 December 2026). Verdict: local checks passed, external verification incomplete.

| Suite | Result |
|---|---|
| Backend, SQLite | 3221 passed, 3 skipped |
| Backend, PostgreSQL | 2483 passed, 2 skipped |
| Frontend unit | 94 passed |
| Chromium, Firefox, WebKit | 101 passed on each |
| Types, lint, build, PostgreSQL migrations, MongoDB, real OCR | passed |

Two earlier observations: in the run before this one, the test "search, sort and scroll survive opening a business
and going back" failed once on Chromium (scroll position 474 px off). It passed here and in the earlier runs, so it
is intermittent and its cause is not known. That run's Firefox and WebKit failures were missing browser programs.
