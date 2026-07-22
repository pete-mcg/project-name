import { expect, test } from "@playwright/test";
import { mkdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const sampleDocsDir = path.resolve(currentDir, "../../../sample-docs");

async function readCount(page: import("@playwright/test").Page, label: string): Promise<number> {
  const text = await page.getByText(new RegExp(`^${label}:\\s*\\d+$`)).textContent();
  const count = text?.match(/(\d+)/)?.[1];
  return count === undefined ? 0 : Number.parseInt(count, 10);
}

async function expectIndexingStartedOrCompleted(
  page: import("@playwright/test").Page,
  indexedFiles: number,
) {
  const running = page.getByText("Indexing in progress");
  const completed = page.getByText(`Indexed files: ${indexedFiles}`);

  await expect
    .poll(async () => {
      if (await running.isVisible()) return "running";
      if (await completed.isVisible()) return "completed";
      return "waiting";
    })
    .toMatch(/running|completed/);
}

test("ingestion journey: user indexes configured folders -> sees searchable documents and progress @AC-001-001-001 @AC-001-003-001 @AC-001-003-002 @AC-001-004-001 @AC-001-004-002", async ({
  page,
}, testInfo) => {
  const fixtureId = `e2e-${Date.now()}-${testInfo.workerIndex}`;
  const hostFolder = path.join(sampleDocsDir, fixtureId);
  const containerFolder = `/docs/sample/${fixtureId}`;

  await mkdir(hostFolder, { recursive: true });

  try {
    await writeFile(path.join(hostFolder, "alpha.txt"), "alpha local rag fixture", "utf8");

    await page.goto("/settings");

    // Baseline counts from any prior specs' indexing — assertions check deltas.
    const baselineQueryable = await readCount(page, "Queryable documents").catch(() => 0);

    await page.getByRole("button", { name: "Add folder" }).click();
    await page.getByLabel("Folder path").fill(containerFolder);
    await page.getByRole("button", { name: "Add" }).click();

    await expect(page.getByText(containerFolder)).toBeVisible();

    await page.getByRole("button", { name: "Re-index" }).click();
    await expectIndexingStartedOrCompleted(page, 1);

    await expect(page.getByText("Indexed files: 1")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByText("Skipped files: 0")).toBeVisible();
    await expect(page.getByText(`Queryable documents: ${baselineQueryable + 1}`)).toBeVisible();

    await writeFile(path.join(hostFolder, "beta.md"), "# Beta\n\nbeta local rag fixture", "utf8");

    await page.getByRole("button", { name: "Re-index" }).click();
    await expectIndexingStartedOrCompleted(page, 2);

    await expect(page.getByText("Indexed files: 2")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByText("Skipped files: 0")).toBeVisible();
    await expect(page.getByText(`Queryable documents: ${baselineQueryable + 2}`)).toBeVisible();
  } finally {
    await rm(hostFolder, { recursive: true, force: true });
  }
});
