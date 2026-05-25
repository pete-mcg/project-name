# Docker and task workflows

The Docker Compose file is the root `docker-compose.yml`. It builds the single root `Dockerfile`, which packages the FastAPI API and the built Vite UI into one app image.

Prefer the Taskfile wrappers:

```bash
task up
task down
task rebuild
task reset
task compose-smoke
```

The wrappers include `.env` explicitly. If you use Docker Compose directly from the repo root, run `docker compose up -d`.

The frontend bundle is baked into the app image. After pulling UI changes, rebuild the image or run `task rebuild`.

`task reset` removes volumes and wipes local index/database state. Use it only when you want a clean local stack.
