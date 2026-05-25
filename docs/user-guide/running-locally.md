# Running locally

local-rag is intended to run from Docker Compose during normal use.

```bash
cp .env.example .env
task up
```

The app is available at `http://localhost:5173`.

The preferred task commands wrap the compose file path for you. If you call Docker directly, include the compose file under `docker/`:

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

Do not run bare `docker compose up` from the repository root. There is no root-level compose file.

## Stopping the stack

```bash
task down
```

This stops containers but keeps volumes. To wipe local index and database volumes, use `task reset`.
