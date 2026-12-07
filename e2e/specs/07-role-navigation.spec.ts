import { test, expect, type Page } from "@playwright/test";
import { accounts } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// MasterPrompt (UI states) requires a Forbidden state: the shell keeps the URL and renders
// "Access restricted" instead of the page, so assert that state rather than a redirect.
async function expectForbidden(page: Page) {
  await expect(page.getByRole("main").getByRole("heading", { name: "Access restricted" })).toBeVisible();
}

// Role-based navigation: non-admins must not reach admin screens; each role sees its own nav.
test.describe("role access in the UI", () => {
  test("business cannot open admin console", async ({ page }) => {
    await uiLogin(page, accounts.business.email, accounts.business.password);
    await page.goto("/dashboard/admin/users");
    await expectForbidden(page);
  });

  test("investor cannot open admin console or business-only pages", async ({ page }) => {
    await uiLogin(page, accounts.investor.email, accounts.investor.password);
    await page.goto("/dashboard/admin");
    await expectForbidden(page);
    await page.goto("/dashboard/financials");
    await expectForbidden(page);
  });

  test("admin reaches admin console", async ({ page }) => {
    await uiLogin(page, accounts.admin.email, accounts.admin.password);
    await page.goto("/dashboard/admin");
    await expect(page).toHaveURL(/\/dashboard\/admin/);
    await expect(page.getByRole("main")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Access restricted" })).toHaveCount(0);
  });

  test("logout clears session", async ({ page }) => {
    await uiLogin(page, accounts.business.email, accounts.business.password);
    // Log out lives in the account menu (menuitem), not as a top-level button.
    await page.getByRole("button", { name: /^Account menu for / }).click();
    await page.getByRole("menuitem", { name: /log ?out/i }).click();
    await expect(page).toHaveURL(/\/login/);
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/);
  });
});
