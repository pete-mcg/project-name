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
  - [ ] `uv run pytest tests/integration` green
- **Out of scope:** domain tables, embedding logic (Phase 1), Docker volume wiring (T0.5).
- **Task complete:** [ ]

#### T0.4 — Detailed Plan

Goal: bootstrap SQLite (with a versioned migration mechanism) and ChromaDB on app startup, behind a Clean-Architecture port, with an integration test driving them through real temp dirs.

**Library choices (lock these before coding):**
- **Migration tool:** `yoyo-migrations` — lightweight, SQL-file migrations, no ORM coupling. Alembic also permitted by the task but pulls SQLAlchemy which this project does not use. Pick yoyo.
- **Vector store client:** `chromadb` (`PersistentClient`).
- **Settings:** `pydantic-settings` — env-driven config for db/chroma paths.
- Add to `[project].dependencies` in `backend/pyproject.toml`: `chromadb>=0.5`, `yoyo-migrations>=8.2`, `pydantic-settings>=2.5`.

**Layering (Clean Arch):**
- `application/ports/vector_store.py` — `VectorStorePort` (Protocol) + small DTO types (`VectorRecord`, `QueryResult`). No infra imports.
- `infrastructure/config.py` — `Settings` (pydantic-settings) → `data_dir: Path`, `sqlite_path: Path`, `chroma_path: Path`. Env prefix `LOCAL_RAG_`. Factory `get_settings()` returns a fresh `Settings` (no lru_cache — tests need per-test instances) but exposed via FastAPI dependency in step 9.
- `infrastructure/db/sqlite.py` — `connect(path: Path) -> sqlite3.Connection` (stdlib `sqlite3`, `check_same_thread=False`, foreign_keys ON, `row_factory = sqlite3.Row`). Creates parent dir.
- `infrastructure/db/migrations/` — `__init__.py` (empty) + `0001_create_migrations_tracking.sql` (yoyo step). Initial migration creates ONLY the migrations-tracking table; yoyo manages its own `_yoyo_*` tables, so this initial migration creates a no-op tracking row table named `schema_bootstrap` (a single-row sentinel proving the runner executed) to satisfy the AC text "Initial migration creates only a migrations-tracking table". Domain tables come in later tasks.
- `infrastructure/db/migrator.py` — `run_migrations(sqlite_path: Path) -> None` using yoyo's API: `read_migrations(MIGRATIONS_DIR)` + `get_backend("sqlite:///{path}")` + `backend.apply_migrations(backend.to_apply(migrations))`. Logs success/failure.
- `infrastructure/vector/chroma_client.py` — `ChromaVectorStore(persist_dir: Path)` implementing `VectorStorePort`. Wraps `chromadb.PersistentClient`. Methods: `get_or_create_collection(name)`, `add(collection, ids, embeddings, documents, metadatas)`, `query(collection, query_embeddings, n_results)`. Logs init.
- `api/` — no router changes this task. Composition root stays in `main.py`.

**Startup wiring:**
- `main.py` — replace bare `FastAPI(...)` with FastAPI `lifespan` async ctx manager:
  - Resolve `Settings()` once.
  - `run_migrations(settings.sqlite_path)`.
  - Instantiate `ChromaVectorStore(settings.chroma_path)` and attach to `app.state.vector_store` and `app.state.settings`.
  - Log "infrastructure ready".
  - On failure: log + re-raise so startup fails loudly.
- Settings defaults: `data_dir = Path("/data")`, `sqlite_path = data_dir / "app.db"`, `chroma_path = data_dir / "chroma"`. On Windows dev `/data` resolves to `C:\data` — fine for tests because tests override via env.

**TDD sequence (RED first):**

Step 1 — Update `backend/pyproject.toml` to add deps listed above. Run `uv sync` so the lock updates and the new packages are importable. Do NOT add any source yet.

Step 2 — Write failing integration test `backend/tests/integration/test_infrastructure_bootstrap.py`:
```python
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_app_bootstraps_sqlite_and_chroma(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data_dir = tmp_path / "data"
    monkeypatch.setenv("LOCAL_RAG_DATA_DIR", str(data_dir))

    # Import inside the test so env is picked up by Settings() at lifespan time.
    from local_rag.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Triggering any request runs the lifespan.
        response = await client.get("/health")
        assert response.status_code == 200

        # SQLite file created.
        sqlite_path = data_dir / "app.db"
        assert sqlite_path.exists()

        # Migration tracking table exists.
        import sqlite3

        with sqlite3.connect(sqlite_path) as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            names = {r[0] for r in rows}
        assert "schema_bootstrap" in names  # our sentinel
        assert any(n.startswith("_yoyo") for n in names)  # yoyo's own tracking

        # Chroma persist dir created and a round-trip add/query works on an isolated collection.
        vector_store = app.state.vector_store
        collection = vector_store.get_or_create_collection("test_bootstrap")
        vector_store.add(
            collection,
            ids=["a", "b"],
            embeddings=[[0.0, 1.0], [1.0, 0.0]],
            documents=["alpha", "beta"],
            metadatas=[{"k": "1"}, {"k": "2"}],
        )
        result = vector_store.query(collection, query_embeddings=[[0.0, 1.0]], n_results=1)
        assert result.ids[0][0] == "a"

        chroma_dir = data_dir / "chroma"
        assert chroma_dir.exists()
```

Confirm RED: `uv run pytest tests/integration/test_infrastructure_bootstrap.py` fails on import / attribute errors.

Step 3 — Implement `application/ports/vector_store.py`:
- `@dataclass(frozen=True) class QueryResult: ids: list[list[str]]; documents: list[list[str]]; distances: list[list[float]]`.
- `class VectorStorePort(Protocol)` with `get_or_create_collection`, `add`, `query` signatures. Collection type kept opaque (`Any`) at the port to avoid leaking chromadb types into application layer.

Step 4 — Implement `infrastructure/config.py`:
- `class Settings(BaseSettings)` with `model_config = SettingsConfigDict(env_prefix="LOCAL_RAG_", env_file=None)`.
- Fields: `data_dir: Path = Path("/data")`. `sqlite_path` / `chroma_path` computed via `@computed_field` or `model_post_init` so they always derive from `data_dir` unless individually overridden.

Step 5 — Implement `infrastructure/db/sqlite.py` with `connect(path)` helper (stdlib only).

Step 6 — Create migrations dir + first migration file `infrastructure/db/migrations/0001_create_schema_bootstrap.sql`:
```sql
-- 0001_create_schema_bootstrap
CREATE TABLE schema_bootstrap (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO schema_bootstrap (id) VALUES (1);
```
yoyo runs `.sql` files as a single transaction by default.

Step 7 — Implement `infrastructure/db/migrator.py`:
```python
from pathlib import Path
from yoyo import get_backend, read_migrations

MIGRATIONS_DIR = Path(__file__).parent / "migrations"

def run_migrations(sqlite_path: Path) -> None:
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    backend = get_backend(f"sqlite:///{sqlite_path}")
    migrations = read_migrations(str(MIGRATIONS_DIR))
    with backend.lock():
        backend.apply_migrations(backend.to_apply(migrations))
```

Step 8 — Implement `infrastructure/vector/chroma_client.py`:
- `ChromaVectorStore` accepts `persist_dir: Path`, creates dir, holds `chromadb.PersistentClient(path=str(persist_dir))`.
- Methods delegate to chromadb but return the port DTO (`QueryResult`) from `query`.
- `add` accepts the same kw args as the test uses.

Step 9 — Wire startup in `main.py` using FastAPI `lifespan`:
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
import logging

from local_rag.api.health import router as health_router
from local_rag.infrastructure.config import Settings
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore

log = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    run_migrations(settings.sqlite_path)
    app.state.settings = settings
    app.state.vector_store = ChromaVectorStore(settings.chroma_path)
    log.info("infrastructure ready (sqlite=%s, chroma=%s)", settings.sqlite_path, settings.chroma_path)
    yield

app = FastAPI(title="local-rag", lifespan=lifespan)
app.include_router(health_router)
```

Step 10 — Confirm GREEN: `cd backend && uv run pytest`. All previous tests (T0.1 health unit + integration) still pass; new integration test passes. If `Settings()` is constructed at import time elsewhere, refactor to lazy instantiation inside `lifespan`.

Step 11 — Hygiene:
- `uv run ruff check .` clean.
- `uv run ruff format --check .` clean (run `format` if needed).
- Add `__init__.py` to any new package directory (`application/ports/`, `infrastructure/db/`, `infrastructure/vector/`). The migrations directory does NOT need `__init__.py` (yoyo loads files directly), but add one if ruff/import sorting trips.

Step 12 — Add chromadb persist artifact directories to `.gitignore` if not already covered (`backend/.chroma/`, `/data/`). Verify root `.gitignore` already covers `__pycache__/`, `.venv/`. Add explicit:
```
/data/
backend/data/
```

Step 13 — Manual smoke (optional): `LOCAL_RAG_DATA_DIR=./.devdata uv run uvicorn local_rag.main:app --port 8000` then `curl http://localhost:8000/health`. Confirm `./.devdata/app.db` + `./.devdata/chroma/` appear. Delete `.devdata` after.

Step 14 — Tick `T0.4` Verification checkbox + `Task complete: [x]` in this file. Append a caveman session note to `.task/progress/PROGRESS.md` following the template (what done / key decisions / handover for T0.5).

**Files created/modified:**
- M `backend/pyproject.toml` (+ deps)
- M `backend/uv.lock` (regen)
- M `backend/src/local_rag/main.py` (lifespan)
- A `backend/src/local_rag/application/ports/__init__.py`
- A `backend/src/local_rag/application/ports/vector_store.py`
- A `backend/src/local_rag/infrastructure/config.py`
- A `backend/src/local_rag/infrastructure/db/__init__.py`
- A `backend/src/local_rag/infrastructure/db/sqlite.py`
- A `backend/src/local_rag/infrastructure/db/migrator.py`
- A `backend/src/local_rag/infrastructure/db/migrations/0001_create_schema_bootstrap.sql`
- A `backend/src/local_rag/infrastructure/vector/__init__.py`
- A `backend/src/local_rag/infrastructure/vector/chroma_client.py`
- A `backend/tests/integration/test_infrastructure_bootstrap.py`
- M `.gitignore` (data dirs)
- M `.task/plan/phase-0-foundation.md` (tick boxes)
- M `.task/progress/PROGRESS.md` (session note)

**Gotchas:**
- ChromaDB on Windows pulls native deps (onnxruntime, hnswlib). First `uv sync` after adding may be slow; not a failure.
- `Settings()` evaluated inside lifespan, NOT at module import — otherwise the test's `monkeypatch.setenv` runs too late.
- yoyo's lock + transaction handling: `backend.lock()` ctx is required to avoid races (irrelevant here but cheap).
- Do NOT import chromadb at module top-level in `main.py` if cold-import time becomes a problem; for now top-level import is fine.
- Keep port DTOs free of chromadb types so `application/` stays infra-agnostic (DIP, §0/§4).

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
