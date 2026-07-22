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

test("chat journey: user asks a grounded question -> receives streamed answer with citations @AC-002-001-001 @AC-002-002-001 @AC-002-003-001", async ({
  page,
}, testInfo) => {
  const fixtureId = `e2e-chat-${Date.now()}-${testInfo.workerIndex}`;
  const hostFolder = path.join(sampleDocsDir, fixtureId);
  const containerFolder = `/docs/sample/${fixtureId}`;

  await mkdir(hostFolder, { recursive: true });

  try {
    await writeFile(
      path.join(hostFolder, "alpha.txt"),
      [
        "Zog is a small purple dragon who guards the river crossing in the village of Mira.",
        "Zog has shiny purple scales and breathes warm steam instead of fire.",
        "The villagers of Mira leave baskets of apples for Zog every morning.",
        "Zog protects travellers crossing the river from trolls hiding in the reeds.",
      ].join("\n"),
      "utf8",
    );

    await page.goto("/settings");
    const baselineQueryable = await readCount(page, "Queryable documents").catch(() => 0);

    await page.getByRole("button", { name: "Add folder" }).click();
    await page.getByLabel("Folder path").fill(containerFolder);
    await page.getByRole("button", { name: "Add" }).click();

    await expect(page.getByText(containerFolder)).toBeVisible();

    await page.getByRole("button", { name: "Re-index" }).click();
    await expect(page.getByText("Indexing in progress")).toBeVisible();
    await expect(page.getByText("Indexed files: 1")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByText(`Queryable documents: ${baselineQueryable + 1}`)).toBeVisible();

    await page.getByRole("button", { name: "Chat", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Chat", level: 1 })).toBeVisible();

    await page.getByLabel("Question").fill("Tell me about Zog the dragon and the village of Mira.");
    await page.getByRole("button", { name: "Send" }).click();

    await expect(page.getByRole("button", { name: "Stop" })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: "Stop" })).toBeHidden({ timeout: 120_000 });

    const messages = page.getByRole("region", { name: "Messages" }).locator("article");
    await expect(messages).toHaveCount(2);
    const assistantBubble = messages.nth(1);

    await expect(assistantBubble).toContainText(/zog/i);

    const citations = assistantBubble.getByRole("region", { name: "Citations" });
    await expect(citations).toBeVisible();

    const marker = citations.getByRole("button", { name: /^Citation 1: alpha\.txt$/ });
    await expect(marker).toBeVisible();
    await expect(marker).toHaveAttribute("aria-expanded", "false");

    await marker.click();
    await expect(marker).toHaveAttribute("aria-expanded", "true");
    await expect(citations.getByText("alpha.txt")).toBeVisible();
  } finally {
    await rm(hostFolder, { recursive: true, force: true });
  }
});
