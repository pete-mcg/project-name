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

#### T0.1 — Detailed Plan

**Step 1 — Root scaffolding**
- [x] Create top-level dirs: `backend/`, `frontend/` (empty), `docker/` (empty).
- [x] Create root `.gitignore` covering:
  - Python: `__pycache__/`, `*.py[cod]`, `*.egg-info/`, `.venv/`, `venv/`, `.pytest_cache/`, `.ruff_cache/`, `.coverage`, `htmlcov/`
  - Node: `node_modules/`, `dist/`, `.vite/`, `coverage/`
  - Docker: `*.pid`
  - IDE: `.idea/`, `.vscode/`, `*.swp`
  - OS: `.DS_Store`, `Thumbs.db`
  - Env: `.env`, `.env.local`
- [x] Create root `README.md` with one-paragraph project description (from `AGENTS.md` Problem/Proposed Solution) and a `## Structure` section listing `backend/`, `frontend/`, `docker/`, `.task/`.

**Step 2 — Backend project init via uv**
- [x] In `backend/`, run `uv init --package --name local-rag --lib` is NOT correct here; use src layout. Instead create `backend/pyproject.toml` manually with:
  - `[project]`: name `local-rag`, version `0.1.0`, requires-python `>=3.12`.
  - Runtime deps: `fastapi`, `uvicorn[standard]`, `pydantic`.
  - `[dependency-groups] dev`: `pytest`, `pytest-asyncio`, `httpx`, `ruff`.
  - `[build-system]`: `hatchling` backend.
  - `[tool.hatch.build.targets.wheel] packages = ["src/local_rag"]`.
  - `[tool.pytest.ini_options]`: `testpaths = ["tests"]`, `asyncio_mode = "auto"`, `pythonpath = ["src"]`.
  - `[tool.ruff]`: `line-length = 100`, `src = ["src", "tests"]`.
  - `[tool.ruff.lint]`: select sensible defaults (`E`, `F`, `I`, `B`, `UP`, `SIM`).
- [x] Run `uv sync` from `backend/` → produces `uv.lock` + `.venv`. Commit `uv.lock`.

**Step 3 — Source layout**
- [x] Create dirs with `__init__.py` files:
  - `backend/src/local_rag/__init__.py`
  - `backend/src/local_rag/api/__init__.py`
  - `backend/src/local_rag/application/__init__.py`
  - `backend/src/local_rag/domain/__init__.py`
  - `backend/src/local_rag/infrastructure/__init__.py`
- [x] Create `backend/tests/__init__.py`, `backend/tests/unit/__init__.py`, `backend/tests/integration/__init__.py`.

**Step 4 — TDD: write failing tests first**
- [x] `backend/tests/integration/test_health.py`:
  ```python
  import pytest
  from httpx import ASGITransport, AsyncClient
  from local_rag.main import app

  @pytest.mark.asyncio
  async def test_health_returns_ok():
      transport = ASGITransport(app=app)
      async with AsyncClient(transport=transport, base_url="http://test") as client:
          response = await client.get("/health")
      assert response.status_code == 200
      assert response.json() == {"status": "ok"}
  ```
- [x] `backend/tests/unit/test_smoke.py` — one trivial passing unit test (e.g. import `local_rag` package, assert version string exists or assert True placeholder tied to package import).
- [x] Run `uv run pytest` → confirm integration test FAILS (no `main:app` yet), unit test passes. Capture failure proof mentally.

**Step 5 — Implement minimum to pass**
- [x] `backend/src/local_rag/api/health.py`:
  ```python
  from fastapi import APIRouter

  router = APIRouter()

  @router.get("/health")
  async def health() -> dict[str, str]:
      return {"status": "ok"}
  ```
- [x] `backend/src/local_rag/main.py`:
  ```python
  from fastapi import FastAPI
  from local_rag.api.health import router as health_router

  app = FastAPI(title="local-rag")
  app.include_router(health_router)
  ```
- [x] Re-run `uv run pytest` → all green.

**Step 6 — Lint + format clean**
- [x] `uv run ruff format .` then `uv run ruff format --check .` green.
- [x] `uv run ruff check .` green. Fix any violations.

**Step 7 — Manual server verification**
- [x] `uv run uvicorn local_rag.main:app --port 8000` — confirm `GET http://localhost:8000/health` returns `{"status":"ok"}`. Stop server.

**Step 8 — DoD gate**
- [x] Tests green, ruff clean, server serves `/health`.
- [x] No SQLite, Chroma, Ollama, Docker, domain code introduced (YAGNI / out-of-scope guard).
- [x] Append session note to `.task/progress/PROGRESS.md` in caveman per template.
- [x] Tick all Verification + Task complete checkboxes in this file.

---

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

#### T0.2 — Detailed Plan

> Run all commands from `frontend/`. Node ≥ 20.19 required by Vite 7. Do NOT install Tailwind / shadcn / lucide / Playwright — owned by T0.3.

**Step 1 — Vite + React 19 + TS scaffold**
- [x] From repo root: `cd frontend`. Confirm dir empty (only created in T0.1).
- [x] Init `package.json` manually (avoid interactive `npm create vite`). Pin versions explicitly:
  ```json
  {
    "name": "local-rag-frontend",
    "private": true,
    "version": "0.1.0",
    "type": "module",
    "scripts": {
      "dev": "vite",
      "build": "tsc -b && vite build",
      "preview": "vite preview",
      "test": "vitest run",
      "test:watch": "vitest",
      "lint": "oxlint",
      "format": "oxfmt",
      "format:check": "oxfmt --check"
    }
  }
  ```
- [x] Install runtime deps: `npm i react@^19 react-dom@^19 zod@^3`.
- [x] Install dev deps: `npm i -D vite@^7 @vitejs/plugin-react@^4 typescript@^5 @types/react@^19 @types/react-dom@^19 vitest@^2 @vitest/coverage-v8 jsdom @testing-library/react @testing-library/jest-dom @testing-library/user-event oxlint oxfmt`.
- [x] Commit `package-lock.json`.

**Step 2 — TypeScript strict config**
- [x] `frontend/tsconfig.json` (root, references only):
  ```json
  {
    "files": [],
    "references": [
      { "path": "./tsconfig.app.json" },
      { "path": "./tsconfig.node.json" }
    ]
  }
  ```
- [x] `frontend/tsconfig.app.json`:
  ```json
  {
    "compilerOptions": {
      "target": "ES2022",
      "lib": ["ES2023", "DOM", "DOM.Iterable"],
      "module": "ESNext",
      "moduleResolution": "bundler",
      "jsx": "react-jsx",
      "strict": true,
      "noUnusedLocals": true,
      "noUnusedParameters": true,
      "noFallthroughCasesInSwitch": true,
      "noUncheckedIndexedAccess": true,
      "exactOptionalPropertyTypes": true,
      "isolatedModules": true,
      "verbatimModuleSyntax": true,
      "skipLibCheck": true,
      "resolveJsonModule": true,
      "allowImportingTsExtensions": false,
      "noEmit": true,
      "baseUrl": ".",
      "paths": {
        "@app/*": ["src/app/*"],
        "@pages/*": ["src/pages/*"],
        "@widgets/*": ["src/widgets/*"],
        "@features/*": ["src/features/*"],
        "@entities/*": ["src/entities/*"],
        "@shared/*": ["src/shared/*"]
      },
      "types": ["vitest/globals", "@testing-library/jest-dom"]
    },
    "include": ["src", "src/**/*.test.ts", "src/**/*.test.tsx"]
  }
  ```
- [x] `frontend/tsconfig.node.json`:
  ```json
  {
    "compilerOptions": {
      "target": "ES2022",
      "lib": ["ES2023"],
      "module": "ESNext",
      "moduleResolution": "bundler",
      "strict": true,
      "skipLibCheck": true,
      "noEmit": true,
      "types": ["node"]
    },
    "include": ["vite.config.ts", "vitest.config.ts"]
  }
  ```
- [x] `npm i -D @types/node`.

**Step 3 — Vite config (proxy + path aliases)**
- [x] `frontend/vite.config.ts`:
  ```ts
  import { defineConfig } from 'vite';
  import react from '@vitejs/plugin-react';
  import path from 'node:path';

  export default defineConfig({
    plugins: [react()],
    resolve: {
      alias: {
        '@app': path.resolve(__dirname, 'src/app'),
        '@pages': path.resolve(__dirname, 'src/pages'),
        '@widgets': path.resolve(__dirname, 'src/widgets'),
        '@features': path.resolve(__dirname, 'src/features'),
        '@entities': path.resolve(__dirname, 'src/entities'),
        '@shared': path.resolve(__dirname, 'src/shared'),
      },
    },
    server: {
      port: 5173,
      proxy: {
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true,
          rewrite: (p) => p.replace(/^\/api/, ''),
        },
      },
    },
  });
  ```
- [x] Note: frontend calls `/api/health`; proxy rewrites → backend `/health`. Keeps backend route untouched (T0.1 contract intact).

**Step 4 — Vitest config**
- [x] `frontend/vitest.config.ts`:
  ```ts
  import { defineConfig } from 'vitest/config';
  import react from '@vitejs/plugin-react';
  import path from 'node:path';

  export default defineConfig({
    plugins: [react()],
    resolve: {
      alias: {
        '@app': path.resolve(__dirname, 'src/app'),
        '@pages': path.resolve(__dirname, 'src/pages'),
        '@widgets': path.resolve(__dirname, 'src/widgets'),
        '@features': path.resolve(__dirname, 'src/features'),
        '@entities': path.resolve(__dirname, 'src/entities'),
        '@shared': path.resolve(__dirname, 'src/shared'),
      },
    },
    test: {
      globals: true,
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      css: false,
    },
  });
  ```
- [x] `frontend/src/test/setup.ts`:
  ```ts
  import '@testing-library/jest-dom/vitest';
  ```

**Step 5 — Oxlint + Oxfmt config**
- [x] `frontend/.oxlintrc.json`:
  ```json
  {
    "$schema": "./node_modules/oxlint/configuration_schema.json",
    "categories": { "correctness": "error", "suspicious": "warn" },
    "env": { "browser": true, "es2024": true, "node": true }
  }
  ```
- [x] `frontend/.oxfmtrc.toml` (or accept defaults — only add file if oxfmt needs explicit cfg in current version; default fmt acceptable).
- [x] `frontend/.gitignore` (frontend-local):
  ```
  node_modules
  dist
  .vite
  coverage
  *.log
  ```

**Step 6 — FSD skeleton**
- [x] Create dirs + placeholder `index.ts` (empty export) in each:
  - `src/app/`, `src/pages/`, `src/widgets/`, `src/features/`, `src/entities/`, `src/shared/`
- [x] Each `index.ts`:
  ```ts
  export {};
  ```

**Step 7 — TDD: failing tests for home page**
- [x] `src/shared/api/healthClient.ts` — declare type signature only (stub body throws), so test can mock:
  ```ts
  import { z } from 'zod';

  export const HealthResponseSchema = z.object({ status: z.literal('ok') });
  export type HealthResponse = z.infer<typeof HealthResponseSchema>;

  export interface HealthClient {
    getHealth: () => Promise<HealthResponse>;
  }

  export async function fetchHealth(): Promise<HealthResponse> {
    const res = await fetch('/api/health');
    if (!res.ok) throw new Error(`health failed: ${res.status}`);
    return HealthResponseSchema.parse(await res.json());
  }
  ```
- [x] `src/shared/api/index.ts` — re-export `fetchHealth`, `HealthResponseSchema`, types.
- [x] `src/pages/home/HomePage.tsx` — placeholder NOT yet written (write test first).
- [x] `src/pages/home/__tests__/HomePage.test.tsx`:
  ```tsx
  import { render, screen, waitFor } from '@testing-library/react';
  import { describe, it, expect, vi } from 'vitest';
  import { HomePage } from '../HomePage';
  import * as api from '@shared/api';

  describe('HomePage', () => {
    it('shows "Backend: ok" when health client resolves ok', async () => {
      vi.spyOn(api, 'fetchHealth').mockResolvedValueOnce({ status: 'ok' });
      render(<HomePage />);
      await waitFor(() => {
        expect(screen.getByText('Backend: ok')).toBeInTheDocument();
      });
    });

    it('shows "Backend: unreachable" when health client rejects', async () => {
      vi.spyOn(api, 'fetchHealth').mockRejectedValueOnce(new Error('boom'));
      render(<HomePage />);
      await waitFor(() => {
        expect(screen.getByText('Backend: unreachable')).toBeInTheDocument();
      });
    });
  });
  ```
- [x] Run `npm test` → confirm RED (HomePage missing).

**Step 8 — Implement minimum to pass**
- [x] `src/pages/home/HomePage.tsx`:
  ```tsx
  import { useEffect, useState } from 'react';
  import { fetchHealth } from '@shared/api';

  type Status = 'pending' | 'ok' | 'unreachable';

  export function HomePage() {
    const [status, setStatus] = useState<Status>('pending');

    useEffect(() => {
      let cancelled = false;
      fetchHealth()
        .then((r) => { if (!cancelled) setStatus(r.status === 'ok' ? 'ok' : 'unreachable'); })
        .catch(() => { if (!cancelled) setStatus('unreachable'); });
      return () => { cancelled = true; };
    }, []);

    if (status === 'pending') return <p>Backend: checking…</p>;
    return <p>Backend: {status === 'ok' ? 'ok' : 'unreachable'}</p>;
  }
  ```
- [x] `src/pages/home/index.ts`:
  ```ts
  export { HomePage } from './HomePage';
  ```
- [x] `src/pages/index.ts`: `export { HomePage } from './home';`

**Step 9 — App bootstrap**
- [x] `src/app/App.tsx`:
  ```tsx
  import { HomePage } from '@pages/home';
  export function App() { return <HomePage />; }
  ```
- [x] `src/app/index.ts`: `export { App } from './App';`
- [x] `src/main.tsx`:
  ```tsx
  import { StrictMode } from 'react';
  import { createRoot } from 'react-dom/client';
  import { App } from '@app/index';

  const root = document.getElementById('root');
  if (!root) throw new Error('root element missing');
  createRoot(root).render(<StrictMode><App /></StrictMode>);
  ```
- [x] `frontend/index.html`:
  ```html
  <!doctype html>
  <html lang="en">
    <head>
      <meta charset="UTF-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <title>local-rag</title>
    </head>
    <body>
      <div id="root"></div>
      <script type="module" src="/src/main.tsx"></script>
    </body>
  </html>
  ```

**Step 10 — Green + verify**
- [x] `npm test` → 2/2 pass.
- [x] `npx tsc -b` → no errors (strict gate).
- [x] `npx oxlint` → clean. Fix violations (no `any`, no unused).
- [x] `npx oxfmt --check` → clean. Run `npx oxfmt` to format if needed.
- [x] Start backend in separate terminal: `cd backend && uv run uvicorn local_rag.main:app --port 8000`.
- [x] `npm run dev` → open `http://localhost:5173`, confirm "Backend: ok" visible. Stop backend → reload → "Backend: unreachable".

**Step 11 — DoD gate**
- [x] Tests green, tsc strict clean, oxlint + oxfmt clean, dev server proves round-trip.
- [x] No Tailwind / shadcn / lucide / Playwright introduced (T0.3 scope).
- [x] No backend changes.
- [x] Append caveman session note to `.task/progress/PROGRESS.md` per template.
- [x] Tick all Verification + Task complete checkboxes in this file.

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
  - [ ] `npm test` green (Vitest)
  - [ ] `npx playwright test` green (against a backend or stubbed `/health`)
  - [ ] `npx oxlint && npx oxfmt --check` green
- **Out of scope:** product UI, Docker.
- **Task complete:** [ ]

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
