# Testing

Run the full test suite from the repository root:

```bash
task test
```

Backend tests use pytest:

```bash
task test:backend
```

Frontend tests use Vitest:

```bash
task test:frontend
```

The project also has lint and architecture checks:

```bash
task lint
```

For a local full-stack smoke test, use:

```bash
task compose-smoke
```

The smoke task starts the Docker Compose stack with `--wait`, checks `/api/health` through the frontend proxy, and tears the stack down afterward.
