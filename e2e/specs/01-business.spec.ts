import { test, expect } from "@playwright/test";
import fs from "node:fs";
import { Api, expectErrorEnvelope } from "../fixtures/api";
import { accounts, runId, SAMPLE_DOC } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// Workflows 1-8, 19, 20
test.describe.serial("Business workflows", () => {
  const email = `e2e.biz.${runId}@example.com`;
  const password = "E2e!Strong-Passw0rd";
  let api: Api;
  let businessId: string | number;

  test("W1 business registration via UI", async ({ page }) => {
    await page.goto("/register");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(password);
    const confirm = page.getByLabel(/confirm password/i);
    if (await confirm.count()) await confirm.fill(password);
    // The role radios are visually hidden (sr-only) inside a styled <label>; click the label like a user would.
    await page.getByRole("radio", { name: /business/i }).check({ force: true });
    await expect(page.getByRole("radio", { name: /business/i })).toBeChecked();
    await page.getByRole("button", { name: /create account|register|sign up/i }).click();
    await expect(page).toHaveURL(/\/(dashboard|login)/);
    // duplicate registration must be rejected (API-01: 409)
    const anon = await Api.anon();
    await expectErrorEnvelope(await anon.send("POST", "/api/auth/register", { data: { email, password, role: "business" } }), 409);
    await anon.dispose();
  });

  test("W2 business profile creation", async () => {
    api = await Api.login(email, password);
    const profile = await api.json(await api.send("PUT", "/api/businesses/me", { data: {
      name: `E2E Ventures ${runId}`, owner_cnic: "35202-1234567-1", sector: "Technology",
      year_established: 2019, funding_sought: 5_000_000, business_type: "startup",
    } }), 200);
    businessId = profile.id ?? profile.business_id;
    expect(businessId).toBeTruthy();
    // invalid payload rejected
    await expectErrorEnvelope(await api.send("PUT", "/api/businesses/me", { data: { name: "" } }), 422);
    const versions = await api.json(await api.get("/api/businesses/me/versions"), 200);
    expect(Array.isArray(versions.items ?? versions)).toBe(true);
  });

  test("W3 financial data submission (3 years)", async () => {
    for (const [i, year] of [2022, 2023, 2024].entries()) {
      const rec = await api.json(await api.send("PUT", `/api/businesses/me/financials/${year}`, { data: {
        revenue: 1_000_000 * (i + 1), profit_margin: [0.1, 0.12, 0.14][i], growth_rate: 0.2, future_valuation: 20_000_000,
        customers: 100 * (i + 1), prior_funding: 0, monthly_expenses: 60_000, cash_balance: 900_000,
      } }), 200);
      expect(Number(rec.revenue)).toBe(1_000_000 * (i + 1));
    }
    await expectErrorEnvelope(await api.send("PUT", "/api/businesses/me/financials/2024", { data: { revenue: -5 } }), 422);
  });

  test("W4 document upload rejects bad types and accepts valid image", async () => {
    const bad = await api.send("POST", "/api/documents", { multipart: {
      doc_type: "cnic", file: { name: "evil.exe", mimeType: "application/x-msdownload", buffer: Buffer.from("MZ") } } });
    expect([400, 415]).toContain(bad.status());
    test.skip(!SAMPLE_DOC, "E2E_SAMPLE_DOC not set; real document required (no simulated OCR)");
    const res = await api.send("POST", "/api/documents", { multipart: {
      doc_type: "cnic", file: { name: "cnic.png", mimeType: "image/png", buffer: fs.readFileSync(SAMPLE_DOC!) } } });
    const body = await api.json(res, 202);
    expect(body.document_id).toBeTruthy();
  });

  test("W5/W7 OCR verification status and Trust Score are real or explicitly pending", async () => {
    const st = await api.json(await api.get("/api/verification/status"), 200);
    expect(Array.isArray(st.documents)).toBe(true);
    // Trust score must be null (not computed) or within 0..100 — never fabricated
    if (st.trust_score !== null && st.trust_score !== undefined) {
      expect(st.trust_score).toBeGreaterThanOrEqual(0);
      expect(st.trust_score).toBeLessThanOrEqual(100);
    }
    for (const d of st.documents) expect(typeof d.status).toBe("string");
  });

  test("W6 administrator verification review (override requires reason)", async () => {
    const admin = await Api.login(accounts.admin.email, accounts.admin.password);
    await expectErrorEnvelope(await admin.send("POST", `/api/admin/verifications/${businessId}/override`, { data: { decision: "approve" } }), 422);
    const ok = await admin.json(await admin.send("POST", `/api/admin/verifications/${businessId}/override`, {
      data: { decision: "approve", reason_code: "documents_consistent", reason: `E2E review ${runId}` } }), 200);
    expect(ok).toHaveProperty("badge");
    expect(ok).toHaveProperty("trust_score");
    const logs = await admin.json(await admin.get("/api/admin/audit-logs"), 200);
    expect((logs.items ?? logs).length).toBeGreaterThan(0);
    await admin.dispose();
  });

  test("W8 tier assignment visible on profile", async () => {
    const p = await api.json(await api.get(`/api/businesses/${businessId}`), 200);
    expect(p).toHaveProperty("tier");
    expect(p).toHaveProperty("badge");
  });

  test("W19 predictive analytics returns contract fields", async () => {
    const res = await api.get(`/api/businesses/${businessId}/analytics`);
    const a = await api.json(res, 200);
    for (const k of ["success_prob", "risk", "expected_roi", "health_score", "runway"]) expect(a).toHaveProperty(k);
    if (typeof a.success_prob === "number") { expect(a.success_prob).toBeGreaterThanOrEqual(0); expect(a.success_prob).toBeLessThanOrEqual(1); }
    const chart = await api.get(`/api/businesses/${businessId}/charts/revenue`);
    expect(chart.status()).toBe(200);
  });

  test("W20 fundability report downloads as PDF via UI", async ({ page }) => {
    const direct = await api.get("/api/businesses/me/fundability-report");
    expect(direct.status()).toBe(200);
    expect(direct.headers()["content-type"]).toContain("application/pdf");
    expect((await direct.body()).subarray(0, 4).toString()).toBe("%PDF");
    await uiLogin(page, email, password);
    await page.goto("/dashboard/fundability-report");
    const [dl] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: /download report/i }).click()]);
    expect(dl.suggestedFilename()).toMatch(/\.pdf$/i);
  });

  test.afterAll(async () => { await api?.dispose(); });
});

test("W1b business demo account UI login reaches dashboard", async ({ page }) => {
  await uiLogin(page, accounts.business.email, accounts.business.password);
  await expect(page.getByRole("navigation").first()).toBeVisible();
});
