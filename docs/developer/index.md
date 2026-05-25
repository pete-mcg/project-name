# Developer guide

This guide describes the local-rag codebase and development workflows.

The backend is a FastAPI service organized with Clean Architecture. The frontend is a React and TypeScript app organized with Feature-Sliced Design. Docker Compose runs the full local stack, including Ollama, ChromaDB-backed storage paths, and the single app container that serves both the API and built UI.

Common commands:

```bash
task install
task lint
task test
task compose-smoke
```

Documentation commands:

```bash
task docs:generate
task docs:build
task docs:check
```
