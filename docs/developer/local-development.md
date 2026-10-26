---
title: Local development
---

# Local Development

The packaged application and source development servers use different ports:

| Context              | Address                 | Purpose                                 |
| -------------------- | ----------------------- | --------------------------------------- |
| Packaged application | `http://localhost:8080` | Browser URL after running `task up`     |
| Frontend development | `http://localhost:5173` | Vite development server                 |
| Backend development  | `http://127.0.0.1:8000` | FastAPI API used by the Vite proxy      |
| Backend container    | `0.0.0.0:8000`          | Uvicorn listening address inside Docker |

Use `localhost` for browser-facing URLs. Bind host services and automated tests to `127.0.0.1` so they remain local to the computer and use IPv4 consistently. `0.0.0.0` is only a listening address inside the container; do not use it as a browser URL.

## Packaged Application

Use Docker Compose to run the application as a user would:

```shell
cp .env.example .env
task up
```

Open `http://localhost:8080`. The single container serves the built frontend and the API from the same origin. Compose maps host port `8080` to backend container port `8000`.

## Source Development

Use Python 3.15 and a current version of uv for backend development.

For frontend hot reload, run the backend and frontend in separate terminals.

In the backend terminal, optionally override the greeting and start Uvicorn:

=== "PowerShell"

    ```powershell
    cd backend
    $env:PROJECT_NAME_GREETING="Hello from development!"
    uv run uvicorn project_name.main:app --reload --host 127.0.0.1 --port 8000
    ```

=== "sh"

    ```shell
    cd backend
    export PROJECT_NAME_GREETING="Hello from development!"
    uv run uvicorn project_name.main:app --reload --host 127.0.0.1 --port 8000
    ```

In the frontend terminal, start Vite:

```shell
cd frontend
npm run dev
```

Open `http://localhost:5173`. Vite forwards `/api` requests to `http://127.0.0.1:8000`, so browser requests remain same-origin during development.
