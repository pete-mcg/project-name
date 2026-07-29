import { expect, test } from "@playwright/test";

test("greeting: user opens the app -> sees the backend greeting", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Project Name" })).toBeVisible();
  await expect(page.getByText("Hello, world!", { exact: true })).toBeVisible();
});
