import { test, expect } from "@playwright/test";
import { Api } from "../fixtures/api";
import { accounts } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// M07-FE03: combined filters and the result count appear within one second (seeded data set).
test("M07-FE03 filtered results and count are on screen within one second", async ({ page }, info) => {
  await uiLogin(page, accounts.investor.email, accounts.investor.password);
  await page.goto("/dashboard/discover");
  const sector = page.getByRole("combobox", { name: "Sector", exact: true });
  await expect(page.getByText(/\d+ business(es)?\b/).first()).toBeVisible();

  // A sector that really has a verified business, so two combined filters return something.
  const api = await Api.login(accounts.investor.email, accounts.investor.password);
  const found = await api.json(await api.get("/api/search", { verified: "verified" }), 200);
  await api.dispose();
  const option = found.items[0].sector as string;
  await page.getByRole("combobox", { name: "Verification status" }).selectOption("verified");
  await expect(page).toHaveURL(/verified=verified/);

  const response = page.waitForResponse((r) => r.url().includes("/api/search?") && r.url().includes("sector="));
  const started = Date.now();
  await sector.selectOption(option);
  const total = (await (await response).json()).total as number;
  expect(total).toBeGreaterThan(0);
  await expect(page.getByText(new RegExp(`\\b${total} business(es)?\\b`)).first()).toBeVisible();
  const elapsed = Date.now() - started;

  info.annotations.push({ type: "timing", description: `${elapsed} ms for ${total} result(s)` });
  console.log(`search filter to screen: ${elapsed} ms (${total} results)`);
  expect(elapsed).toBeLessThan(1000);
});
