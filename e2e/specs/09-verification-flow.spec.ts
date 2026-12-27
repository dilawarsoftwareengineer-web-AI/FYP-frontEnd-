/**
 * Upload in the browser, read by the real OCR worker, reviewed by an administrator, seen by the owner.
 * Needs a backend with Tesseract and E2E_ADMIN_*; it registers its own synthetic business.
 * E2E_STOPPED_WORKER=1 is for a backend started with no worker: the second test starts from that state.
 */
import { expect, test, type Browser, type Page } from "@playwright/test";
import { Api } from "../fixtures/api";
import { accounts, runId } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// Reused identifiers or files are flagged as fraud and held Pending, so every run has its own.
const digits = runId.slice(-7);
const NTN = `${digits}-8`;
const IBAN_NUMBER = `000000${digits}702`.padStart(16, "0");
const OWNER = { email: `e2e.verify.${runId}@example.com`, password: `Vb!e2e-${runId}-owner` };
const PROFILE = {
  name: `Synthetic Verify ${runId}`, owner_name: "Test Person", owner_cnic: `00000-${digits}-1`, registration_number: `DEMO-${digits}`,
  sector: "Technology", description: "Synthetic test business", year_established: 2020, funding_sought: 5_000_000, business_type: "startup",
};
const SCAN = (title: string, lines: string[]) => ({ title, lines });
const DOCS = {
  cnic: SCAN("IDENTITY CARD (SPECIMEN - SYNTHETIC)", [`Name: ${PROFILE.owner_name}`, `Identity Number: ${PROFILE.owner_cnic}`, "Date of Birth: 01-01-1990", "Date of Expiry: 01-01-2031"]),
  registration: SCAN("CERTIFICATE OF REGISTRATION (SYNTHETIC)", [`Business Name: ${PROFILE.name}`, `Owner Name: ${PROFILE.owner_name}`, `Owner CNIC: ${PROFILE.owner_cnic}`, `Registration No: ${PROFILE.registration_number}`, "Date of Registration: 01-01-2020"]),
  ntn: SCAN("TAX REGISTRATION CERTIFICATE (SYNTHETIC)", [`Taxpayer Name: ${PROFILE.name}`, `NTN: ${NTN}`, `Registration No: ${PROFILE.registration_number}`, `Owner Name: ${PROFILE.owner_name}`, `CNIC: ${PROFILE.owner_cnic}`, "Tax Year: 2025"]),
  bank: SCAN("Example Bank Limited", [`Reference ${PROFILE.name}`, "Statement date 01-11-2026", `IBAN PK36SCBL${IBAN_NUMBER}`]),
  unreadable: SCAN("", []),
};

// Shapes with no text, placed by the run id so the file is not the same as an earlier run's.
const blocks = [...digits].map((d, i) => `<div style="position:absolute;left:${80 + i * 140}px;top:${100 + Number(d) * 50}px;width:60px;height:60px;background:#000"></div>`).join("");

/** An image-only file: the text exists only as pixels. */
async function scan(browser: Browser, doc: { title: string; lines: string[] }) {
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 } });
  await page.setContent(`<body style="background:#fff;color:#000;font:28px Arial;padding:40px;line-height:2.4"><b>${doc.title}</b>${doc.lines.map((l) => `<div>${l}</div>`).join("")}${doc.title ? "" : blocks}</body>`);
  const buffer = await page.screenshot();
  await page.close();
  return { name: "scan.png", mimeType: "image/png", buffer };
}

async function upload(page: Page, browser: Browser, section: string, doc: { title: string; lines: string[] }) {
  const card = page.locator(`[aria-labelledby="section-${section}"]`);
  const done = page.waitForResponse((r) => r.url().endsWith("/api/documents") && r.request().method() === "POST");
  await card.locator('input[type="file"]').first().setInputFiles(await scan(browser, doc));
  expect((await done).status()).toBe(202);
}

test.describe.configure({ mode: "serial" });

let businessId = 0;

test.beforeAll(async () => {
  test.skip(!process.env.E2E_ADMIN_EMAIL, "needs an administrator account");
  const api = await Api.anon();
  await api.json(await api.send("POST", "/api/auth/register", { data: { ...OWNER, role: "business" } }), 201);
  businessId = (await api.json(await api.send("PUT", "/api/businesses/me", { data: PROFILE }), 200)).id;
  await api.json(await api.send("PUT", "/api/verification/details", { data: { ntn_number: NTN } }), 200);
  await api.dispose();
});

test("an upload is read by the worker and scored", async ({ page, browser }) => {
  test.setTimeout(420_000);
  await uiLogin(page, OWNER.email, OWNER.password);
  await page.goto("/dashboard/verification");
  await upload(page, browser, "cnic", DOCS.cnic);
  if (process.env.E2E_STOPPED_WORKER) {
    // The reported symptom: stored, but nothing reads it. After two minutes the page says so.
    await expect(page.getByRole("button", { name: "Read it again" })).toBeVisible({ timeout: 200_000 });
    await page.screenshot({ path: test.info().outputPath("verification-stopped-worker.png"), fullPage: true });
    return;
  }
  await upload(page, browser, "registration", DOCS.registration);
  await upload(page, browser, "ntn", DOCS.ntn);
});

test("the three scored documents verify the business, others do not change the score", async ({ page, browser }) => {
  test.setTimeout(420_000);
  await uiLogin(page, OWNER.email, OWNER.password);
  await page.goto("/dashboard/verification");
  if (process.env.E2E_STOPPED_WORKER) {
    await upload(page, browser, "registration", DOCS.registration);
    await upload(page, browser, "ntn", DOCS.ntn);
  }
  const api = await Api.login(OWNER.email, OWNER.password);
  const status = async () => api.json(await api.get("/api/verification/status"), 200);
  await expect.poll(async () => (await status()).badge, { timeout: 240_000, intervals: [3000] }).toBe("verified");
  const scored = (await status()).trust_score;
  await upload(page, browser, "bank", DOCS.bank);
  await upload(page, browser, "activity", DOCS.unreadable);
  const stages = async () => Object.fromEntries((await status()).sections.flatMap((s: { items: { doc_type: string; document: { stage: string } | null }[] }) => s.items)
    .filter((i: { document: unknown }) => i.document).map((i: { doc_type: string; document: { stage: string } }) => [i.doc_type, i.document.stage]));
  await expect.poll(async () => Object.values(await stages()).filter((s) => s === "queued" || s === "reading").length, { timeout: 240_000, intervals: [3000] }).toBe(0);
  const after = await status();
  console.log("stages", JSON.stringify(await stages()), "score", scored, "->", after.trust_score, after.badge);
  expect(after.trust_score).toBe(scored);
  await page.reload();
  await expect(page.getByText("Verified", { exact: true }).first()).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("verification-owner.png"), fullPage: true });
  await api.dispose();
});

test("the administrator is alerted, sees masked evidence, decides, and the owner is told", async ({ page, browser }) => {
  test.setTimeout(240_000);
  await uiLogin(page, accounts.admin.email, accounts.admin.password);
  await page.goto("/dashboard/notifications");
  await page.locator(`a[href$="/dashboard/admin/verification?business=${businessId}"]`).first().click();
  await expect(page.getByRole("heading", { name: PROFILE.name })).toBeVisible();
  const list = page.getByRole("list", { name: /Uploaded verification documents/ });
  await expect(list).toBeVisible();
  const text = await page.locator("body").innerText();
  for (const secret of [PROFILE.owner_cnic, `PK36SCBL${IBAN_NUMBER}`, IBAN_NUMBER]) expect(text).not.toContain(secret);
  await page.screenshot({ path: test.info().outputPath("verification-admin.png"), fullPage: true });
  await list.getByRole("button", { name: "Approve Bank" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Reason code").selectOption({ index: 1 });
  await dialog.getByLabel("Note to the business").fill("Synthetic decision for the flow test");
  const saved = page.waitForResponse((r) => /\/api\/admin\/documents\/\d+\/review$/.test(r.url()));
  await dialog.getByRole("button", { name: "Approve document" }).click();
  expect((await saved).status()).toBe(200);

  const owner = await (await browser.newContext()).newPage();
  await uiLogin(owner, OWNER.email, OWNER.password);
  await owner.goto("/dashboard/notifications");
  await expect(owner.getByText(/approved/i).first()).toBeVisible();
  await owner.context().close();
});

test("another business and an investor cannot reach the evidence", async () => {
  const owner = await Api.login(OWNER.email, OWNER.password);
  const documents = (await owner.json(await owner.get("/api/verification/status"), 200)).documents;
  const id = documents[0].document_id;
  for (const who of [accounts.business, accounts.investor]) {
    const api = await Api.login(who.email, who.password);
    expect((await api.get(`/api/documents/${id}/file`)).status()).toBeGreaterThanOrEqual(403);
    expect((await api.get(`/api/admin/verifications/${businessId}`)).status()).toBe(403);
    expect((await api.get(`/api/admin/documents/${id}/file`)).status()).toBe(403);
    await api.dispose();
  }
  await owner.dispose();
});
