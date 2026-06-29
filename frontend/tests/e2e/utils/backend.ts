import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

export const COMPOSE_PROJECT = "local-rag-e2e";
export const COMPOSE_FILE = "../docker-compose.yml";
export const OVERRIDE_FILE = "./tests/e2e/fixtures/ollama-unreachable.override.yml";

async function waitForBackend() {
  const deadline = Date.now() + 2 * 60_000;
  let lastError: unknown;

  while (Date.now() < deadline) {
    try {
      const res = await fetch("http://localhost:5173/api/health");
      if (res.ok) return;
      lastError = new Error(`/api/health returned ${res.status}`);
    } catch (err) {
      lastError = err;
    }

    await new Promise((resolve) => setTimeout(resolve, 2_000));
  }

  throw lastError instanceof Error ? lastError : new Error("Timed out waiting for backend");
}

async function recreateBackend(composeFiles: string[]) {
  const fileArgs = composeFiles.flatMap((file) => ["-f", file]);

  await execFileAsync(
    "docker",
    [
      "compose",
      "-p",
      COMPOSE_PROJECT,
      ...fileArgs,
      "up",
      "-d",
      "--force-recreate",
      "--no-deps",
      "backend",
    ],
    { timeout: 5 * 60_000 },
  );
  await waitForBackend();
}

export async function resetE2eAppState() {
  await execFileAsync(
    "docker",
    ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, "down", "--remove-orphans"],
    { timeout: 5 * 60_000 },
  );

  try {
    await execFileAsync("docker", ["volume", "rm", `${COMPOSE_PROJECT}_app-data`], {
      timeout: 60_000,
    });
  } catch {
    // why: The first reset may run before Docker has created the named app-data volume.
  }

  await execFileAsync(
    "docker",
    ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, "up", "--build", "-d"],
    { timeout: 20 * 60_000 },
  );
  await waitForBackend();
}

export async function recreateBackendUnreachable() {
  await recreateBackend([COMPOSE_FILE, OVERRIDE_FILE]);
}

export async function recreateBackendReachable() {
  await recreateBackend([COMPOSE_FILE]);
}
