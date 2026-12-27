/**
 * Registration details, a reviewer's official-portal outcomes and the TS-2 preview, all synthetic.
 * No government site is contacted. Needs a backend with TRUST_POLICY_TS2=preview and E2E_ADMIN_*.
 */
import { expect, test, type Page } from "@playwright/test";
import { Api } from "../fixtures/api";
import { accounts, runId } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

const digits = runId.slice(-6);
const NTN = `0${digits}-4`; // the leading zero has to survive
const CHANGED_NTN = `0${digits}-5`;
const password = `Vb!e2e-${runId}-reg`;
const company = { email: `e2e.reg.${runId}@example.com`, name: `Synthetic Registry ${runId}`, cnic: `00000-1${digits}-1` };
const sole = { email: `e2e.sole.${runId}@example.com`, name: `Synthetic Proprietor ${runId}`, cnic: `00000-2${digits}-3` };

async function register(who: typeof company) {
  const api = await Api.anon();
  await api.json(await api.send("POST", "/api/auth/register", { data: { email: who.email, password, role: "business" } }), 201);
  const bp = await api.json(await api.send("PUT", "/api/businesses/me", { data: {
    name: who.name, owner_name: "Test Person", owner_cnic: who.cnic, sector: "Technology",
    description: "Synthetic test business", year_established: 2022, funding_sought: 1_000_000, business_type: "startup",
  } }), 200);
  await api.dispose();
  return bp.id as number;
}

const row = (page: Page, name: RegExp) => page.locator("li").filter({ hasText: name }).first();

async function confirm(page: Page, service: RegExp) {
  const item = row(page, service);
  await item.getByRole("button", { name: /^Record outcome for/ }).click();
  await item.getByRole("combobox").selectOption("confirmed");
  await item.getByLabel("Official reference").fill(`DEMO-REF-${runId}`);
  await item.getByLabel("The identifier matches the official record").check();
  await item.getByLabel("The legal name matches the official record").check();
  await item.getByLabel("Reason and any difference seen").fill("Synthetic demonstration record");
  await item.getByRole("button", { name: "Record outcome" }).click();
  await expect(item.getByText("Confirmed", { exact: true })).toBeVisible();
}

let companyId = 0;
let soleId = 0;
let preview = false;

test.describe.configure({ mode: "serial", timeout: 180_000 });

test.beforeAll(async () => {
  test.skip(!process.env.E2E_ADMIN_EMAIL, "needs an administrator account");
  companyId = await register(company);
  soleId = await register(sole);
  const api = await Api.anon();
  await api.json(await api.send("POST", "/api/auth/login", { data: { email: company.email, password } }), 200);
  preview = (await api.json(await api.get("/api/businesses/me/verification"), 200)).preview_enabled;
  await api.dispose();
  test.skip(!preview, "needs TRUST_POLICY_TS2=preview");
});

test("an owner saves company details with a leading-zero NTN", async ({ page }) => {
  await uiLogin(page, company.email, password);
  await page.goto("/dashboard/verification");
  await page.getByRole("combobox", { name: "Legal form" }).selectOption("private_limited");
  await page.getByRole("combobox", { name: "Taxpayer type" }).selectOption("company");
  await page.getByLabel("Registered legal name").fill(`${company.name} (Private) Limited`);
  await page.getByLabel("Registration or incorporation number").fill(`DEMO-${digits}`);
  await page.getByLabel("Registration authority").fill("SECP (synthetic)");
  await page.getByLabel("Incorporation date").fill("2022-03-01");
  await page.getByLabel("NTN", { exact: true }).fill(NTN);
  await page.getByRole("button", { name: "Save details" }).click();
  await expect(page.getByText("Registration and tax details saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("NTN", { exact: true })).toHaveValue(NTN);
  await expect(page.getByText("not your live score", { exact: false }).first()).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("ts2-owner-unchecked.png"), fullPage: true });
});

test("a reviewer records what the official portal showed", async ({ page }) => {
  await uiLogin(page, accounts.admin.email, accounts.admin.password);
  await page.goto(`/dashboard/admin/verification?business=${companyId}`);
  await expect(page.getByText(NTN).first()).toBeVisible({ timeout: 60_000 });
  await confirm(page, /SECP company/i);
  await confirm(page, /FBR taxpayer identity/i);
  await page.screenshot({ path: test.info().outputPath("ts2-admin-checks.png"), fullPage: true });
});

test("changing the NTN withdraws the FBR confirmation only", async ({ page }) => {
  await uiLogin(page, company.email, password);
  await page.goto("/dashboard/verification");
  await expect(row(page, /FBR taxpayer identity/i).getByText("Confirmed", { exact: true })).toBeVisible();
  await page.getByLabel("NTN", { exact: true }).fill(CHANGED_NTN);
  await page.getByRole("button", { name: "Save details" }).click();
  await expect(row(page, /FBR taxpayer identity/i).getByText("Confirmed", { exact: true })).toBeHidden();
  await expect(row(page, /SECP company/i).getByText("Confirmed", { exact: true })).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("ts2-owner-invalidated.png"), fullPage: true });
});

test("a proprietor's CNIC is masked for the owner and the reviewer, on a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await uiLogin(page, sole.email, password);
  await page.goto("/dashboard/verification");
  await page.getByRole("combobox", { name: "Taxpayer type" }).selectOption("individual");
  await expect(page.getByLabel("NTN", { exact: true })).toBeHidden();
  await page.getByRole("button", { name: "Save details" }).click();
  await expect(page.getByText("Registration and tax details saved.")).toBeVisible();
  await expect(page.getByText(sole.cnic)).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await page.screenshot({ path: test.info().outputPath("ts2-proprietor-narrow.png"), fullPage: true });
});

test("the reviewer sees no full CNIC for the proprietor", async ({ page }) => {
  await uiLogin(page, accounts.admin.email, accounts.admin.password);
  await page.goto(`/dashboard/admin/verification?business=${soleId}`);
  await expect(page.getByText("Individual", { exact: false }).first()).toBeVisible();
  await expect(page.getByText(sole.cnic)).toHaveCount(0);
});
