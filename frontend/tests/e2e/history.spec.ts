import { expect, test, type Page } from "@playwright/test";
import { mkdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const sampleDocsDir = path.resolve(currentDir, "../../../sample-docs");

async function readCount(page: Page, label: string): Promise<number> {
  const text = await page.getByText(new RegExp(`^${label}:\\s*\\d+$`)).textContent();
  const count = text?.match(/(\d+)/)?.[1];
  return count === undefined ? 0 : Number.parseInt(count, 10);
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

async function expectSavedConversation(
  page: Page,
  title: string,
  fileName: string,
  subjectPattern: RegExp,
) {
  const messages = page.getByRole("region", { name: "Messages" }).locator("article");
  await expect(messages).toHaveCount(2);
  await expect(messages.nth(0)).toContainText(title);
  await expect(messages.nth(1)).toContainText(subjectPattern);

  const citations = messages.nth(1).getByRole("region", { name: "Citations" });
  await expect(citations).toBeVisible();
  const marker = citations.getByRole("button", {
    name: new RegExp(`^Citation 1: ${escapeRegExp(fileName)}$`),
  });
  await expect(marker).toBeVisible();
  if ((await marker.getAttribute("aria-expanded")) !== "true") await marker.click();
  await expect(citations.getByText(fileName)).toBeVisible();
  await expect(citations).toContainText("Selora local history archive stores amber notebooks");
}

test("history journey: user revisits saved conversations -> can load start and delete chats @AC-003-001-001 @AC-003-002-001 @AC-003-002-002 @AC-003-003-001 @AC-003-003-002 @AC-003-004-001", async ({
  page,
}, testInfo) => {
  const fixtureId = `e2e-history-${Date.now()}-${testInfo.workerIndex}`;
  const hostFolder = path.join(sampleDocsDir, fixtureId);
  const containerFolder = `/docs/sample/${fixtureId}`;
  const fileName = "selora-history.txt";
  const fixtureSubject = `Selora-${fixtureId}`;
  const firstQuestion = `What does ${fixtureSubject} say about history?`;
  const subjectPattern = /Selora|amber notebooks|local history archive/i;

  await mkdir(hostFolder, { recursive: true });

  try {
    await writeFile(
      path.join(hostFolder, fileName),
      [
        `${fixtureSubject} records local history archive notes for this E2E run.`,
        "Selora local history archive stores amber notebooks for privacy-minded retrieval.",
        "The amber notebooks mention saved conversations, citations, and durable local chat history.",
        "Selora local history archive stores amber notebooks for privacy-minded retrieval.",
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

    await page.getByLabel("Question").fill(firstQuestion);
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByRole("button", { name: "Stop" })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: "Stop" })).toBeHidden({ timeout: 120_000 });

    await expectSavedConversation(page, firstQuestion, fileName, subjectPattern);

    const history = page.getByRole("complementary", { name: "Conversation history" });
    const firstRow = history.getByRole("button", {
      name: new RegExp(`^Open conversation: ${escapeRegExp(firstQuestion)}`),
    });
    await expect(firstRow).toBeVisible();
    await expect(firstRow).toContainText(firstQuestion);
    await expect(firstRow).toContainText(/\d/);

    await page.getByRole("button", { name: "New chat" }).click();
    await expect(page.getByRole("region", { name: "Messages" })).toContainText(
      "Ask a question about your indexed documents.",
    );
    await expect(page.getByRole("region", { name: "Messages" }).locator("article")).toHaveCount(0);
    await expect(firstRow).toBeVisible();

    await firstRow.click();
    await expectSavedConversation(page, firstQuestion, fileName, subjectPattern);

    await page.reload();
    await expect(history.getByText("Loading conversations...")).toBeHidden();
    await expect(firstRow).toBeVisible();
    await firstRow.click();
    await expectSavedConversation(page, firstQuestion, fileName, subjectPattern);

    await page.getByRole("button", { name: `Delete conversation: ${firstQuestion}` }).click();
    await expect(page.getByRole("alertdialog", { name: "Delete conversation?" })).toBeVisible();
    await page.getByRole("button", { name: "Delete" }).click();
    await expect(firstRow).toBeHidden();

    await page.reload();
    await expect(history.getByText("Loading conversations...")).toBeHidden();
    await expect(firstRow).toBeHidden();
  } finally {
    await rm(hostFolder, { recursive: true, force: true });
  }
});
