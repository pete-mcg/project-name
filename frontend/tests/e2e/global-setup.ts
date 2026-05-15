import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const COMPOSE_PROJECT = "local-rag-e2e";
const COMPOSE_FILE = "../docker/docker-compose.yml";

async function runDockerCompose(args: string[]) {
  await execFileAsync("docker", ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, ...args], {
    timeout: 20 * 60_000,
  });
}

async function waitForUrl(url: string, timeoutMs: number) {
  const deadline = Date.now() + timeoutMs;
  let lastError: unknown;

  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      if (res.ok) return;
      lastError = new Error(`${url} returned ${res.status}`);
    } catch (err) {
      lastError = err;
    }
    await new Promise((resolve) => setTimeout(resolve, 2_000));
  }

  throw lastError instanceof Error ? lastError : new Error(`Timed out waiting for ${url}`);
}

export default async function globalSetup() {
  // E2E owns compose lifecycle so SQLite/Chroma volumes start clean for every run.
  await runDockerCompose(["down", "-v", "--remove-orphans"]);
  await runDockerCompose(["up", "--build", "-d"]);

  // Ollama bootstrap can outlive container health on first model pull, so wait on HTTP surfaces.
  await waitForUrl("http://localhost:8000/health", 10 * 60_000);
  await waitForUrl("http://localhost:5173/", 2 * 60_000);
}
