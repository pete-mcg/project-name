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

#### T0.6 — Detailed Plan

> Scope reminder: pure scaffolding (Taskfile + CI YAML + README). Conventions §3 says TDD doesn't apply to non-behaviour scaffolding — Verification block is the bar. No new runtime code, no API changes, no schema changes.

##### Step 1 — Pre-flight read
- [ ] Re-read T0.6 block (this section's parent).
- [ ] Re-read conventions §2 (tech-stack), §7 (DoD), §10 (commits).
- [ ] Confirm `Taskfile` here means **go-task** (`taskfile.dev`) — it is the de-facto "Taskfile" referenced in mixed-OS repos and matches the plan's `task test` / `task compose-smoke` invocation syntax. Not `make`, not `just`. Document the choice in commit body if challenged.

##### Step 2 — Decide & document task-runner tool
- [ ] Tool: **go-task** (`Taskfile.yml` at repo root).
- [ ] Add a short "Prerequisites" note in `README.md` later (Step 7) telling users to install go-task via their package manager (`winget install Task.Task`, `brew install go-task/tap/go-task`, etc.). Don't pin a version — go-task is stable on the v3 schema.

##### Step 3 — Author `Taskfile.yml` (repo root)
- [ ] Create `Taskfile.yml` at repo root with `version: '3'`.
- [ ] Define `vars`: `COMPOSE_FILE: docker/docker-compose.yml`, `BACKEND_DIR: backend`, `FRONTEND_DIR: frontend`.
- [ ] Targets (each `desc:`, each `cmds:` list):
  - `install` — runs `uv sync` in `{{.BACKEND_DIR}}` and `npm ci` in `{{.FRONTEND_DIR}}` (use `dir:` per cmd or `dir:` on task).
  - `lint` — depends on `lint:backend` and `lint:frontend` (use `deps:` or `cmds:` with `task:` references).
  - `lint:backend` — `uv run ruff check .` then `uv run ruff format --check .` (dir: `backend`).
  - `lint:frontend` — `npx oxlint` then `npx oxfmt --check` (dir: `frontend`).
  - `test` — depends on `test:backend` and `test:frontend`.
  - `test:backend` — `uv run pytest` (dir: `backend`).
  - `test:frontend` — `npm test -- --run` (dir: `frontend`; `--run` forces non-watch in Vitest).
  - `up` — `docker compose -f {{.COMPOSE_FILE}} up -d`.
  - `down` — `docker compose -f {{.COMPOSE_FILE}} down`.
  - `compose-smoke` — see Step 4 (cross-platform shell logic). Mark `silent: false`.
- [ ] Keep target names lowercase + colon-namespaced (`lint:backend`) — matches go-task idiom.

##### Step 4 — `compose-smoke` target (cross-platform)
- [ ] Sequence inside one `cmds:` list:
  1. `docker compose -f {{.COMPOSE_FILE}} up -d --wait` — `--wait` blocks until all healthchecks pass (built into compose v2; avoids hand-rolled polling). Combined with `ollama-bootstrap`'s `service_completed_successfully` gate this is sufficient.
  2. Hit health via the frontend proxy: `curl -fsS http://localhost:5173/api/health` (the `-f` flag exit-1s on non-2xx, satisfying "hits `/health` via the frontend's proxy").
  3. Always tear down via `defer:` block: `docker compose -f {{.COMPOSE_FILE}} down`. go-task `defer:` runs even on cmd failure → "tears down" requirement holds whether smoke passed or not.
- [ ] Do **not** add `-v` to the down (would nuke volumes — handover note from T0.5).
- [ ] If `curl` absence on Windows is a risk, use `docker compose run --rm backend curl -fsS http://frontend:5173/api/health` instead — runs curl inside the backend image which already has curl (T0.5 Dockerfile installed it). Pick this variant for portability.

##### Step 5 — GitHub Actions workflow
- [ ] Create `.github/workflows/ci.yml`. Single workflow as plan dictates.
- [ ] Triggers: `on: { push: { branches: [main] }, pull_request: {} }`.
- [ ] Two jobs running in parallel (no `needs:` between them):
  - `backend`:
    - `runs-on: ubuntu-latest`
    - steps: `actions/checkout@v4`, `astral-sh/setup-uv@v3` (with `enable-cache: true`), `uv sync` in `backend/`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest`.
    - Use `working-directory: backend` at step level or job-level `defaults.run.working-directory`.
  - `frontend`:
    - `runs-on: ubuntu-latest`
    - steps: `actions/checkout@v4`, `actions/setup-node@v4` (with `node-version: 20`, `cache: npm`, `cache-dependency-path: frontend/package-lock.json`), `npm ci`, `npx oxlint`, `npx oxfmt --check`, `npm test -- --run`.
    - `defaults.run.working-directory: frontend`.
- [ ] Do **NOT** add a compose / docker job — plan explicit: "CI does NOT run `compose-smoke`".
- [ ] Do **NOT** add Playwright step — E2E is per-epic in later phases (conventions §3).
- [ ] Pin all third-party actions to a major tag (`@v4`, `@v3`) — fine for OSS, avoids SHA noise.

##### Step 6 — Validate YAML and Taskfile locally
- [ ] `task --list` (or `task -l`) prints all targets without parse error.
- [ ] `task lint` exits 0 (both backend + frontend already known clean from T0.5 handover).
- [ ] `task test` exits 0 (backend 3/3, frontend 3/3 per handovers).
- [ ] `task compose-smoke` exits 0 end-to-end. NB: first run is slow because of model pulls (≈3-5 min); rerun after warm to confirm fast path.
- [ ] Workflow YAML lint: `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` exits 0 (or any YAML validator at hand). If `actionlint` is available, run it; otherwise YAML parse is enough — the plan says "lints/yaml-validates cleanly" which the GH Actions schema enforces on push anyway.

##### Step 7 — README update
- [ ] Append a `## Development` section to `README.md` documenting:
  - Prerequisite: install go-task (one-liners for Windows winget / macOS brew / Linux package manager).
  - Target reference table or bullet list: `task install`, `task lint`, `task test`, `task up`, `task down`, `task compose-smoke` — one-line description each.
  - Note that `compose-smoke` is local-only (CI does not run it).
- [ ] Keep existing Quickstart and User document folders sections untouched.

##### Step 8 — Definition of Done check (conventions §7)
- [ ] §7.1 — AC test coverage: N/A, task has no user stories (Verification block is the bar).
- [ ] §7.2 — `uv run pytest` from `backend/` green.
- [ ] §7.3 — `npm test -- --run` from `frontend/` green.
- [ ] §7.4 — `uv run ruff check . && uv run ruff format --check .` clean; `npx oxlint && npx oxfmt --check` clean.
- [ ] §7.5 — `docker compose -f docker/docker-compose.yml up -d --wait` healthy. (Re-asserted by `task compose-smoke`.)
- [ ] §7.6 — Spot-check `/health` round-trip via frontend proxy still works (covered by smoke).
- [ ] §7.7 — All three Verification checkboxes in the T0.6 block above tick.
- [ ] §7.8 — No leftover TODOs, no commented-out blocks, no inline comments unless *why*-only.

##### Step 9 — Tick checkboxes and write PROGRESS
- [ ] Tick the three Verification boxes in the T0.6 block.
- [ ] Tick `**Task complete:** [x]`.
- [ ] Append `# 2026-05-15 — T0.6 — Agent Session 6` block to `.task/progress/PROGRESS.md` in caveman (per file header rule). Capture: tool choice (go-task), `--wait` decision, why CI omits compose, dockerised-curl trick for smoke portability.

##### Step 10 — Commit (only on user request)
- [ ] Commit message template: `feat(infra): task T0.6 | taskfile + CI baseline.`
- [ ] Do **not** push, do **not** open PR unless asked.

##### Out-of-scope guards (per task block)
- No release automation, container publishing, or coverage gating. If tempted, stop — belongs to later phases.
- No Playwright in CI (epic-final task owns E2E).
- No Docker-in-CI job.

---

## Phase 0 exit criteria

- All six tasks done per the conventions DoD.
- `docker compose up` brings the full stack healthy, both required Ollama models available, homepage proves the round-trip.
- Repo is ready for product feature work in Phase 1.
