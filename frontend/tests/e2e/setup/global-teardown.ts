import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const COMPOSE_ENV_FILE = ".env.e2e";
const COMPOSE_PROJECT = "project-name-e2e";
const COMPOSE_FILE = "../docker-compose.yml";
const TEARDOWN_TIMEOUT_MS = 300_000;

export default async function globalTeardown() {
  await execFileAsync(
    "docker",
    ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, "down", "-v", "--remove-orphans"],
    {
      env: {
        // eslint-disable-next-line @typescript-eslint/naming-convention -- why: Docker Compose reads this environment variable name.
        COMPOSE_ENV_FILE,
        ...process.env,
      },
      timeout: TEARDOWN_TIMEOUT_MS,
    },
  );
}
