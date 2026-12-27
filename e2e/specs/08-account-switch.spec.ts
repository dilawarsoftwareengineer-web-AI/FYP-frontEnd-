import { test, expect, type Page } from "@playwright/test";
import { accounts, API_URL } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// The account bar must always show the signed-in account, without clearing browser storage.
const menu = (page: Page) => page.getByRole("button", { name: /^Account menu for / });

async function logout(page: Page) {
  await menu(page).click();
  await page.getByRole("menuitem", { name: /log ?out/i }).click();
  await expect(page).toHaveURL(/\/login/);
}

// Log in on the page already open: a reload would hide a stale cache.
async function relogin(page: Page, email: string, password: string) {
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: /log ?in/i }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

test.describe("account switching", () => {
  test("header and navigation follow each sign-in", async ({ page }) => {
    const { business, investor, admin } = accounts;
    await uiLogin(page, business.email, business.password);
    await expect(menu(page)).toHaveAccessibleName(new RegExp(business.email));
    for (const [who, role] of [[investor, "Investor"], [admin, "Admin"], [business, "Business"]] as const) {
      await logout(page);
      await relogin(page, who.email, who.password);
      await expect(menu(page)).toHaveAccessibleName(new RegExp(who.email));
      await expect(menu(page)).toContainText(role);
    }
  });

  test("a second tab that switches account updates the first one", async ({ page, context }) => {
    await uiLogin(page, accounts.business.email, accounts.business.password);
    await expect(menu(page)).toContainText("Business");
    const other = await context.newPage();
    await uiLogin(other, accounts.investor.email, accounts.investor.password);
    await expect(menu(page)).toHaveAccessibleName(new RegExp(accounts.investor.email));
    await expect(page).toHaveURL(/\/dashboard\/recommendations/);
  });

  test("a late identity response for the previous account is ignored", async ({ page }) => {
    const { business, investor } = accounts;
    await uiLogin(page, business.email, business.password);
    await expect(menu(page)).toBeVisible();
    let release: () => void = () => {};
    const held = new Promise<void>((r) => (release = r));
    let first = true;
    await page.route(`${API_URL}/api/auth/me`, async (route) => {
      if (!first) return route.fallback();
      first = false;
      const stale = await route.fetch(); // answered as the business
      await held;
      await route.fulfill({ response: stale }).catch(() => undefined);
    });
    await page.evaluate(() => window.dispatchEvent(new Event("visibilitychange")));
    await logout(page);
    // Release once the new sign-in is accepted, so the old answer lands around the new identity request.
    void page.waitForResponse((r) => r.url().endsWith("/api/auth/login")).then(() => release());
    await relogin(page, investor.email, investor.password);
    await page.waitForTimeout(1500);
    await expect(menu(page)).toHaveAccessibleName(new RegExp(investor.email));
  });
});
