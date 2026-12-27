import { test, expect } from "@playwright/test";
import { Api, expectErrorEnvelope } from "../fixtures/api";
import { accounts } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

test("W21 AI assistant answers with disclaimer or reports provider failure", async () => {
  const api = await Api.login(accounts.business.email, accounts.business.password);
  const res = await api.send("POST", "/api/assistant/ask", { data: { question: "How can I improve my Trust Score?" } });
  if (res.status() === 200) {
    const b = await res.json();
    expect(String(b.answer).length).toBeGreaterThan(0);
    expect(String(b.disclaimer).length).toBeGreaterThan(0);
  } else {
    // Provider not configured: must be explicit 503/504 error envelope, never a fake answer
    expect([503, 504]).toContain(res.status());
    await expectErrorEnvelope(res, res.status());
  }
  await api.dispose();
});

test("W22 password recovery: generic response and invalid token rejected", async ({ page }) => {
  const anon = await Api.anon();
  const known = await anon.send("POST", "/api/auth/forgot-password", { data: { email: accounts.business.email } });
  const unknown = await anon.send("POST", "/api/auth/forgot-password", { data: { email: "nobody.e2e@example.com" } });
  expect(known.status()).toBe(202);
  expect(unknown.status()).toBe(202);
  expect(await known.json()).toEqual(await unknown.json()); // no account enumeration
  expect((await anon.send("POST", "/api/auth/reset-password", { data: { token: "invalid-token", new_password: "N3w!Password-123" } })).status()).toBe(400);
  await anon.dispose();
  await page.goto("/forgot-password");
  await page.getByLabel("Email").fill(accounts.business.email);
  await page.getByRole("button", { name: /send|reset|submit/i }).click();
  await expect(page.getByRole("status").or(page.getByText(/if an account exists|check your email/i)).first()).toBeVisible();
});

test("W24 data persistence after refresh", async ({ page }) => {
  await uiLogin(page, accounts.business.email, accounts.business.password);
  await page.goto("/dashboard/business-profile");
  const api = await Api.login(accounts.business.email, accounts.business.password);
  const prof = await api.json(await api.get("/api/businesses/me"), 200);
  await api.dispose();
  await expect(page.getByLabel("Business name")).toHaveValue(prof.name);
  await page.reload();
  await expect(page).toHaveURL(/business-profile/); // session survives reload
  await expect(page.getByLabel("Business name")).toHaveValue(prof.name);
  // Restart persistence: integrator restarts backend between runs; set E2E_EXPECT_NAME to the name seen before restart.
  if (process.env.E2E_EXPECT_NAME) expect(prof.name).toBe(process.env.E2E_EXPECT_NAME);
});

test("W21b a reply being written can be stopped and retried", async ({ page }) => {
  await uiLogin(page, accounts.business.email, accounts.business.password);
  await page.goto("/dashboard/assistant");
  await page.getByRole("button", { name: "New conversation", exact: true }).click();
  await page.locator("#assistant-q").fill("Describe in several sentences how a small business could prepare for investors.");
  await page.getByRole("button", { name: "Send" }).click();
  await page.getByRole("button", { name: "Stop", exact: true }).click();
  await expect(page.getByText("Stopped.", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
});
