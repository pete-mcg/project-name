import { expect, test } from "@playwright/test";
import { mkdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  recreateBackendReachable,
  recreateBackendUnreachable,
  resetE2eAppState,
} from "./utils/backend";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const sampleDocsDir = path.resolve(currentDir, "../../../sample-docs");

test("setup and errors journey: user starts from missing prerequisites -> sees recovery guidance @AC-004-003-001 @AC-004-001-001 @AC-004-002-001 @AC-004-002-002", async ({
  page,
}, testInfo) => {
  test.setTimeout(10 * 60_000);

  const fixtureId = `e2e-setup-${Date.now()}-${testInfo.workerIndex}`;
  const hostFolder = path.join(sampleDocsDir, fixtureId);
  const containerFolder = `/docs/sample/${fixtureId}`;

  await mkdir(hostFolder, { recursive: true });

  try {
    await resetE2eAppState();

    await writeFile(
      path.join(hostFolder, "mira.txt"),
      [
        "Orin keeps a brass compass in the village archive.",
        "The compass points toward quartz markers hidden along the north ridge.",
        "Archivists ask Orin for the route whenever fog covers the ridge path.",
      ].join("\n"),
      "utf8",
    );

    await page.goto("/");
    await expect(page.getByText("No folders configured")).toBeVisible();
    const addButton = page.getByRole("button", { name: "Add folder" });
    await expect(addButton).toBeVisible();
    await addButton.click();
    await expect(page.getByLabel("Folder path")).toBeVisible();
    await page.getByLabel("Folder path").fill(containerFolder);
    await page.getByRole("button", { name: "Add" }).click();

    await page.goto("/settings");
    await expect(page.getByText(containerFolder)).toBeVisible();
    await page.getByRole("button", { name: "Re-index" }).click();
    await expect(page.getByText("Indexed files: 1")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByText("Queryable documents: 1")).toBeVisible();

    const modelSelect = page.getByLabel("Chat model");
    await expect(modelSelect).toBeVisible();
    await modelSelect.selectOption("phi3:mini");
    await expect(modelSelect).toHaveValue("phi3:mini");

    await page.getByRole("button", { name: "Chat", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Chat", level: 1 })).toBeVisible();

    await recreateBackendUnreachable();
    await page.goto("/");
    await expect(page.getByText("Ollama is not reachable")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByText("ollama serve")).toBeVisible();
    const retryButton = page.getByRole("button", { name: "Retry connection" });
    await expect(retryButton).toBeVisible();

    await recreateBackendReachable();
    await retryButton.click();
    await expect(page.getByText("Ollama is not reachable")).toBeHidden({ timeout: 30_000 });

    await page.getByLabel("Question").fill("Tell me about Orin and the brass compass.");
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByRole("button", { name: "Stop" })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: "Stop" })).toBeHidden({ timeout: 120_000 });

    const messages = page.getByRole("region", { name: "Messages" }).locator("article");
    await expect(messages).toHaveCount(2);
  } finally {
    try {
      await recreateBackendReachable();
    } catch {
      // Best-effort restore so global teardown can clean normally after assertion failures.
    }
    await rm(hostFolder, { recursive: true, force: true });
  }
});
