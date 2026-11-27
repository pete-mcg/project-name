import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const COMPOSE_PROJECT = "project-name-e2e";
const COMPOSE_FILE = "../docker-compose.yml";
const SETUP_TIMEOUT_MS = 600_000;

async function runDockerCompose(args: string[]) {
  await execFileAsync("docker", ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, ...args], {
    timeout: SETUP_TIMEOUT_MS,
  });
}

export default async function globalSetup() {
  await runDockerCompose(["down", "-v", "--remove-orphans"]);
  await runDockerCompose(["up", "--build", "-d", "--wait"]);
}
