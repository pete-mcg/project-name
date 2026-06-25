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

The local CI-equivalent check also builds the frontend, builds the container image, and builds the docs:

```bash
task ci
```
