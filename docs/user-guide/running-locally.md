# Running locally

local-rag is intended to run from Docker Compose during normal use.

```bash
cp .env.example .env
task up
```

The app is available at `http://localhost:5173`.

The preferred task commands load `.env` explicitly for you. If you call Docker directly from the repo root, use:

```bash
docker compose up -d --build
```

## Stopping the stack

```bash
task down
```

This stops containers but keeps volumes. To wipe local index and database volumes, use `task reset`.
