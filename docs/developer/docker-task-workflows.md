# Docker and task workflows

The Docker Compose file is `docker/docker-compose.yml`.

Prefer the Taskfile wrappers:

```bash
task up
task down
task rebuild
task reset
task compose-smoke
```

The wrappers include the correct compose file path and `.env` file. If you use Docker Compose directly, pass `-f docker/docker-compose.yml`.

The frontend bundle is baked into its Docker image. After pulling UI changes, rebuild the frontend image or run `task rebuild`.

`task reset` removes volumes and wipes local index/database state. Use it only when you want a clean local stack.
