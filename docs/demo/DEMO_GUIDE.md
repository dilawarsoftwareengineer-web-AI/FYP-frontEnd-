# VentureBridge FYP demonstration guide (MasterPrompt Phase 27)

All demo data is **SYNTHETIC**: names start with `[DEMO]`, e-mails are `demo.*@example.com`, CNICs use the fake
`00000-` prefix, registration numbers are `DEMO-000n`, and every document is stamped
"SYNTHETIC TEST DOCUMENT - NOT VALID". Never run the seed against production (the script refuses when
`ENVIRONMENT=production`). There are no default passwords: you choose them through environment variables.

The seed script never writes a Trust Score, badge, tier or recommendation. Those values come from the real
engines, which the script drives through the HTTP API.

## 1. Prepare the data (one command)

The OCR step needs Tesseract. Tesseract is in the backend Docker image, so run the pipeline there:

```sh
cd backend
export DEMO_ADMIN_PASSWORD='<strong pw>' DEMO_BUSINESS_PASSWORD='<strong pw>' DEMO_INVESTOR_PASSWORD='<strong pw>'
# Optional: export SECRET_KEY / STORAGE_ENCRYPTION_KEY / MESSAGE_ENCRYPTION_KEY. Use the same values the API will run with,
# or the API cannot decrypt the stored documents and messages.
sh scripts/demo_pipeline_docker.sh "$(pwd)/demo_data"
```

This builds `vb-demo-backend:local` from `backend/Dockerfile` if needed. It then runs `alembic upgrade head` and
`python -m scripts.seed_demo --pipeline` in a throw-away container named `vb-demo-seed`, writing
`demo_data/demo.db` and `demo_data/storage/`. Without Docker, use `python -m scripts.seed_demo` on its own. It
creates the accounts, profiles and financial history only, and `--pipeline` exits with an error if Tesseract is
missing.

The pipeline does these steps through the real API (in-process TestClient, with the normal CSRF and role checks):
1. Business logins upload synthetic registration, tax and CNIC PNGs (`POST /api/documents`). Then
   `POST /api/verification/recompute` runs Algorithm 2: OCR, field extraction, similarity, rules, Trust Score,
   badge and re-tiering.
2. Investor logins call `GET /api/recommendations` (Algorithm 1, Verified businesses only).
3. Matched pairs open conversations and exchange messages (BR-8 is enforced, and messages are AES-GCM at rest).
4. Investors submit ratings and reviews, which start as `pending`. The admin approves them through
   `/api/admin/moderation`.

Observed result (run on 2026-12-07, Tesseract in `vb-demo-backend:local`):

| Business | Docs | Trust Score | Badge | Tier |
|---|---|---|---|---|
| [DEMO] Synthetic Agritech | 3/3 | 100 (S=1, V=1, C=1) | verified | tier_2 |
| [DEMO] Synthetic Fintech | 3/3 | 100 (S=1, V=1, C=1) | verified | tier_2 |
| [DEMO] Synthetic Healthtech | 2/3 (no CNIC, on purpose) | 93 (C=0.667) | pending | none |

Recommendations: Synthetic Angel got Agritech with score 0.5671. Synthetic Growth Fund got Fintech with 0.5915
and Agritech with 0.345. Two conversations were opened and two reviews were approved. The scores are high
because the documents are clean renders of the profile values. The noisy and low-resolution OCR fixtures are in
`backend/tests/fixtures/synthetic_docs`.

## 2. Start the app on that data

```sh
cd backend
DATABASE_URL="sqlite:///$(pwd)/demo_data/demo.db" STORAGE_DIR="$(pwd)/demo_data/storage" \
  .venv/Scripts/python.exe -m uvicorn app.main:app --port 58000
# frontend (repo root), pointing at that API:
NEXT_PUBLIC_API_URL=http://localhost:58000 npm run dev -- -p 58300
```

(If your frontend uses a different API env var, check `.env.example`.) Tesseract is only needed again if you
upload new documents live. In that case, run the API in the image:
`docker run --rm --name vb-demo-api -p 58000:8000 -v "$(pwd)/demo_data:/data" -e DATABASE_URL=sqlite:////data/demo.db -e STORAGE_DIR=/data/storage --user root vb-demo-backend:local`.

## 3. Live walkthrough (the Phase 27 flow)

| # | Step | Who / where | What to show |
|---|---|---|---|
| 1 | Business registers | New e-mail on `/register` (role Business) | Account created, CSRF cookie set |
| 2 | Creates profile | Business profile form | Validation, version history |
| 3 | Adds financial records | Financials page | `demo.agri` already has 4 years (2021-2024) |
| 4 | Uploads documents | Verification page | Use PNGs from `python -m scripts.demo_documents` (writes `tests/fixtures/demo_docs/`). These match the DEMO profiles. For a new account, upload docs whose values match that profile, or show a mismatch lowering the score |
| 5 | OCR extracts and validates | Verification status | Per-document status and message (OCR confidence, fields) |
| 6 | Trust Score calculated | Same page | S, V and C components (needs Tesseract, see section 2) |
| 7 | Verification completed | Badge | `demo.agri` and `demo.fin` are Verified. `demo.health` is Pending, missing its CNIC |
| 8 | Tier assigned | Ranking/tier view | tier_2 for both verified businesses |
| 9 | Investor registers | New investor account, or `demo.investor1` | |
| 10 | Configures preferences | Investor profile | Sectors, stages, ticket range |
| 11 | Engine ranks businesses | Recommendations | Scores and explanations |
| 12 | Discovers business | Search / recommendation card | Verified badge, tier |
| 13 | Evaluates financial analytics | Business analytics page | Revenue/growth charts from the seeded history |
| 14 | Matched parties communicate | Messages | Conversation 1 (Angel and Agritech) already has messages. Send a new one live |
| 15 | Investor submits review | Business page | Goes to `pending` |
| 16 | Admin moderates | `demo.admin` then Moderation | Approve or reject. Tier is recomputed |
| 17 | Business sees updated insights | `demo.agri` dashboard | Rating count/average, notifications |

## 4. Clean up

```sh
docker ps -a --filter name=vb- ; docker rm -f vb-demo-api 2>/dev/null; rm -rf backend/demo_data
# optional: docker rmi vb-demo-backend:local
```
