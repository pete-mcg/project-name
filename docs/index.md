# local-rag documentation

local-rag is a minimalist, lightweight RAG chatbot that runs fully on your machine. It indexes local folders, answers questions with a local Ollama model, and keeps conversations on local storage.

The documentation is split by audience:

- The user guide explains how to run the stack, add document folders, index content, ask questions, and interpret citations.
- The developer guide explains the backend Clean Architecture layers, the frontend Feature-Sliced Design layout, and the local workflows used by the project.
- The reference section is generated from the Python, TypeScript, and FastAPI sources during docs builds.

## Quickstart

Create a local environment file, start the stack, and open the browser UI:

```bash
cp .env.example .env
task up
```

Open `http://localhost:5173`. The first run pulls local model weights through Ollama, so it can take several minutes.

## Documentation commands

```bash
task docs:build
task docs:serve
```

`task docs:build` and `task docs:serve` generate the reference output before building or serving the site. Generated reference output lives under `docs/reference/frontend/` and `docs/reference/openapi.json`. Those files are build artifacts and are not committed.
