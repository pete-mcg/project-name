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

#### T0.3 — Detailed Plan

> **Order is load-bearing.** Step 1 (Playwright RED) MUST precede styling/shadcn work. Lint/format runs LAST after all source written.

##### 1. Pre-flight — read state, confirm baseline green
- [x] `cd frontend` then run `npm test` and `npx oxlint && npx oxfmt --check` — confirm T0.2 still green before mutating.
- [x] Confirm backend can run: `cd backend && uv run uvicorn local_rag.main:app --port 8000` reachable (manual curl `/health`). Stop after check.

##### 2. Playwright install + RED smoke spec (TDD first)
- [x] `cd frontend && npm install -D @playwright/test@^1` (latest 1.x, Vite 7 compatible).
- [x] `npx playwright install chromium` (browsers cache, not committed).
- [x] Create `frontend/playwright.config.ts`:
  ```ts
  import { defineConfig, devices } from "@playwright/test";

  export default defineConfig({
    testDir: "./tests/e2e",
    timeout: 30_000,
    fullyParallel: true,
    reporter: "list",
    use: {
      baseURL: "http://localhost:5173",
      trace: "retain-on-failure",
    },
    projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
    webServer: {
      command: "npm run dev",
      url: "http://localhost:5173",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
  });
  ```
- [x] Create `frontend/tests/e2e/home.spec.ts`:
  ```ts
  import { expect, test } from "@playwright/test";

  test("home page renders backend status + shadcn smoke + lucide icon", async ({ page }) => {
    await page.goto("/");
    // Status text — either branch acceptable for the smoke.
    await expect(page.getByText(/Backend: (ok|unreachable)/)).toBeVisible();
    // shadcn Button smoke marker.
    await expect(page.getByRole("button", { name: /retry/i })).toBeVisible();
    // lucide icon rendered as inline SVG with lucide class.
    await expect(page.locator("svg.lucide")).toBeVisible();
    // Tailwind class actually applied (compiled, not just present in markup).
    const body = page.locator("body");
    await expect(body).toHaveCSS("margin", /0px/);
  });
  ```
- [x] Add `"e2e": "playwright test"` to `package.json` scripts.
- [x] Add to root `.gitignore` (append if missing): `frontend/test-results/`, `frontend/playwright-report/`, `frontend/.playwright/`.
- [x] Run `npx playwright test` → MUST FAIL (no Button, no svg.lucide, Tailwind not applied). Capture failure as RED proof.

##### 3. Tailwind CSS 4 install + wire
- [x] `npm install -D tailwindcss@^4 @tailwindcss/vite@^4` (v4 uses Vite plugin, no `tailwind.config.js` needed — config lives in CSS via `@theme`).
- [x] Update `frontend/vite.config.ts` — add import and plugin:
  ```ts
  import tailwindcss from "@tailwindcss/vite";
  // …
  plugins: [react(), tailwindcss()],
  ```
- [x] Create `frontend/src/app/styles/globals.css`:
  ```css
  @import "tailwindcss";
  ```
  (shadcn additions in step 4 append to this file.)
- [x] Import CSS once at the entry: edit `frontend/src/main.tsx` to add `import "@app/styles/globals.css";` at top.
- [x] Smoke check Tailwind alone: temporarily add `className="p-4 text-lg"` on a HomePage element, `npm run dev`, browser confirms style applies. Revert temp class once verified (shadcn Button in step 5 supplies real Tailwind usage).

##### 4. shadcn/ui init (use `shadcn` skill)
- [x] Invoke `shadcn` skill to drive init — DO NOT hand-roll. Pass: framework=Vite, TS strict, Tailwind v4, FSD layout, paths below.
- [x] Expected effect: `npx shadcn@latest init` produces `components.json` at `frontend/`. Edit / accept so aliases map to FSD `shared/`:
  ```json
  {
    "$schema": "https://ui.shadcn.com/schema.json",
    "style": "new-york",
    "rsc": false,
    "tsx": true,
    "tailwind": {
      "config": "",
      "css": "src/app/styles/globals.css",
      "baseColor": "neutral",
      "cssVariables": true
    },
    "aliases": {
      "components": "@shared/ui",
      "utils": "@shared/lib/utils",
      "ui": "@shared/ui",
      "lib": "@shared/lib",
      "hooks": "@shared/hooks"
    },
    "iconLibrary": "lucide"
  }
  ```
- [x] Ensure `tsconfig.app.json` `paths` already covers `@shared/*` (it does — T0.2). Confirm shadcn-generated `cn` helper lands at `frontend/src/shared/lib/utils.ts`.
- [x] Init step also appends shadcn CSS-variable theme block + `@theme inline` mapping to `globals.css`. Accept generated content verbatim.
- [x] `npm install` any peer deps shadcn pulled (`class-variance-authority`, `clsx`, `tailwind-merge`, `tw-animate-css` etc.) — already auto-added; verify lockfile updated.

##### 5. Add shadcn `Button` primitive + use on HomePage
- [x] Via shadcn skill / CLI: `npx shadcn@latest add button` → lands at `frontend/src/shared/ui/button.tsx`.
- [x] Ensure `frontend/src/shared/ui/index.ts` re-exports: `export { Button, buttonVariants } from "./button";` (FSD barrel discipline).
- [x] Update `frontend/src/pages/home/HomePage.tsx`:
  - Import `Button` from `@shared/ui`.
  - Import `RefreshCw` (or similar) from `lucide-react`.
  - Replace flat `<p>` markup with a small Tailwind-classed wrapper that includes:
    - Status text `Backend: ok` | `Backend: unreachable` | `Backend: checking…`.
    - A `<Button variant="outline">` named `Retry` that re-triggers `fetchHealth` (extract a `runCheck` callback used by `useEffect` + button `onClick`).
    - `<RefreshCw className="size-4" />` rendered inside the button.
  - Keep existing Status union + cancellation pattern; only add `runCheck` ref/callback to retain unmount safety.

##### 6. Install lucide-react
- [x] `npm install lucide-react@^0` (latest 0.x). Verify the icon import in step 5 type-checks.

##### 7. Update Vitest test for new HomePage shape
- [x] Edit `frontend/src/pages/home/__tests__/HomePage.test.tsx`:
  - Keep two existing cases (ok / unreachable).
  - Update assertions to query by role: `screen.getByText(/Backend: ok/)` etc.; also assert `getByRole('button', { name: /retry/i })` exists.
  - Add a third case: clicking Retry after an `unreachable` response triggers a second `fetchHealth` call and resolves to `ok`. Use `vi.mocked(fetchHealth)` with `mockResolvedValueOnce` × 2.
- [x] Run `npm test` → all green.

##### 8. Oxlint / oxfmt
- [x] Add an oxlint ignore (or per-file disable) ONLY if shadcn-generated `button.tsx` trips rules that conflict with shadcn's required shape (e.g. `react/forwardRef` patterns, `prefer-default-export`). Prefer per-line `// oxlint-disable-next-line <rule>` over global config. Re-run `npx oxlint` → 0 errors.
- [x] `npx oxfmt` to rewrite, then `npx oxfmt --check` → clean. Generated shadcn file gets reformatted to project style; commit the reformatted version.

##### 9. Playwright GREEN
- [x] Start backend in background: `cd backend && uv run uvicorn local_rag.main:app --port 8000`.
- [x] `cd frontend && npx playwright test` → all assertions pass. (webServer config auto-starts `npm run dev`.)
- [x] Stop the backend process.
- [x] If backend unavailable in CI: spec already accepts `Backend: unreachable` branch, so passes either way. No stub server needed.

##### 10. Round-trip manual sanity
- [x] Backend + `npm run dev` → open `http://localhost:5173`:
  - Visible Tailwind styling (spacing, font).
  - shadcn Button rendered with variant styling.
  - lucide icon visible inside button.
  - Status text present.
  - Click Retry → request re-issued (Network tab shows second `/api/health`).

##### 11. Verification block — tick each
- [x] `npm test` green (Vitest).
- [x] `npx playwright test` green.
- [x] `npx oxlint && npx oxfmt --check` green.

##### 12. Update plan + progress
- [x] Tick T0.3 checkboxes (Verification + Task complete) in this file.
- [x] Append session note to `.task/progress/PROGRESS.md` per template — caveman, key decisions (Tailwind v4 vite plugin choice, components.json aliases pointing into FSD `shared/`, retry-button addition rationale, any oxlint disables introduced), handover for T0.4.

##### Out-of-scope guardrails (do NOT do)
- No new pages, routes, widgets, features, entities.
- No domain/chat UI. No Docker. No backend changes.
- No global state lib. No router. No theme toggle. No dark-mode logic beyond what shadcn init drops in CSS vars.
- Do not add icons beyond the one smoke icon.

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
