---
title: Quick start
---

# Quick Start

## 1. Configure the environment file

Copy the example environment file:

```shell
cp .env.example .env
```

Fill in with appropriate values.

## 2. Start the application

### Option 1: Run as a Packaged Application

Start Docker Desktop.

Then, build and start the application:

```shell
task app:start
```

Open `http://localhost:8080`.

#### Other Commands

```shell
# Rebuild the image and restart the application
task app:rebuild

# Stop the application
task app:stop
```

### Option 2: Run Locally

Runs the backend and frontend in separate terminals.

Install the [Node.js](https://nodejs.org/en/download) version in `frontend/.node-version`.

Install the [pnpm](https://pnpm.io/installation) version in `frontend/package.json`.

Install the [uv](https://docs.astral.sh/uv/getting-started/installation/) version pinned in `.github/workflows/ci.yml`.

Run `task install` from the repository root.

In the backend terminal, start Uvicorn:

```shell
cd backend && uv run uvicorn project_name.main:app --reload --host 127.0.0.1 --port 8000
```

In the frontend terminal, choose one mode:

#### Development (Hot Reload)

```shell
cd frontend && pnpm run dev
```

Open the URL shown in the terminal (default `http://localhost:5173`).

#### Preview (Built Frontend)

```shell
cd frontend && pnpm run build && pnpm run preview
```

Open the URL shown in the terminal (default `http://localhost:4173`).

## Application URLs and Ports

Each run mode uses a different port:

| Context              | Address                           | Purpose                                    |
| -------------------- | --------------------------------- | ------------------------------------------ |
| Packaged application | `http://localhost:8080`           | Browser URL after running `task app:start` |
| Frontend development | `http://localhost:5173` (default) | Vite development server                    |
| Frontend preview     | `http://localhost:4173` (default) | Vite preview server                        |
| Backend development  | `http://127.0.0.1:8000`           | FastAPI API used by the Vite proxy         |
| Backend container    | `0.0.0.0:8000`                    | Uvicorn listening address inside Docker    |

- Use `localhost` for browser-facing URLs.
- Vite uses the next available port if its default port is in use.
- Bind host services and automated tests to `127.0.0.1` so they remain local to the computer and use IPv4 consistently.
- `0.0.0.0` is only a listening address inside the container; do not use it as a browser URL.
