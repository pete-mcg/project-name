---
title: Local development
---

# Local Development

The packaged application and source development servers use different ports:

| Context | Address | Purpose |
| --- | --- | --- |
| Packaged application | `http://localhost:8080` | Browser URL after running `task up` |
| Frontend development | `http://localhost:5173` | Vite development server |
| Backend development | `http://127.0.0.1:8000` | FastAPI API used by the Vite proxy |
| Backend container | `0.0.0.0:8000` | Uvicorn listening address inside Docker |
| Ollama container | `http://ollama:11434` | Compose service address used by the backend |

Use `localhost` for browser-facing URLs. Bind host services and automated tests to
`127.0.0.1` so they remain local to the computer and use IPv4 consistently.
`0.0.0.0` is only a listening address inside the backend container; do not use it
as a browser URL.

## Packaged Application

Use Docker Compose when you want to run the application as a user would:

```shell
cp .env.example .env
task up
```

Open `http://localhost:8080`. The container serves both the built frontend and the
API on this single origin. Compose maps host port `8080` to backend container port
`8000`.

## Source Development

For frontend hot reload, run the backend and frontend in separate terminals.
Start Ollama on the host before starting the backend.

In the backend terminal, configure host-appropriate paths and start Uvicorn:

=== "PowerShell"

    ```powershell
    cd backend
    $env:LOCAL_RAG_DATA_DIR=".devdata"
    $env:LOCAL_RAG_OLLAMA_BASE_URL="http://127.0.0.1:11434"
    uv run uvicorn local_rag.main:app --reload --host 127.0.0.1 --port 8000
    ```

=== "sh"

    ```shell
    cd backend
    export LOCAL_RAG_DATA_DIR=.devdata
    export LOCAL_RAG_OLLAMA_BASE_URL=http://127.0.0.1:11434
    uv run uvicorn local_rag.main:app --reload --host 127.0.0.1 --port 8000
    ```

In the frontend terminal, start Vite:

```shell
cd frontend
npm run dev
```

Open `http://localhost:5173`. Vite forwards `/api` requests to
`http://127.0.0.1:8000`, so browser requests remain same-origin during
development.
