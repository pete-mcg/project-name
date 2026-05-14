# Phase 0 — Foundation (Walking Skeleton)

**Goal:** Stand up the smallest end-to-end slice of the stack — backend serves a health endpoint, frontend renders a page that calls it, Ollama runs as a service with required models pulled, SQLite and ChromaDB are reachable — all under `docker compose`. No product features. Every later phase assumes this skeleton works.

**Phase done:** Fresh clone, `docker compose up`, frontend in a browser shows a "backend healthy" indicator proving the API call round-trips. Backend tests pass. Frontend tests pass. Linters pass. Required Ollama models (`phi3:mini`, `all-minilm:22m`) available in the running Ollama service.

> You have access to the `shadcn` skill, which you should use for `shacn` tasks.
> You have access to the `playwright-cli` skill, which you should use for `playwright` tasks. You must spawn a subagent if using this `playwright` tool, to avoid context pollution.

---

### T0.1 — Backend scaffold: monorepo skeleton + FastAPI clean-arch + health endpoint
- **User stories covered:** none (foundation)
- **Acceptance criteria covered:** none directly
- **Depends on:** — (first task)
- **Inputs:** clean repo containing only `.task/` and `.claude/`.
- **Outputs:**
  - Top-level dirs: `backend/`, `frontend/`, `docker/`. Root `.gitignore` covering Python, Node, Docker, IDE, OS noise. Root `README.md` with a one-paragraph project description and a "structure" section.
  - `backend/pyproject.toml` managed by **uv**, declaring runtime deps (FastAPI, Uvicorn, Pydantic) and dev deps (pytest, pytest-asyncio, httpx for test client, ruff).
  - `backend/uv.lock` committed.
  - Source layout:
    ```
    backend/src/local_rag/
      api/        (FastAPI routers & schemas)
      application/
      domain/
      infrastructure/
      main.py     (uvicorn entrypoint, wires everything)
    backend/tests/
      unit/
      integration/
    ```
  - `GET /health` returns `{ "status": "ok" }`.
  - Ruff config (format + lint) in `pyproject.toml`.
  - `pytest` configured; one passing unit test plus one integration test hitting `/health` via `httpx.AsyncClient`.
- **TDD notes:** Write the `/health` integration test first; it must fail before implementation.
- **Verification:** From `backend/`:
  - [x] `uv sync && uv run pytest` green
  - [x] `uv run ruff check . && uv run ruff format --check .` green
  - [x] `uv run uvicorn local_rag.main:app --port 8000` serves `/health`
- **Out of scope:** SQLite, ChromaDB, Ollama wiring, any domain code, Docker.
- **Task complete:** [x]

---

### T0.2 — Frontend scaffold A: Vite + React 19 + TS strict + FSD layout + Vitest
- **User stories covered:** none (foundation)
- **Acceptance criteria covered:** none directly
- **Depends on:** T0.1 (needs `/health` to call against)
- **Inputs:** monorepo with empty `frontend/`.
- **Outputs:**
  - Vite 7 + React 19 + TypeScript 5 strict project under `frontend/`.
  - FSD skeleton under `frontend/src/`: `app/`, `pages/`, `widgets/`, `features/`, `entities/`, `shared/` (each with a placeholder `index.ts` exporting nothing).
  - Oxlint + Oxfmt configured.
  - Vitest configured with one passing component test.
  - A home page that calls `GET /health` via a typed API client in `shared/api/` whose response is validated with **Zod**, and displays "Backend: ok" / "Backend: unreachable".
  - Vite dev server proxies API calls to the backend.
- **TDD notes:** Vitest test asserts the home page renders "Backend: ok" when the API client returns success (mock the client). A second test asserts the "unreachable" state.
- **Verification:**
  - [x] `npm install && npm run dev` serves the page
  - [x] With backend running, page shows "Backend: ok"
  - [x] `npm test` green
  - [x] `npx oxlint && npx oxfmt --check` green
- **Out of scope:** Tailwind, shadcn, lucide, Playwright (next task), Docker (T0.5).
- **Task complete:** [x]

---

### T0.3 — Frontend scaffold B: Tailwind 4 + shadcn/ui + lucide + Playwright
- **User stories covered:** none (foundation)
- **Acceptance criteria covered:** none directly
- **Depends on:** T0.2
- **Inputs:** working frontend scaffold.
- **Outputs:**
  - Tailwind CSS 4 configured and applied to the home page so it visibly uses Tailwind classes.
  - shadcn/ui initialised; one shadcn primitive (e.g. `Button`) on the home page as a smoke test.
  - `lucide-react` installed; one icon rendered.
  - Playwright configured with a smoke spec that loads the home page and asserts "Backend: ok" or "Backend: unreachable" is visible.
- **TDD notes:** Write the Playwright smoke spec first; it must fail until the dev server is wired up.
- **Verification:**
  - [x] `npm test` green (Vitest)
  - [x] `npx playwright test` green (against a backend or stubbed `/health`)
  - [x] `npx oxlint && npx oxfmt --check` green
- **Out of scope:** product UI, Docker.
- **Task complete:** [x]

---

### T0.4 — SQLite + ChromaDB infrastructure bootstrap
- **User stories covered:** none directly; foundation for EPIC-001/003
- **Acceptance criteria covered:** none directly
- **Depends on:** T0.1
- **Inputs:** backend scaffold.
- **Outputs:**
  - `backend/src/local_rag/infrastructure/db/` with:
    - SQLite connection / session factory bound to a configurable database path (default: `/data/app.db` inside the container, mounted to a host volume).
    - Schema-migration mechanism. Requirement: schema changes are versioned, repeatable, run automatically on app start. Implementer chooses the tool; a small dependency such as Alembic or yoyo-migrations is permitted and does not count as a tech-stack violation. Initial migration creates only a migrations-tracking table; domain tables are added by later tasks in their own migrations.
  - `backend/src/local_rag/infrastructure/vector/` with a ChromaDB client wrapper exposing a typed interface (port defined in `application/`).
  - App start-up logic runs pending SQLite migrations, connects to (or initialises) the Chroma persistence directory (default: `/data/chroma`), logs success / failure clearly.
  - Integration test boots the app against a temp directory, asserts the SQLite file is created, the migration tracking table exists, and a round-trip add/query against an isolated Chroma collection works.
- **TDD notes:** Write the integration test first. Use a temp dir, not the default location.
- **Verification:**
  - [x] `uv run pytest tests/integration` green
- **Out of scope:** domain tables, embedding logic (Phase 1), Docker volume wiring (T0.5).
- **Task complete:** [x]

---

### T0.5 — Docker Compose stack + Ollama model bootstrap
- **User stories covered:** enables EPIC-004 (Ollama as a service)
- **Acceptance criteria covered:** none directly; supports the following by making Ollama reachable in dev and the models available for Phases 1 & 2:
  - AC-004-002-001 (unhappy_path) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - (also makes `phi3:mini` and `all-minilm:22m` available for downstream phases.)
- **Depends on:** T0.3, T0.4
- **Inputs:** working backend (with DB infra) and frontend scaffolds.
- **Outputs:**
  - `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`.
  - `docker/docker-compose.yml` at root, runnable as `docker compose -f docker/docker-compose.yml up`, with services:
    - `backend` — built from backend Dockerfile, exposes its port, reads env from `.env`, mounts a host volume at `/data` for SQLite + Chroma persistence.
    - `frontend` — built from frontend Dockerfile, serves the dev or built UI, proxies API calls to `backend`.
    - `ollama` — official image, persists models in a named volume.
    - `ollama-bootstrap` (or equivalent compose mechanism — `depends_on` init container, or healthcheck-gated entrypoint) pulls `phi3:mini` and `all-minilm:22m` before `backend` is considered healthy. Mechanism is implementer's choice; testable requirement: a fresh `docker compose up` on a machine that has never pulled these models leaves them available in the `ollama` service.
  - Documented bind-mount pattern for user document folders into the `backend` container, with a placeholder `./sample-docs/` directory containing one tiny text file so the wiring is visible.
  - `.env.example` at root listing required env vars.
  - Root `README.md` updated with the one-liner: `docker compose -f docker/docker-compose.yml up`, plus a note that the first run pulls model weights (~GBs) and takes several minutes.
- **TDD notes:** No code-level tests. Verification is the test.
- **Verification:**
  - [x] `docker compose -f docker/docker-compose.yml up -d` on a fresh machine eventually reports all services healthy
  - [x] `docker compose exec ollama ollama list` shows both models
  - [x] Frontend URL renders the home page and shows "Backend: ok"
  - [x] `docker compose ps` shows no restarting containers
  - [x] SQLite + Chroma data survives `docker compose down && docker compose up`
- **Out of scope:** production-hardening, multi-stage frontend image optimisation.
- **Task complete:** [x]

#### T0.5 — Detailed Plan

> Scaffolding task. No TDD (conventions §3). Verification block = bar. Follow steps in order; check each box as done.

##### 1. Pre-flight
- [x] Confirm cwd = repo root `C:\Users\petemcg\Downloads\repos\local-rag`.
- [x] `docker --version` + `docker compose version` → both present. If not → STOP, surface to user.
- [x] Re-read T0.4 handover (PROGRESS): `LOCAL_RAG_DATA_DIR` env var, defaults `/data`, lifespan creates `app.db` + `chroma/` on start.
- [x] No new tech-stack additions. Only Docker + official `ollama/ollama` image + `python:3.12-slim` + `node:20-alpine` base images.

##### 2. Repo layout additions (create empty placeholders first)
- [x] `docker/backend.Dockerfile`
- [x] `docker/frontend.Dockerfile`
- [x] `docker/docker-compose.yml`
- [x] `docker/.dockerignore.backend` (optional but recommended; or per-context `.dockerignore`)
- [x] `docker/.dockerignore.frontend`
- [x] `.env.example` (repo root)
- [x] `sample-docs/hello.txt` (one-liner: `Sample document — replace with your folders.`)
- [x] Update root `.gitignore` to ignore `.env` (NOT `.env.example`).

##### 3. `.env.example` (repo root)
Required vars (downstream consumers may add more in later phases):

```dotenv
# Host path mounted into backend at /data (SQLite + Chroma persistence).
# Use a docker named volume by default; override if you want host-visible files.
LOCAL_RAG_DATA_DIR=/data

# Backend → Ollama base URL inside the compose network.
LOCAL_RAG_OLLAMA_BASE_URL=http://ollama:11434

# Models that ollama-bootstrap pulls before backend starts.
OLLAMA_CHAT_MODEL=phi3:mini
OLLAMA_EMBED_MODEL=all-minilm:22m

# Host-side bind mount root for user document folders (read-only into backend).
DOCS_HOST_DIR=./sample-docs

# Vite dev server inside frontend container proxies /api → backend.
VITE_PROXY_TARGET=http://backend:8000
```

##### 4. Frontend `vite.config.ts` — make proxy + host container-aware
Edit `frontend/vite.config.ts`:
- [x] Read `process.env.VITE_PROXY_TARGET ?? "http://localhost:8000"` for proxy `target`.
- [x] Add `server.host: true` (bind 0.0.0.0 so port is reachable from outside container).
- [x] Keep `server.port: 5173` and existing `/api` rewrite intact.
- [x] Verify `npm run dev` still works locally (default target unchanged).
- [x] Re-run oxlint + oxfmt --check.

##### 5. Backend Dockerfile (`docker/backend.Dockerfile`)
- [x] Base: `python:3.12-slim` (project pins `>=3.12`; slim is small + glibc, fine for chromadb wheels).
- [x] Install `curl` (HEALTHCHECK) + `ca-certificates`; clean apt lists.
- [x] Install `uv`: `pip install --no-cache-dir uv` (simplest; avoids curl install script).
- [x] `WORKDIR /app`.
- [x] Copy `backend/pyproject.toml backend/uv.lock` first → `uv sync --frozen --no-dev` (cache layer).
- [x] Copy `backend/src ./src`, `backend/README.md` if present.
- [x] `ENV PYTHONUNBUFFERED=1 LOCAL_RAG_DATA_DIR=/data PATH="/app/.venv/bin:$PATH"`.
- [x] `EXPOSE 8000`.
- [x] `HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=10 CMD curl -fsS http://localhost:8000/health || exit 1`.
- [x] `CMD ["uvicorn", "local_rag.main:app", "--host", "0.0.0.0", "--port", "8000"]` (or `uv run …` — pick one consistently).
- [x] Build context will be repo root; copy paths must be prefixed `backend/…`.

##### 6. Frontend Dockerfile (`docker/frontend.Dockerfile`)
Dev-mode image (out-of-scope: multi-stage build optimisation).
- [x] Base: `node:20-alpine`.
- [x] `WORKDIR /app`.
- [x] Copy `frontend/package.json frontend/package-lock.json` → `npm ci`.
- [x] Copy `frontend/.` to `.`.
- [x] `ENV VITE_PROXY_TARGET=http://backend:8000`.
- [x] `EXPOSE 5173`.
- [x] `CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]`.

##### 7. `.dockerignore` files
Per-context dockerignore. Compose builds use repo root context, so place at repo root **per-Dockerfile** via Compose's `additional_contexts` OR a single repo-root `.dockerignore`. Simplest: single root `.dockerignore` excluding things both builds skip.

Root `.dockerignore`:
```
.git
.task
.claude
**/__pycache__
**/.pytest_cache
**/.ruff_cache
**/node_modules
frontend/dist
frontend/test-results
frontend/playwright-report
backend/.venv
backend/.devdata
backend/data
backend/.chroma
sample-docs
.env
```
(`sample-docs` excluded from build context — it's mounted at runtime, not baked.)

##### 8. `docker/docker-compose.yml`
Place at `docker/docker-compose.yml`. Build contexts use `..` (repo root) so Dockerfiles can `COPY backend/...` / `COPY frontend/...`.

```yaml
name: local-rag

services:
  ollama:
    image: ollama/ollama:latest
    container_name: local-rag-ollama
    volumes:
      - ollama-models:/root/.ollama
    ports:
      - "11434:11434"
    healthcheck:
      test: ["CMD-SHELL", "ollama list >/dev/null 2>&1 || exit 1"]
      interval: 5s
      timeout: 3s
      retries: 30
      start_period: 5s
    restart: unless-stopped

  ollama-bootstrap:
    image: ollama/ollama:latest
    container_name: local-rag-ollama-bootstrap
    depends_on:
      ollama:
        condition: service_healthy
    environment:
      OLLAMA_HOST: http://ollama:11434
      OLLAMA_CHAT_MODEL: ${OLLAMA_CHAT_MODEL:-phi3:mini}
      OLLAMA_EMBED_MODEL: ${OLLAMA_EMBED_MODEL:-all-minilm:22m}
    entrypoint: ["/bin/sh", "-c"]
    command: >
      "ollama pull $${OLLAMA_CHAT_MODEL} &&
       ollama pull $${OLLAMA_EMBED_MODEL} &&
       echo 'models ready'"
    restart: "no"

  backend:
    build:
      context: ..
      dockerfile: docker/backend.Dockerfile
    container_name: local-rag-backend
    env_file:
      - ../.env
    environment:
      LOCAL_RAG_DATA_DIR: /data
      LOCAL_RAG_OLLAMA_BASE_URL: http://ollama:11434
    volumes:
      - app-data:/data
      - ${DOCS_HOST_DIR:-../sample-docs}:/docs/sample:ro
    ports:
      - "8000:8000"
    depends_on:
      ollama-bootstrap:
        condition: service_completed_successfully
    healthcheck:
      test: ["CMD-SHELL", "curl -fsS http://localhost:8000/health || exit 1"]
      interval: 5s
      timeout: 3s
      retries: 20
      start_period: 15s
    restart: unless-stopped

  frontend:
    build:
      context: ..
      dockerfile: docker/frontend.Dockerfile
    container_name: local-rag-frontend
    environment:
      VITE_PROXY_TARGET: http://backend:8000
    ports:
      - "5173:5173"
    depends_on:
      backend:
        condition: service_healthy
    restart: unless-stopped

volumes:
  ollama-models:
  app-data:
```

Notes:
- `$${VAR}` escapes compose interpolation so the shell inside `ollama-bootstrap` resolves it.
- `service_completed_successfully` on `ollama-bootstrap` enforces "backend healthy ⇒ models present" (AC for the task).
- `app-data` named volume → SQLite + Chroma survive `down`/`up`. Don't use `down -v` in verify.
- `../.env` is relative to `docker/`; `.env.example` user copies to `.env` at repo root.
- Backend's `env_file` requires `.env` to exist; if missing, compose errors. Either (a) document the user must `cp .env.example .env`, or (b) make `env_file` optional via `required: false`. Pick (a) — explicit is better; document in README step 10.

##### 9. `sample-docs/` placeholder
- [x] Create dir.
- [x] `sample-docs/hello.txt` with one line: `Sample document — replace with your own files.`
- [x] Confirm root `.gitignore` does NOT exclude `sample-docs/` (it must commit).

##### 10. README update (repo root)
Append a "Quickstart" section (or extend existing) with:
- [x] `cp .env.example .env`
- [x] `docker compose -f docker/docker-compose.yml up -d`
- [x] Note: **first run pulls model weights (~2–3 GB) and takes several minutes; subsequent runs are fast.**
- [x] Open `http://localhost:5173` → should show "Backend: ok".
- [x] Document bind-mount pattern: edit `DOCS_HOST_DIR` in `.env` to point to a host folder (defaults to `./sample-docs`); backend sees it at `/docs/sample`.

##### 11. Local build smoke (before declaring done)
- [x] `docker compose -f docker/docker-compose.yml build` → all four contexts build without error.
- [x] `docker compose -f docker/docker-compose.yml up -d`
- [x] `docker compose -f docker/docker-compose.yml ps` → no `restarting` states (after first ~2 min while models pull).
- [x] `docker compose -f docker/docker-compose.yml logs ollama-bootstrap` → both `pulling manifest` lines + `models ready`.
- [x] `docker compose -f docker/docker-compose.yml exec ollama ollama list` → rows for `phi3:mini` and `all-minilm:22m`.
- [x] `curl http://localhost:8000/health` → `{"status":"ok"}`.
- [x] Browser `http://localhost:5173` → renders "Backend: ok".
- [x] Persistence: `docker compose -f docker/docker-compose.yml down` (NOT `-v`) → `docker compose … up -d` → `docker compose exec backend ls /data` shows `app.db` + `chroma/`.

##### 12. DoD sweep (conventions §7)
- [x] Backend `uv run pytest` still green (no source change should affect it, but confirm).
- [x] Frontend `npm test` still green (vite.config edit may impact vitest — re-run).
- [x] Backend `uv run ruff check . && uv run ruff format --check .` clean.
- [x] Frontend `npx oxlint && npx oxfmt --check` clean.
- [x] `docker compose … up` healthy (now applicable per §7.5).
- [x] Tick every box in T0.5 Verification block + this Detailed Plan + `**Task complete:** [x]`.

##### 13. Progress note
- [x] Append T0.5 session entry to `.task/progress/PROGRESS.md` in full caveman per template at top of that file.

##### Out-of-scope reminders (do NOT do here)
- No Ollama client code in `backend/` (EPIC-004, later phase).
- No production multi-stage frontend build.
- No Taskfile / CI — that's T0.6.
- No new domain tables / migrations.

---

### T0.6 — Task runner + CI baseline
- **User stories covered:** none (foundation)
- **Acceptance criteria covered:** none directly
- **Depends on:** T0.3, T0.5
- **Inputs:** working backend + frontend + compose.
- **Outputs:**
  - Root task-runner file (Taskfile) with targets: `install`, `lint`, `test`, `up`, `down`, `compose-smoke` (brings the stack up, waits for health, hits `/health` via the frontend's proxy, tears down).
  - CI workflow (GitHub Actions, single workflow) runs `lint` and `test` for both backend and frontend on push/PR. CI does NOT run `compose-smoke` (Docker-in-CI is out of scope); the target exists for local pre-commit use.
  - Root `README.md` updated with the task-runner targets.
- **TDD notes:** Not applicable.
- **Verification:**
  - [ ] `task test` runs both suites locally and exits 0
  - [ ] CI workflow lints/yaml-validates cleanly
  - [ ] `task compose-smoke` succeeds locally
- **Out of scope:** release automation, container publishing, coverage gating.
- **Task complete:** [ ]

---

## Phase 0 exit criteria

- All six tasks done per the conventions DoD.
- `docker compose up` brings the full stack healthy, both required Ollama models available, homepage proves the round-trip.
- Repo is ready for product feature work in Phase 1.
