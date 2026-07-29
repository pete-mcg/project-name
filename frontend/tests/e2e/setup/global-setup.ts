import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const COMPOSE_PROJECT = "project-name-e2e";
const COMPOSE_FILE = "../docker-compose.yml";

async function runDockerCompose(args: string[]) {
  await execFileAsync("docker", ["compose", "-p", COMPOSE_PROJECT, "-f", COMPOSE_FILE, ...args], {
    timeout: 10 * 60_000,
  });
}

export default async function globalSetup() {
  await runDockerCompose(["down", "-v", "--remove-orphans"]);
  await runDockerCompose(["up", "--build", "-d", "--wait"]);
}
