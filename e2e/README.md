# End-to-end tests (Playwright)

## Install (FRONTEND owns package.json)
    npm i -D @playwright/test
    npx playwright install --with-deps chromium firefox webkit

## Required env
    FRONTEND_URL (or E2E_BASE_URL)=http://localhost:3000      # frontend
    API_URL (or E2E_API_URL)=http://localhost:8000       # backend (falls back to NEXT_PUBLIC_API_URL)
    E2E_BUSINESS_EMAIL / E2E_BUSINESS_PASSWORD
    E2E_INVESTOR_EMAIL / E2E_INVESTOR_PASSWORD   # must be a matched pair with the demo business
    E2E_ADMIN_EMAIL    / E2E_ADMIN_PASSWORD
    E2E_SAMPLE_DOC=path/to/real-cnic.png    # optional; W4 upload is skipped without it (no simulated OCR)
    E2E_EXPECT_NAME=...                      # optional; asserts profile name after a backend restart (W24)

## Run (against running frontend + backend with seeded demo data)
    npx playwright test                       # all browsers
    npx playwright test --project=chromium e2e/specs/05-access-control.spec.ts

## Coverage map (MasterPrompt Phase 23)
- 01-business: W1-W8, W19, W20
- 02-investor: W9-W13
- 03-messaging-reviews: W14-W18 (two browser contexts for real-time WS)
- 04-assistant-recovery-persistence: W21, W22, W24
- 05-access-control: W23 + role matrix + CSRF
- 06-responsive: 360/390/768/1024/1440/1920 overflow checks + screenshots

retries=0 and workers=1 on purpose; serial suites depend on earlier steps.
