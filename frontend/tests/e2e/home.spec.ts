import { expect, test } from "@playwright/test";

test("home page renders backend status + shadcn smoke + lucide icon", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/Backend: (ok|unreachable)/)).toBeVisible();
  await expect(page.getByRole("button", { name: /retry/i })).toBeVisible();
  await expect(page.locator("svg.lucide")).toBeVisible();
  const body = page.locator("body");
  await expect(body).toHaveCSS("margin", /0px/);
});
