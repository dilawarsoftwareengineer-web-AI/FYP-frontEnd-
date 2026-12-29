/**
 * A bank statement uploaded as a CNIC, what the owner and the reviewer see, and a taxpayer-list import.
 * Every page image is generated here from invented text. No government service is contacted.
 */
import { expect, test } from "@playwright/test";
import { Api } from "../fixtures/api";
import { accounts, runId } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

const password = `Vb!e2e-${runId}-doc`;
const email = `e2e.docs.${runId}@example.com`;
const digits = runId.slice(-6);
let businessId = 0;

test.describe.configure({ mode: "serial", timeout: 150_000 });

test("a bank statement in the CNIC slot is held and the owner is told what to upload", async ({ page }) => {
  await page.setContent(`<body style="background:#fff;color:#000;font:40px Arial;padding:40px">
    <p>SYNTHETIC TEST DOCUMENT</p><p>Bank Statement</p><p>Account Title: Synthetic Docs ${digits}</p>
    <p>Opening Balance 1,000</p><p>Withdrawals 100</p><p>Deposits 200</p><p>Closing Balance 1,100</p></body>`);
  const png = await page.screenshot({ fullPage: true });

  const api = await Api.anon();
  await api.json(await api.send("POST", "/api/auth/register", { data: { email, password, role: "business" } }), 201);
  await api.json(await api.send("POST", "/api/auth/login", { data: { email, password } }), 200);
  businessId = (await api.json(await api.send("PUT", "/api/businesses/me", { data: {
    name: `Synthetic Docs ${digits}`, owner_name: "Test Person", owner_cnic: `00000-3${digits}-5`, sector: "Technology",
    description: "Synthetic test business", year_established: 2022, funding_sought: 1_000_000, business_type: "startup",
  } }), 200)).id;
  await api.json(await api.send("POST", "/api/documents", { multipart: {
    doc_type: "cnic", file: { name: "statement.png", mimeType: "image/png", buffer: png } } }), 202);
  await expect.poll(async () => JSON.stringify(await (await api.get("/api/verification/status")).json()), { timeout: 90_000 })
    .toContain("This appears to be a bank statement");
  await api.dispose();

  await uiLogin(page, email, password);
  await page.goto("/dashboard/verification");
  await expect(page.getByText("This appears to be a bank statement. Please upload the front of your CNIC.").first()).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("owner-wrong-document.png"), fullPage: true });
});

test("the reviewer sees the category check", async ({ page }) => {
  await uiLogin(page, accounts.admin.email, accounts.admin.password);
  await page.goto(`/dashboard/admin/verification?business=${businessId}`);
  await expect(page.getByText(/May be the wrong document \(text reads as Bank statement\)/i).first()).toBeVisible();
  await expect(page.getByText("Fraud checks flagged these documents")).toHaveCount(0); // a mix-up is not fraud
  await page.screenshot({ path: test.info().outputPath("admin-category-check.png"), fullPage: true });
});

test("an administrator stages and activates a synthetic taxpayer list", async ({ page }) => {
  await uiLogin(page, accounts.admin.email, accounts.admin.password);
  await page.goto("/dashboard/admin/atl");
  const form = page.getByRole("form", { name: "Import a list file" });
  await form.getByLabel(/CSV file/).setInputFiles({ name: "atl.csv", mimeType: "text/csv",
    buffer: Buffer.from(`NTN,Name\n${digits}1,Synthetic Listed ${digits}\n`) });
  await form.getByLabel("Release date printed by FBR").fill(new Date().toISOString().slice(0, 10));
  await form.getByLabel("Where and how you got this file").fill("Synthetic file written by the browser test");
  await form.getByRole("button", { name: "Stage file" }).click();
  await page.getByLabel("How you checked that the file is genuine").first().fill("Test data, checked by the test");
  await page.getByRole("button", { name: "Activate" }).first().click();
  await expect(page.getByText("In use", { exact: true })).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("admin-taxpayer-list.png"), fullPage: true });
});
