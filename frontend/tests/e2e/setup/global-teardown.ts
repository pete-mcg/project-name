import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const COMPOSE_PROJECT = "project-name-e2e";
const COMPOSE_FILE = "../docker-compose.yml";
const TEARDOWN_TIMEOUT_MS = 300_000;

export default async function globalTeardown() {
  await execFileAsync(
    "docker",
    ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, "down", "-v", "--remove-orphans"],
    { timeout: TEARDOWN_TIMEOUT_MS },
  );
}
