import { test, expect } from "@playwright/test";
import { accounts } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

const theme = (page: import("@playwright/test").Page) => page.evaluate(() => document.documentElement.dataset.theme ?? "device");

test("the website follows the device until a theme is chosen, and keeps the choice", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Switch to light theme" }).first()).toBeVisible();
  await page.getByRole("button", { name: "Switch to light theme" }).first().click();
  expect(await theme(page)).toBe("light");
  await page.reload();
  expect(await theme(page)).toBe("light");
  await uiLogin(page, accounts.business.email, accounts.business.password);
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  expect(await theme(page)).toBe("dark");
  await page.reload();
  await expect(page.getByRole("button", { name: "Switch to light theme" })).toBeVisible();
  expect(await theme(page)).toBe("dark");
});
