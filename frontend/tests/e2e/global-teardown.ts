import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const COMPOSE_PROJECT = "local-rag-e2e";
const COMPOSE_FILE = "../docker/docker-compose.yml";

export default async function globalTeardown() {
  await execFileAsync(
    "docker",
    ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, "down", "-v", "--remove-orphans"],
    { timeout: 5 * 60_000 },
  );
}
