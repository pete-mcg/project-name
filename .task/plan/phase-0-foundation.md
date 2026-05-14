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
  - [ ] `docker compose -f docker/docker-compose.yml up -d` on a fresh machine eventually reports all services healthy
  - [ ] `docker compose exec ollama ollama list` shows both models
  - [ ] Frontend URL renders the home page and shows "Backend: ok"
  - [ ] `docker compose ps` shows no restarting containers
  - [ ] SQLite + Chroma data survives `docker compose down && docker compose up`
- **Out of scope:** production-hardening, multi-stage frontend image optimisation.
- **Task complete:** [ ]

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
  - [ ] `make test` (or `just test`) runs both suites locally and exits 0
  - [ ] CI workflow lints/yaml-validates cleanly
  - [ ] `make compose-smoke` succeeds locally
- **Out of scope:** release automation, container publishing, coverage gating.
- **Task complete:** [ ]

---

## Phase 0 exit criteria

- All six tasks done per the conventions DoD.
- `docker compose up` brings the full stack healthy, both required Ollama models available, homepage proves the round-trip.
- Repo is ready for product feature work in Phase 1.
