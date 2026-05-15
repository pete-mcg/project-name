# 2026-05-14 — T0.1 — Agent Session 1

## What was done
- **Monorepo scaffold** — root `.gitignore` + `README.md`, empty `frontend/` + `docker/`, backend tree.
- **Backend uv project** — `pyproject.toml` (FastAPI/uvicorn/pydantic + dev pytest/asyncio/httpx/ruff), `uv sync` → `uv.lock` committed.
- **Clean-arch layout** — `src/local_rag/{api,application,domain,infrastructure}` + `tests/{unit,integration}`, all w/ `__init__.py`.
- **TDD `/health`** — wrote `test_health.py` first → Red (ModuleNotFoundError). Wrote `api/health.py` + `main.py` → Green. 2/2 pass.
- **Lint/format** — `ruff format` + `ruff check` clean.
- **Manual verify** — uvicorn port 8000, `curl /health` → `{"status":"ok"}`.

## Key decisions
- **Python `>=3.12`** — pyproject pin. uv resolved 3.14 locally; FastAPI/uvicorn fine.
- **`pythonpath = ["src"]` in pytest cfg** — src layout import w/o editable install hack.
- **Hatchling backend** — std uv default, `[tool.hatch.build.targets.wheel] packages = ["src/local_rag"]`.
- **Ruff select `E,F,I,B,UP,SIM`** — sane default, no extra noise.
- **`__version__ = "0.1.0"` on pkg** — smoke test asserts string truthy.
- **ASGITransport not TestClient** — async test via httpx `AsyncClient`, matches plan snippet.
- **No domain/infra code** — YAGNI, T0.4 owns DB/vector wiring.

## Handover notes
- **T0.2 next** — frontend scaffold. Backend `/health` lives at `http://localhost:8000/health`, plain JSON. Vite proxy target that.
- **uv on Windows** — `uv` on PATH at `~/.local/bin/uv`. `uv sync` from `backend/` works.
- **Python 3.14 resolved** — if T0.2 needs backend running, `uv run uvicorn local_rag.main:app --port 8000`.
- **bash.exe.stackdump** — random Cygwin crash artifact in repo root, ignored via `.gitignore`. Not a real bug.
- **Plan checkboxes** — all T0.1 boxes ticked.

---

# 2026-05-14 — T0.2 — Agent Session 2

## What was done
- **Frontend scaffold** — Vite 7 + React 19 + TS 5 strict, `frontend/package.json` pinned, lockfile committed.
- **FSD dirs** — `app/pages/widgets/features/entities/shared` + placeholder `index.ts` each.
- **Configs** — `tsconfig.{json,app,node}.json` strict (`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`), `vite.config.ts` w/ `/api` → `localhost:8000` proxy + path aliases, `vitest.config.ts` jsdom + globals.
- **TDD HomePage** — test RED (missing impl) → `HomePage.tsx` w/ `useEffect` + `fetchHealth` → GREEN 2/2.
- **API client** — `shared/api/healthClient.ts`: Zod `HealthResponseSchema` + `fetchHealth()` → `/api/health`.
- **Lint/fmt** — oxlint 0 err (4 unicorn warnings on empty `export {}` placeholders, exit 0), oxfmt clean (reformatted single → double quote).
- **Round-trip verify** — uvicorn bg + `npm run dev` bg → `curl /api/health` via vite proxy → `{"status":"ok"}`.
- **Plan checkboxes** — T0.2 Verification + Task complete ticked.

## Key decisions
- **vitest `^3` not `^2`** — plan say `^2` but vitest 2 nest vite 5, hoisted vite 7 type clash → tsc fail. Bumped vitest + `@vitest/coverage-v8` → `^3.2.4`. No API break, tests still green. Flag for plan revision.
- **No `.oxfmtrc.toml`** — defaults fine (plan said optional). oxfmt warns "no config" but exit 0.
- **`export {}` placeholders kept** — oxlint warns (unicorn), not error. Match plan literal. Real exports land in later tasks.
- **`fetchHealth` not interface** — plan show both `HealthClient` interface + standalone `fetchHealth`. Dropped interface (YAGNI — no DI here, component imports module directly + tests `vi.spyOn`). Add interface when 2nd client appears.
- **path aliases duplicated** vite + vitest config — vitest needs own resolve (no auto inherit). Acceptable DRY break, configs small.

## Handover notes
- **T0.3 next** — Tailwind 4 + shadcn + lucide + Playwright. Use `shadcn` skill (MANDATORY per rules). HomePage already renders plain `<p>` — swap for shadcn primitive.
- **Backend run cmd** — `cd backend && uv run uvicorn local_rag.main:app --port 8000`. Frontend dev `cd frontend && npm run dev` → http://localhost:5173.
- **Proxy contract** — frontend hit `/api/*`, vite rewrite → backend `/*`. Don't change backend route to `/api/health` (T0.1 contract intact).
- **Vitest 3 quirk** — `vi.spyOn` on re-exported module: test imports `* as api from '@shared/api'` (barrel). Works because barrel re-exports live binding. If T0.3 moves to named-only imports w/o barrel, switch to `vi.mock`.
- **tsc strict gotchas hit** — `verbatimModuleSyntax` forced `export type` separation in `shared/api/index.ts`. Watch for this in T0.3 shadcn components.
- **Vite 7 + vitest 2 incompat** — if T0.3 docs lock vitest 2, expect tsc fail. Stay vitest 3.

---

# 2026-05-14 — T0.3 — Agent Session 3

## What was done
- **Playwright RED→GREEN** — `@playwright/test@^1` + chromium DL, `playwright.config.ts` w/ webServer auto-start vite, `tests/e2e/home.spec.ts` smoke. RED first (no button/svg.lucide/tw margin) → GREEN post impl. 1/1 pass.
- **Tailwind v4** — `tailwindcss@^4` + `@tailwindcss/vite` plugin → vite.config.ts. CSS at `src/app/styles/globals.css`, imported once @ `main.tsx`. No `tailwind.config.js` — v4 CSS-first.
- **shadcn (no `init`)** — hand-wrote `components.json` w/ FSD aliases (`@shared/ui`, `@shared/lib/utils`, etc.), then `npx shadcn@latest add button --yes` → `src/shared/ui/button.tsx`. Hand-added `src/shared/lib/utils.ts` (cn) + `src/shared/ui/index.ts` barrel.
- **Theme** — canonical new-york neutral oklch vars + `@theme inline` map + `@layer base` appended to globals.css.
- **HomePage rebuilt** — tw `<main>` flex stack, shadcn `<Button variant="outline">` w/ `<RefreshCw>` lucide. `runCheck` cb shared by useEffect + onClick. `cancelled` closure → `useRef` mounted guard (symmetry across calls).
- **Vitest 3rd case** — Retry click after unreachable → 2nd fetchHealth → ok. 3/3 pass.
- **tsc + lint + fmt** — `tsc -b` clean. oxlint 0 err (4 pre-existing unicorn warns on empty-export placeholders). oxfmt rewrote + `--check` clean.
- **gitignore** — `frontend/test-results/`, `frontend/playwright-report/`, `frontend/.playwright/`.

## Key decisions
- **Skip `shadcn init` CLI** — interactive + need FSD alias override. Hand-write `components.json` per plan spec → `shadcn add button` direct. Cost: CLI no auto-make `cn` util + no theme append → reproduced both manually (canonical new-york neutral oklch block). T0.4+ shadcn adds still work, components.json in place.
- **`paths` duped → root `tsconfig.json`** — shadcn CLI read root tsconfig (not `tsconfig.app.json`) for alias resolve. Without → "Could not resolve aliases" err. Added `baseUrl: "."` + paths block. tsc compiles via project refs, no runtime impact.
- **Vitest exclude `tests/e2e/**`** — vitest default glob catch `*.spec.ts` → would run Playwright spec. Explicit exclude.
- **lucide icon no size class** — shadcn rule: no sizing on icons inside components. Button CVA auto-size child svg → `size-4`.
- **Button shape `data-slot` not forwardRef** — shadcn current generator emits fn-component + data attrs. Newer than old tutorials. Kept verbatim.
- **`mounted` ref over `cancelled` flag** — `runCheck` cb shared useEffect + onClick → ref = natural cross-call guard. T0.2 closure flag didn't fit.
- **No oxlint disables** — shadcn button passes clean. Planned per-line disables not needed.

## Handover notes
- **T0.4 next** — SQLite + ChromaDB infra. Pure backend. No FE touch.
- **Run cmds** — `cd frontend && npm test` (3/3), `npx playwright test` (1/1, webServer auto-start vite), `npx oxlint && npx oxfmt --check`. Backend optional for e2e (spec accept unreachable branch).
- **Add more shadcn primitives** — `npx shadcn@latest add <name> --yes` → `src/shared/ui/`. MUST manually re-export from `src/shared/ui/index.ts` (CLI no touch barrel).
- **Theme tokens** — `bg-background`/`text-foreground`/`bg-primary` etc. resolve via globals.css vars. No hardcode tw palette colours.
- **Dark mode** — `.dark` class on root. No toggle UI. Out of scope.
- **Playwright trace** — `retain-on-failure` → `frontend/test-results/` on fail.
- **No backend change** — T0.1 `/health` contract intact.
- **Plan checkboxes** — all T0.3 ticked (Verification + Task complete + Detailed Plan).

---

# 2026-05-14 — T0.4 — Agent Session 4

## What was done
- **Deps** — runtime: `chromadb>=0.5`, `yoyo-migrations>=8.2`, `pydantic-settings>=2.5`. dev: `asgi-lifespan>=2.1`. `uv sync` → lock regen, 56 new pkgs (onnxruntime/numpy/tokenizers pulled by chroma).
- **TDD RED→GREEN** — `tests/integration/test_infrastructure_bootstrap.py` first → fail (sqlite missing, lifespan no fire). Impl → 3/3 pass.
- **Port (clean arch)** — `application/ports/vector_store.py`: `QueryResult` frozen dc + `VectorStorePort` Protocol. Zero infra import.
- **Settings** — `infrastructure/config.py`: pydantic-settings `BaseSettings`, env prefix `LOCAL_RAG_`, `data_dir: Path = /data` + computed `sqlite_path` / `chroma_path`.
- **SQLite helper** — `infrastructure/db/sqlite.py`: stdlib `connect(path)`, FK on, `Row` factory, `check_same_thread=False`. Not wired startup yet (yoyo own conn).
- **Migrations** — `infrastructure/db/migrator.py`: yoyo `get_backend("sqlite:///...")` + `read_migrations` + `backend.lock()` + `apply_migrations(to_apply(...))`. First mig `0001_create_schema_bootstrap.sql` = single-row sentinel.
- **Chroma adapter** — `infrastructure/vector/chroma_client.py`: `ChromaVectorStore(persist_dir)` wrap `chromadb.PersistentClient`, return port `QueryResult` from `query`.
- **Lifespan wire** — `main.py`: `asynccontextmanager` → load `Settings()` → run migrations → instantiate vector store → attach `app.state`. Log init.
- **Lint/fmt** — `ruff check` + `ruff format` clean (21 files).
- **gitignore** — `/data/`, `backend/data/`, `backend/.devdata/`, `backend/.chroma/`.

## Key decisions
- **`asgi-lifespan` dev dep** — `httpx.ASGITransport` no fire FastAPI lifespan → test fail until wrap `LifespanManager(app)`. Cheap dep, dev only. Alt = manual lifespan call (uglier).
- **`yoyo-migrations` over Alembic** — Alembic drag SQLAlchemy in, project stdlib `sqlite3` only. Plan permit choice → yoyo lighter. v9.0.0 (>=8.2 req).
- **Settings via `@computed_field`** — `sqlite_path` / `chroma_path` always derive `data_dir`. Tests only set `LOCAL_RAG_DATA_DIR` → both paths follow.
- **`Settings()` inside lifespan, NOT module import** — test `monkeypatch.setenv` run before settings load. Module-level instantiate = freeze first env, break test isolation.
- **Port `Any` for collection** — chromadb types no leak into `application/`. DIP intact (§4).
- **Kw-only port methods** — `add`/`query` use `*,`. Match test call style + safer evolution.
- **Sentinel table `schema_bootstrap`** — single-row table = proof migrator ran. AC text "Initial mig creates only migrations-tracking table"; yoyo `_yoyo_*` tables are separate bookkeeping. Domain tables later tasks.
- **No `lru_cache` on Settings** — plan explicit; per-test env reads need fresh inst.
- **No `Depends(Settings)` yet** — `app.state.settings` set, no `Depends(...)` wired. YAGNI; first consumer arrives later.

## Handover notes
- **T0.5 next** — Docker Compose + Ollama. Lifespan now creates SQLite + Chroma at startup → compose MUST mount host vol at `/data`. Defaults already point `/data`.
- **Dev smoke** — `LOCAL_RAG_DATA_DIR=./.devdata uv run uvicorn local_rag.main:app --port 8000` → `./.devdata/app.db` + `./.devdata/chroma/` appear. `.devdata/` gitignored.
- **First `uv sync` slow** — chroma pull onnxruntime/hnswlib native (~50 MB). One-time.
- **yoyo deprecation warn** — Py 3.14 + yoyo emit sqlite3 datetime adapter `DeprecationWarning`. Harmless, internal. Leave.
- **chromadb deprecation warn** — `asyncio.iscoroutinefunction` deprecated 3.16. Internal. Leave.
- **Test pattern** — later tests need app → mirror `LifespanManager(app)` wrap. Bare `ASGITransport` WILL NOT fire lifespan.
- **`/health` contract intact** — endpoint unchanged, FE round-trip still work.
- **Plan checkboxes** — T0.4 Verification + Task complete ticked.

---

# 2026-05-14 — T0.5 — Agent Session 5

## What was done
- **Compose stack** — `docker/docker-compose.yml` w/ 4 svc: `ollama` (healthcheck `ollama list`), `ollama-bootstrap` (one-shot, pull `phi3:mini` + `all-minilm:22m`, gate via `service_completed_successfully`), `backend` (build ctx repo root, healthcheck `/health`), `frontend` (depend backend healthy). Named vols: `ollama-models`, `app-data` (/data persistence). Bind `${DOCS_HOST_DIR:-../sample-docs}:/docs/sample:ro`.
- **`docker/backend.Dockerfile`** — `python:3.12-slim` + `curl` + `uv pip install`. `uv sync --frozen --no-dev` over copied `pyproject.toml`+`uv.lock` → layer cache. `COPY backend/src ./src`. HEALTHCHECK curl /health. CMD `uvicorn local_rag.main:app --host 0.0.0.0 --port 8000`.
- **`docker/frontend.Dockerfile`** — `node:20-alpine`, `npm ci`, `vite dev --host 0.0.0.0 --port 5173`. Dev mode (prod build out-of-scope).
- **Root `.dockerignore`** — strip `.git/.task/.claude/__pycache__/node_modules/.venv/dist/test-results/playwright-report/.env/sample-docs`.
- **`.env.example`** — `LOCAL_RAG_DATA_DIR=/data`, `LOCAL_RAG_OLLAMA_BASE_URL=http://ollama:11434`, `OLLAMA_CHAT_MODEL=phi3:mini`, `OLLAMA_EMBED_MODEL=all-minilm:22m`, `DOCS_HOST_DIR=./sample-docs`, `VITE_PROXY_TARGET=http://backend:8000`.
- **`sample-docs/hello.txt`** — placeholder one-liner, committed (not gitignored).
- **`vite.config.ts`** — `server.host: true` + `proxy.target = process.env.VITE_PROXY_TARGET ?? "http://localhost:8000"`. Local dev unchanged.
- **README** — Quickstart: `cp .env.example .env` → `docker compose -f docker/docker-compose.yml up -d` → http://localhost:5173. Warn first-run ~2-3 GB pull. Bind-mount note for `DOCS_HOST_DIR`.
- **Full verify** — build OK, up OK, all svc healthy, `ollama list` show both models, `curl :8000/health` + `curl :5173/api/health` → `{"status":"ok"}`, `down`+`up` → `/data/app.db` + `/data/chroma/` survive. Backend ruff+pytest green (3/3). Frontend vitest (3/3) + oxlint+oxfmt green.

## Key decisions
- **`PYTHONPATH=/app/src` in backend image** — first build fail: `ModuleNotFoundError: local_rag`. Cause: `uv sync --frozen --no-dev` install deps only, src/ layout pkg not editable-installed in image (src COPY after sync for cache). Fix opts: (a) `uv pip install -e .` post-COPY, (b) move COPY src before sync, (c) PYTHONPATH. Chose (c) — keep dep layer cached, zero extra build time, matches uvicorn import contract. Trade: pkg not formally installed in venv, but uvicorn finds it via path. Revisit if multi-stage prod build added.
- **Compose `name: local-rag`** — pin project name → predictable container names (`local-rag-backend` etc.), no auto-dirname (`docker_*`) drift.
- **`$${VAR}` in bootstrap cmd** — double-`$` escape compose interpolation → shell inside `ollama-bootstrap` resolve. `${VAR:-default}` for env defaults at compose-eval layer.
- **`service_completed_successfully` gate** — backend wait for bootstrap exit-0 → "models present ⇒ backend healthy" AC enforced w/o extra wait-script. `restart: "no"` on bootstrap so it dies clean.
- **Named vol `app-data` not host bind** — SQLite + Chroma persistence survive `down`/`up` (not `down -v`). Host-bind opt-in via override later. Avoid Windows host-bind perms grief.
- **Single root `.dockerignore`** — both build ctx = repo root → shared excludes fine. No per-Dockerfile dockerignore complexity.
- **`env_file: ../.env` required** — chose plan opt (a): user MUST `cp .env.example .env`. Explicit > implicit. Documented README. Compose error early if missing.
- **`server.host: true` on vite** — bind 0.0.0.0 so port reachable across container boundary. `npm run dev -- --host 0.0.0.0` in Dockerfile CMD also covers; both = defense-in-depth (override-safe).
- **Stray host port 5173 killed mid-verify** — PID 18484 (leftover node from prior session) held :5173. User authorised `Stop-Process -Force`. Not infra issue, ambient cleanup.

## Handover notes
- **T0.6 next** — Taskfile + CI baseline. Compose now ready → `compose-smoke` target hits up→wait-healthy→`curl /api/health`→down. CI skip compose (per plan).
- **Run cmd canonical** — `cp .env.example .env` (one-time) → `docker compose -f docker/docker-compose.yml up -d` from repo root. NOT `cd docker/` — paths assume cwd=repo root.
- **First boot slow** — `ollama-bootstrap` pull ~2.2 GB phi3 + 45 MB minilm. ~3-5 min on decent net. Subsequent boot ≈ instant (vol cached).
- **Backend image rebuild after src change** — `docker compose ... up -d --build backend`. Or `--build` blanket.
- **Persistence pattern** — `docker compose down` (NO `-v`) safe. `down -v` nukes `app-data` + `ollama-models` (both vols, 2 GB+ re-pull).
- **`DOCS_HOST_DIR` host path** — Windows users beware: forward-slashes OK in `.env`, but absolute Windows paths need quoting + `/c/Users/...` style for Docker Desktop. Default `./sample-docs` relative to `docker/` dir (compose resolves `..` already).
- **Frontend prod build later** — Dockerfile currently dev-server. Plan flags "multi-stage frontend image optimisation" out-of-scope. T0.6+ may keep dev or split.
- **Backend `uv run` vs venv-PATH** — chose `PATH=/app/.venv/bin:$PATH` + bare `uvicorn`. Avoid `uv run` extra resolve overhead at container start. Both work.
- **Plan checkbox state** — all T0.5 boxes ticked (Verification + `**Task complete:** [x]`). T0.6 boxes left untouched.

---

# 2026-05-15 — T0.6 — Agent Session 6

## What was done
- **`Taskfile.yml` root** — go-task v3. Targets: `install`/`install:backend`/`install:frontend`, `lint`/`lint:backend`/`lint:frontend`, `test`/`test:backend`/`test:frontend`, `up`, `down`, `compose-smoke`. `vars`: COMPOSE_FILE, BACKEND_DIR, FRONTEND_DIR. Per-target `dir:`.
- **`compose-smoke`** — `defer:` down, `compose up -d --wait`, host `curl -fsS --retry 5 --retry-delay 2 --retry-all-errors http://localhost:5173/api/health`. Defer = tear-down always.
- **`.github/workflows/ci.yml`** — 1 workflow, 2 parallel jobs. Trig push@main + PR. backend: `setup-uv@v3` cache → `uv sync` → ruff check + fmt --check → pytest. frontend: `setup-node@v4` (node 20, npm cache `frontend/package-lock.json`) → `npm ci` → oxlint → oxfmt --check → vitest `--run`. No compose, no Playwright.
- **README `## Development`** — go-task install one-liners (winget/brew/linux), target table, compose-smoke local-only note.
- **Verify** — `task --list` ✓. `task lint` exit 0 (4 pre-existing unicorn warn on `export {}` placeholders). `task test` → BE 3/3, FE 3/3. `task compose-smoke` end-to-end ✓ → `{"status":"ok"}` → tore down. `yaml.safe_load` both files OK.
- **Plan boxes** — all T0.6 Verification + Task complete ticked.

## Key decisions
- **go-task v3** — plan mandate. `winget install Task.Task` → v3.50.0. README documents install. No version pin.
- **Host curl > in-container** — plan §4 first pick `docker compose run --rm backend curl http://frontend:5173/api/health`. Vite 7 host check → 403 on Host=`frontend`. Swap host `curl localhost:5173` via port-map. curl ship Win10/mac/linux → cross-platform fine.
- **`--retry-all-errors`** — cold `up --wait` race: FE healthcheck pass but vite proxy 1st req → `Empty reply` (52). Healthcheck hit vite root, not proxy → proxy not warm. Retries fix, no sleep fudge.
- **`defer:` over trailing cmd** — go-task `defer:` fire on fail → tear-down survive smoke fail. No hand trap.
- **2 parallel CI jobs** — no `needs:`. BE/FE independent → fast. Both `ubuntu-latest`.
- **`actions/setup-uv@v3` + `enable-cache: true`** — astral-sh official, hash `uv.lock`. No manual cache action.
- **No Docker / Playwright in CI** — plan explicit ("CI does NOT run `compose-smoke`"; E2E = per-epic final task).
- **Action ver major (`@v4`/`@v3`)** — OSS, avoid SHA churn. Plan §5 endorse.

## Handover notes
- **Phase 0 done** — 6/6 tick. Repo ready for Phase 1.
- **go-task install** — Win: `winget install Task.Task`. New shell PATH refresh needed. README doc.
- **`compose-smoke` cost** — warm vol ~10s. Cold = T0.5 ~3-5 min ollama pull. Plan accept.
- **Cold proxy race** — `--retry-all-errors` swallow. Phase 1 touch vite proxy cfg → re-validate smoke.
- **CI gotcha lurk** —
  - uv.lock `>=3.12` resolve 3.14 local (T0.1). `setup-uv@v3` pick uv-managed Py default. If CI pin diff Py later → check chromadb wheel (onnxruntime native).
  - FE `npm ci` strict on lockfile drift. Vitest 3.x pin (T0.2); plan still say `^2` → flag open.
  - oxlint exit 0 despite 4 unicorn warn on `export {}` placeholder. CI fine. Stricter `--deny-warnings` later → fill placeholders.
- **No BE/FE src touched** — `/health` contract intact, FSD intact, no schema change.
- **Commit msg** — `feat(infra): task T0.6 | taskfile + CI baseline.` (plan §10). Commit on user req only.
- **Plan boxes** — T0.6 Verification + `**Task complete:** [x]` tick.

---

# 2026-05-15 — T1.1 — Agent Session 7

## What was done
- **Domain** — `domain/folder.py`: `Folder` frozen+slots dc, `__post_init__` reject blank path. 2 unit RED → GREEN.
- **App** — ports `application/ports/folder_repository.py`: `FolderRepositoryPort` Protocol + `FolderListResult` frozen dc + `FilesystemProbePort` Protocol. Errors `application/errors.py`: `FolderNotUsableError`/`FolderAlreadyExistsError`/`FolderNotFoundError`. Use cases `application/use_cases/{add,list,remove}_folder.py` — DI via ctor. AddFolder own uuid4 + tz=UTC. 7 unit AC-tag.
- **Mig** — `infrastructure/db/migrations/0002_create_folders.sql`: `folders(id PK, path UNIQUE, added_at)`.
- **Infra** — `repositories/sqlite_folder_repository.py`: `SqliteFolderRepository` take `Callable[[], Connection]`. `add` wrap IntegrityError → `FolderAlreadyExistsError`. `list` per-row try/except (`ValueError`/`TypeError`) → skip + flag `recovery_failed`. `fs/filesystem_probe.py` real `is_dir() and os.access(R_OK)`.
- **API** — schemas `api/schemas/folders.py`: `AddFolderRequest`/`FolderResponse`/`ListFoldersResponse` (Field alias `recoveryFailed` + populate_by_name). Router `api/folders.py` POST 201 / GET 200 / DELETE 204. `JSONResponse` `by_alias=True` for list. `api/deps.py` read `app.state.settings` → fresh `connect()` per req. `app.include_router(folders_router)`.
- **Tests** — 23/23 green (3 prior + 9 unit + 4 sqlite repo integ + 8 api integ). 4 ACs (001-001-001/002/003, 004-003-003) named. Ruff fmt+check clean.
- **Smoke local** — `LOCAL_RAG_DATA_DIR=./.devdata uv run uvicorn ...`. POST `sample-docs` abs → 201. GET → 1 folder. Restart → folder still there. recoveryFailed false.
- **Smoke compose** — `docker compose up -d --build backend`. `/health` 200. `POST /folders {"path":"/docs/sample"}` → 201. GET → folder w/ container path. `down` clean.
- **Plan box** — T1.1 Verification + `**Task complete:** [x]` tick.

## Key decisions
- **Conn-per-req via `Callable[[], Connection]`** — repo take factory, no shared conn. `api/deps.py` → `lambda: connect(s.sqlite_path)`. Dodge shared conn under FastAPI sync routes. Conn close in finally.
- **`recovery_failed` per-row catch in `list` only** — plan §6 explicit. `get`/`add`/`delete` raise normal. AC-004-003-003 contract (list = corrupt-cfg recovery surface).
- **`Annotated[..., Depends(...)]` FastAPI deps** — ruff B008 forbid `=Depends(...)` default. Use `AddFolderDep = Annotated[AddFolder, Depends(get_add_folder)]` alias. FastAPI ≥0.100 idiom.
- **`JSONResponse(...by_alias=True)`** — `response_model` + alias serialize via FastAPI fragile w/ populate_by_name. Bypass: pydantic obj → `model_dump(by_alias=True, mode="json")` → `JSONResponse`. Test `recoveryFailed in payload and recovery_failed not in payload` prove contract.
- **Path resolve in AddFolder, not domain** — `Path(path).expanduser().resolve(strict=False)` in use case. Domain pure (no FS). Stored path = abs resolved str.
- **`FolderAlreadyExistsError` raised by repo, not use case** — sqlite UNIQUE → repo catch IntegrityError → translate app-level. API → 409.
- **No `lru_cache` on settings, no `Depends(Settings)`** — T0.4 pattern. `app.state.settings` read per req via `Request.app.state`.
- **`uv run pytest` from `backend/`** — Bash CWD reset each call on Win. Use abs paths / PowerShell for multi-step smoke.

## Handover notes
- **T1.2 next** — Folder UI. BE contract: `POST /folders {path}` → 201 `{id,path,added_at}`; `GET /folders` → 200 `{folders:[...], recoveryFailed:bool}` **camelCase**; `DELETE /folders/{id}` → 204. Err → 400/404/409 `{detail:string}`.
- **Zod mirror camelCase** — `recoveryFailed` not `recovery_failed`. Test `test_get_response_uses_camelCase_recoveryFailed_key` guard.
- **Vite proxy intact** — `/api/folders` → BE `:8000/folders`.
- **`added_at` ISO-8601 UTC str in JSON** — Zod `z.string().datetime()` + `z.coerce.date()` if Date wanted.
- **No real BE in vitest** — mock `shared/api/folders.ts` at boundary per §3b.
- **Container path constraint** — POST in container = container-visible paths only (e.g. `/docs/sample` bind-mount). Host-path resolve at use-case via `Path.resolve` — no cross-OS magic.
- **Mig additive** — `0001_` + `0002_`. Yoyo pick new mig auto; old DB not invalid.

---

# 2026-05-15 — T1.2 — Agent Session 8

## What was done
- **shadcn primitives** — `npx shadcn@latest add dialog input label alert --yes` → `src/shared/ui/`. Barrel `src/shared/ui/index.ts` re-export all 4.
- **`entities/folder/`** — `model/folder.ts` Zod `FolderSchema {id,path,added_at}` + `Folder` type. Barrel + `entities/index.ts` real export.
- **`shared/api/folders.ts`** — `listFolders`/`addFolder`/`removeFolder` + `FolderApiError {status,detail}` + `ListFoldersResponseSchema` (camelCase `recoveryFailed`). `readDetail` parse `{detail}` body fallback statusText. Extend `shared/api/index.ts`.
- **`features/add-folder/AddFolderDialog`** — controlled `open`/`onOpenChange` + `onAdded(folder)`. shadcn Dialog+Description+Input+Label+Button+Alert. Submit guard `trim().length>0`. Catch `FolderApiError` → render destructive Alert `role="alert"`; success → reset + close.
- **`features/list-folders/FolderList`** — props `folders` + `onRemoved`. Empty → "No folders configured." `<ul>/<li>` row + ghost Button `aria-label="Remove folder {path}"`. 404 swallow → still `onRemoved`. Non-404 → `console.error`.
- **`pages/settings/SettingsPage`** — `useEffect` mount fetch `listFolders`, hold `folders`/`recoveryFailed`/`loadError`/`dialogOpen`. "Add folder" Button opens dialog. `recoveryFailed` → `role="status"` notice. Compose AddFolderDialog + FolderList. Local state mutate on add/remove (no refetch).
- **`pages/index.ts`** — add `SettingsPage` export.
- **`app/App.tsx`** — `useState<"home"|"settings">` + tiny `<nav>` 2 ghost buttons; default home.
- **Tests** — 20/20 green. AC-tagged: `AC-001-001-001`/`-002`/`-003` (Add+Settings), `AC-004-003-003` (Settings).
- **Verify** — `npm test` 5 files 20 tests pass. `tsc -b` clean. `oxlint` 3 pre-existing `export {}` warns (no T1.2 regress). `oxfmt` clean.
- **Smoke compose** — `up -d --build backend frontend`. Via `:5173/api/...`: add `/docs` 201, dup 409 w/ detail, `/does/not/exist` 400 w/ detail, delete 204, restart-backend persists. Tore stack down.
- **Plan boxes** — T1.2 Verification + Task complete + all Detailed Plan steps `[x]`.

## Key decisions
- **shadcn one-shot 4-primitive add** — single `npx shadcn add dialog input label alert --yes`. Faster + atomic vs 4 calls. Plan §1 endorse.
- **Controlled `open`/`onOpenChange` Dialog** — parent owns visibility. Easier to test (render w/ `open={true}` skips Trigger interaction) + decouples dialog state from feature internals.
- **`DialogDescription` added for a11y** — Radix warn "Missing Description or aria-describedby". Cheap fix, silences warn, test count unchanged.
- **`recoveryFailed` notice in SettingsPage (not FolderList)** — separation: FolderList = render concern; recovery signal = orchestration/page concern. Matches plan Step 6 spec.
- **404-on-remove swallow → still `onRemoved`** — concurrent-remove race: server already gone = idempotent UI behaviour. Plan spec.
- **No `react-router-dom`** — plan YAGNI. `useState<"home"|"settings">` switch. Phase 2+ may revisit.
- **Test mocks via `vi.spyOn(api, "fn")`, not `vi.mock`** — works because `shared/api/index.ts` re-exports named fns + `FolderApiError` class. Simpler than `vi.mock` async-orig dance, preserves `instanceof FolderApiError` checks.
- **TS strictness fixes** — `out.folders[0]?.path` (noUncheckedIndexedAccess); drop unused `waitFor` import in SettingsPage test.
- **PowerShell mojibake hazard** — `Get-Content`/`Set-Content` on UTF-8 md w/o `-Encoding utf8` on **read** = em-dash → `â€"` corruption. Reverted via `git checkout` then used `python -c` w/ explicit `encoding='utf-8'` for in-place tick. **Avoid PS for UTF-8 markdown edits**; use Edit tool or python.

## Handover notes
- **T1.3 next** — Document loaders for PDF/TXT/MD/DOCX. Pure BE, no FE touch. Loader port + 4 infra impls + filesystem walker. Pick FOSS offline libs per type (e.g. `pypdf`, builtin, `markdown-it-py`, `python-docx`).
- **Fixtures dir** — `backend/tests/fixtures/` needs small valid files per type + 1 corrupted PDF (truncated) + 1 unsupported (`.png`/`.zip`).
- **FE contract frozen** — `Folder {id,path,added_at}` + `FolderApiError {status,detail}` + `ListFoldersResponse {folders,recoveryFailed}` exported from `@shared/api`. T1.7 indexing UI can import + extend; do not rename.
- **Pre-existing oxlint warns** — 3 `unicorn(require-module-specifiers): Empty export specifier` on `src/shared/index.ts`/`src/widgets/index.ts` + 1 more. Will vanish when widgets/shared get real exports in later phases.
- **Compose smoke** — `docker compose -f docker/docker-compose.yml up -d --build backend frontend` from repo root. First boot slow if Ollama vol cold (T0.5 caveat). After T1.2 `up`, prior `/docs/sample` row from T1.1 still in `app-data` vol — not pollution, expected persistence.
- **Vite proxy `/api → :8000`** — works in compose (`VITE_PROXY_TARGET=http://backend:8000`) and local dev. FE tests do not hit proxy (mock fetch via `vi.stubGlobal`).
- **No BE change** — T1.1 endpoints + schemas + migrations untouched.
- **Plan boxes** — T1.2 Verification + `**Task complete:** [x]` all tick. T1.3+ untouched.

---

# 2026-05-15 — T1.3 — Agent Session 9

## What was done
- **Deps** — `pypdf>=4.0` + `python-docx>=1.1` runtime. `uv sync` → 4 pkg (lxml pulled by docx).
- **Fixtures** — `backend/tests/fixtures/loaders/`: `sample.txt`, `sample.md` hand. `sample.pdf`+`sample.docx` gen via committed `_gen_pdf.py`/`_gen_docx.py`. `corrupted.pdf` = `%PDF-1.4\n%garbage` + null bytes (pypdf raise `PdfStreamError`). `unsupported.png` = minimal 1x1 hex. `README.md` doc origin.
- **Domain** — `domain/document.py` `LoadedDocument` frozen+slots dc (`source_path`, `text`). 2 unit (round-trip + `FrozenInstanceError`).
- **App ports** — `application/ports/document_loader.py` `DocumentLoaderPort` Protocol + `DocumentLoadError(reason=...)`. `application/ports/filesystem_walker.py` `SkippedFile` + `WalkResult` (tuple) + `FilesystemWalkerPort` Protocol.
- **Loaders** — `infrastructure/loaders/{txt,markdown,pdf,docx}_loader.py`. Txt+MD = `Path.read_text(utf-8, strict)`. MD verbatim (no syntax strip). PDF = `PdfReader` + `page.extract_text() or ""` `"\n".join`. DOCX = `docx.Document` + `p.text` `"\n".join`. All catch + reraise `DocumentLoadError(reason=...)`. 5 unit AC-tag (`AC_001_002_001` x4, `AC_001_002_003_pdf_corrupted`).
- **Walker** — `infrastructure/fs/filesystem_walker.py` `FilesystemWalker(loaders={ext: loader})` + `default_walker()` factory. `rglob("*")` recurse, `is_file()` filter, `os.access(R_OK)` check, `suffix.lower()` lookup → unsupported skip OR loader probe → parse_error skip. `Path.resolve()` for abs paths. 4 integ AC-tag (`AC_001_002_001/002/003` + recursion smoke).
- **Tests** — `uv run pytest` 34/34 pass (3 prior + 9 unit/integ pre + 11 new for T1.3 minus init test reuse). Ruff check + format clean.
- **Plan box** — T1.3 Verification + Task complete.

## Key decisions
- **`pypdf` (MIT) + `python-docx` (MIT)** — both FOSS offline actively maintained. Picked over pdfminer.six (heavier) + docx2txt (less maintained).
- **PDF fixture gen via pypdf** — hand-craft PDF reliable + small + reproducible. `_gen_pdf.py` uses `PdfWriter.add_blank_page` + raw `BT/Tj/ET` content stream → `extract_text() == "hello from pdf"`. Verified.
- **Corrupted PDF = header + garbage** — pypdf raise `PdfStreamError("EOF marker not found")` → triggers walker `parse_error` path.
- **Markdown verbatim** — keep source as-is, no strip. Reason: preserve heading/bullet semantics for chunker downstream. YAGNI on a parser.
- **Walker invokes loader during walk** — explicit decision (plan §Step 6). Cost: re-load at T1.4 IngestOne. Benefit: corrupt files surface in walk summary immediately for AC-001-002-003. Documented in walker docstring.
- **Walker `supported_files` excludes parse-error files** — they appear ONLY in `skipped` w/ `reason="parse_error: ..."`. Matches AC text "that single file is skipped".
- **Broad `except Exception` in pdf/docx loaders** — pypdf/python-docx can raise non-`PyPdfError` types under malformed input. Catch + wrap as `DocumentLoadError`. Specific exc types caught first for clarity.
- **Loader return = `LoadedDocument(source_path, text)` only** — no per-chunk metadata yet. Plan said "per-chunk-metadata-friendly fields" but YAGNI till T1.4 chunker exists. Text + path enough for chunker to attribute snippets later.
- **No domain validation on `LoadedDocument`** — empty text/path allowed (PDFs w/ empty pages render `""`). Walker decides skip; VO stays pure.
- **`kw-only` loader signatures (`*, path`)** — match port Protocol style + existing repo idiom.

## Handover notes
- **T1.4 next** — Embedding + vector pipeline. `Embedder` port + Ollama adapter calling `all-minilm:22m`. Chunker (deterministic chunk IDs req). `IngestOne(file) -> IngestResult` façade `load → chunk → embed → upsert`.
- **Walker re-loads at T1.4** — T1.3 contract is paths-only (walker probes via loader for validation but discards text). T1.4 `IngestOne` re-reads file. If perf issue surfaces in profiling, refactor to pass text forward — but contract is explicit now.
- **Loader instances reusable** — stateless, no init args. `default_walker()` builds one per type, shared. Fine.
- **`DocumentLoaderPort` Protocol method `load(*, path: str)`** — fakes/stubs in future tests must mirror.
- **`DocumentLoadError.reason` always set** — walker reads `err.reason` for skip msg. Loader impls must pass non-empty `reason=`.
- **Fixture regen** — `uv run python tests/fixtures/loaders/_gen_pdf.py` + `_gen_docx.py`. Generators committed but optional to run. Outputs committed binary.
- **`backend/tests/unit/infrastructure/loaders/__init__.py`** — new dir, needs `__init__.py` (added) for pytest discovery under pkg layout.
- **Ruff fixed 2 things auto** — unused `TextStringObject` import in `_gen_pdf.py`, import order in walker. Both `--fix`-able, applied.
- **3 deprec warnings in test output** — yoyo sqlite3 datetime adapter (Py 3.12+), chromadb `asyncio.iscoroutinefunction` (Py 3.16), pypdf gen page. All internal, harmless, leave.
- **No FE / compose / DB / API change** — T1.3 pure BE app + infra. `/health`, `/folders/*` contracts intact. No new migrations.
- **Plan boxes** — T1.3 Verification + `**Task complete:** [x]`.

---

# 2026-05-15 — T1.4 — Agent Session 10

## What was done
- **Deps** — `httpx>=0.27` runtime (was dev-only). `uv sync` OK.
- **Settings** — `ollama_base_url`/`ollama_embed_model`/`chroma_collection` add to `infrastructure/config.py`. Env `LOCAL_RAG_OLLAMA_BASE_URL`/`_EMBED_MODEL`/`_CHROMA_COLLECTION`. Defaults: `http://ollama:11434`, `all-minilm:22m`, `documents`.
- **Domain** — `domain/chunk.py` `Chunk` frozen+slots dc `(id, source_path, ordinal, text)`. 2 unit (round-trip + frozen).
- **App ports** — `ports/chunker.py` `ChunkerPort`. `ports/embedder.py` `EmbedderPort` + `EmbedderError(reason=...)`. Extend `ports/vector_store.py` w/ `upsert(...)` + `delete_by_source_path(...)`. `add` kept (back-compat).
- **Infra chunker** — `infrastructure/chunking/recursive_chunker.py` `RecursiveCharacterChunker(chunk_size=800, chunk_overlap=100)`. Recursive split `["\n\n","\n",". "," ",""]` → merge w/ overlap carryover. Chunk ID = `sha256(f"{path}\x00{ord}\x00{normalised}")[:32]` where normalised = `" ".join(text.split())`.
- **Infra embedder** — `infrastructure/embedding/ollama_embedder.py` `OllamaEmbedder(*, base_url, model, timeout_s=60, client=None)`. POST `/api/embed` `{model,input}` → resp `{embeddings:[[...]]}`. Empty `texts` → `[]` no HTTP. `httpx.HTTPError` → `EmbedderError("http_error:")`. Non-200 → `EmbedderError("status_NNN:")`. Len mismatch → `EmbedderError("invalid_response:")`. `httpx.MockTransport` DI for tests.
- **Chroma** — `chroma_client.py` `upsert(...)` → `collection.upsert(...)`. `delete_by_source_path(...)` → `collection.delete(where={"source_path": path})`.
- **App use case** — `application/use_cases/ingest_one.py` `IngestOne` + `IngestResult(path,status,chunks_written,reason)` + `IngestStatus{SUCCESS,SKIP,FAIL}`. Flow: suffix → SKIP(unsupported_type) | load → FAIL(parse_error) | chunk → SUCCESS 0 if empty | embed → FAIL(embed_error) | get_or_create → delete_by_source_path → upsert. Metadata `{source_path, ordinal:str}`.
- **Tests** — `unit/domain/test_chunk.py` (2). `unit/infrastructure/chunking/test_recursive_chunker.py` (7: empty/short/long-overlap/id-stable/id-changes/id-whitespace-norm/ordinals-seq). `unit/infrastructure/embedding/test_ollama_embedder.py` (5: empty-no-http/post-body/http-err/non-200/len-mismatch). `unit/application/use_cases/test_ingest_one.py` (5: skip/parse/embed/empty/happy-path-call-order). `integration/test_ingest_one_chroma.py` (5: writes-queryable/re-ingest-no-dup/modified-replace/png-skip-no-write/corrupted-pdf-fail-no-write).
- **Verify** — `uv run pytest` 58/58 green (was 34/34 pre-T1.4 → +24). `ruff check` clean. `ruff format` reformat 4 files → clean. No new compose svc.
- **`.env.example`** — add `LOCAL_RAG_OLLAMA_EMBED_MODEL=all-minilm:22m` (LOCAL_RAG_OLLAMA_BASE_URL already there from T0.5).
- **Plan boxes** — T1.4 Verification + Task complete. Lines 100-232 ticked via py regex.

## Key decisions
- **Chunk ID = `sha256(...)[:32]`** — plan-recommended formula. 32 hex chars = 128 bits, collision-safe. Hash input includes whitespace-normalised text → trivial reformatting no-op on upsert.
- **Whitespace normalisation in ID hash but NOT in `Chunk.text`** — preserve original text for retrieval display; normalise only for dedupe key. Test `test_chunk_id_normalises_whitespace` lock contract.
- **Recursive split hand-rolled (no LangChain)** — LangGraph slated T1.5, full langchain dep YAGNI for chunker alone. ~35 LOC algo, separators `["\n\n","\n",". "," ",""]` standard LC-style.
- **`chunk_overlap >= chunk_size` raises** — ctor guard. Bad config → fail-fast not silent infinite loop.
- **`delete_by_source_path` BEFORE upsert** — plan §7.3 step 6. Matches "updated source content replaces existing vectors". Chroma `delete(where={...})` + `upsert` not atomic — acceptable for single-writer per-run model.
- **Metadata `ordinal: str(...)`** — Chroma metadata accepts `str|int|float|bool`. Used `str` for FE-side stable JSON parse (matches existing `metadatas: list[dict[str,str]]` port signature). T1.5 retrieval may revisit.
- **`EmbedderError.reason` prefixed** — `http_error:`/`status_500:`/`invalid_response:` discriminator for orchestrator (T1.5) to classify failures.
- **`status_code != 200` not `>= 400`** — Ollama only returns 200 on success per API contract. Stricter check, easier debug on 3xx redirects.
- **`text[:200]` truncate in status err** — avoid blowing up logs on HTML 500 pages.
- **Stub embedder = `[len(t), 0, 0]`** — integration test deterministic + 3-dim small → fast Chroma. Real Ollama emit 384-dim; not relevant to upsert semantics.
- **No `add()` removal** — old `VectorStorePort.add` left; protocol additive. T1.5 will migrate retrieval consumer to `upsert`.
- **No FastAPI wiring** — plan §10 explicit. Composition root untouched (`api/`, `main.py`, FE 0 change). T1.5/T1.6 will wire.
- **Settings defaults match compose env** — no `.env.example` add needed for `BASE_URL` (T0.5 already). Added `EMBED_MODEL` per plan §11.4 (plan said "if missing, add" — was missing the `LOCAL_RAG_`-prefixed form).
- **`pyproject.toml` move `httpx`** — was `[dependency-groups].dev`. Removed from dev (kept once in runtime, no duplicate). pytest-side import works fine via runtime dep.

## Handover notes
- **T1.5 next** — `RunIndexing` LangGraph orchestrator. Discover pass (walker → total) + Process pass (IngestOne per file → counters). Folder-level missing/unreadable handling. Partial-progress discard (staging collection OR run-id tagging) on catastrophic fail. New SQLite migration `0003_create_indexing_runs.sql` w/ `indexing_runs` + `indexing_run_items` tables.
- **`IngestOne` ready for orchestrator** — DI ctor accepts loader map + ports. T1.5 composition: build once at app boot, reuse per file. Stateless across calls.
- **`collection_name: str` injected, not config-read** — orchestrator passes per-run name (staging strategy) or default (`settings.chroma_collection`). Don't hardcode.
- **Chunk ID stability prerequisite** — T1.5 staging-swap strategy needs IDs deterministic so re-ingest into new collection produce identical IDs. Confirmed by `test_chunk_id_stable_for_same_content`.
- **`delete_by_source_path` semantics** — purges ALL chunks for that path in a single collection. If T1.5 picks staging-collection strategy, delete unneeded (fresh collection). If run-id tag strategy, replace `delete_by_source_path` w/ `delete(where={"run_id": old, "source_path": path})` — IngestOne would need a `run_id` parameter. Decide at T1.5 start, may refactor `IngestOne` signature.
- **Removed-file cleanup OUT OF SCOPE** — plan repeats this. T1.5 may add as a separate pass (compare walker output vs distinct `source_path` in Chroma → delete missing). Do not bolt onto IngestOne.
- **Real Ollama NEVER in tests** — `httpx.MockTransport` for embedder unit tests. Integration uses stub embedder. T1.8 Playwright = only place real Ollama runs.
- **`IngestResult.chunks_written`** — counts chunks for THIS call. For run summary, orchestrator sums. SUCCESS w/ 0 chunks = empty file (AC-001-004-003 zero-file folder relies on this not being an error).
- **Reason string format** — `unsupported_type: .png` | `parse_error: <loader-msg>` | `embed_error: <embedder-reason>`. Stable for T1.5 indexing_run_items.reason column.
- **httpx now runtime dep** — FE `npm`/dockerfile unaffected. BE Dockerfile `uv sync --frozen --no-dev` picks it up auto on rebuild.
- **3 deprec warns persist** — same as T1.3 session. Not new, leave.
- **Plan boxes** — T1.4 ticked. T1.5+ untouched.

---

# 2026-05-15 — T1.5 — Agent Session 11

## What was done
- **Run schema** — `indexing_runs` + `indexing_run_items` mig. SQLite repo persists run status, counts, item outcomes.
- **Run domain/ports** — `IndexingRun`, `IndexingRunItem`, status/outcome enums, clock port, run repo port.
- **LangGraph orchestration** — `RunIndexing` graph: discover → process → finalize. Discover sets total before file ingest. Process updates counts after each file.
- **Failure cleanup** — per-run `run_id` metadata tagging. On catastrophic fail, delete `where={"run_id": run_id}` then restore pre-ingest source snapshots, so prior successful vectors survive same-ID upserts.
- **IngestOne compat** — `run_id: str | None = None` added. `None` keeps T1.4 behaviour. Set value writes metadata.
- **Vector store** — `delete_by_run_id`, source snapshot, restore snapshot.
- **Tests** — unit AC coverage for unsupported, corrupt, missing folder, progress total, summary counts, empty folder, catastrophic fail, counts invariant. Integration covers real SQLite + Chroma + loaders happy path and failed-run vector cleanup.
- **Verify** — `uv run pytest` 74/74. `uv run ruff check src tests` clean. `uv run ruff format --check src tests` clean. Compose backend build + `/health` 200 via `curl.exe`.

## Key decisions
- **Per-run tagging kept** — matches locked plan. Snapshot/restore added because fixed chunk IDs + upsert can overwrite prior run metadata before fail cleanup. AC needs previous success queryable after fail.
- **Counts contract** — `total = supported files + walker rejected files`; folder missing not in total. `processed + skipped + failed == total` on completion.
- **Folder errors** — missing/unreadable folder saved as `folder_missing` item with `folder_missing_or_unreadable`, run continues.
- **Walker parse errors** — persisted as item outcome `failed`; run status still `succeeded` unless catastrophic exception escapes graph.
- **No API/scheduler/UI** — T1.6/T1.7 own trigger lifecycle and display.

## Handover notes
- T1.6 wire `RunIndexing` into composition root. Need build `IngestOne`, `SqliteIndexingRunRepository`, `ChromaVectorStore`, `SystemClock`, `default_walker`, `FilesystemProbe`.
- Status endpoint can read current/last run from new repo, but repo only has `get(run_id)` today. T1.6 may need `latest()` or scheduler-held current id.
- Document count endpoint likely use Chroma distinct `source_path`; no helper exists yet.
- `Invoke-RestMethod` first health smoke got transient closed connection while backend warming; backend logs + `curl.exe -fsS http://localhost:8000/health` returned `{"status":"ok"}`.

---

# 2026-05-15 — T1.6 — Agent Session 12

## What was done
- **Scheduler** — `IndexingScheduler` added. In-process lock blocks second run, returns same `run_id`, clears current on success or error.
- **API** — `/indexing/runs`, `/indexing/runs/current`, `/indexing/documents/count` added. 409 body = `{"detail":"indexing already running","run_id":"..."}`.
- **Startup** — `create_app` factory + lifespan composition builds repos, Chroma, loaders, embedder, `RunIndexing`; starts background indexing when folders exist.
- **Counts** — Chroma distinct `source_path` metadata count added for document-count endpoint.
- **Tests** — repo latest, Chroma count, scheduler lock, `run_id` pass-through, API AC tests all green.
- **Smoke** — compose backend health 200, startup run succeeded, document count 1, concurrent POST produced 409, stack down.

## Key decisions
- **`create_app` factory** — test seam for `Settings`, stub embedder, scheduler override; `app = create_app()` remains production import.
- **`RunIndexing(run_id=...)`** — scheduler owns id before background submit, so API can return stable id immediately.
- **`latest()` repo method** — idle status endpoint returns most recent run by `started_at DESC, rowid DESC`.
- **Lock semantics** — `_current_run_id` guarded by `threading.Lock`; executor callback clears in `finally`, including exception path.
- **Document count** — computed live from Chroma metadata distinct `source_path`; no cache.
- **Executor adapter** — lifespan captures running loop, scheduler uses `loop.run_in_executor(None, fn)`.

## Handover notes
- T1.7 status payload: `{id,status,total,processed,skipped,failed,started_at,finished_at,error_reason}`.
- Poll `/indexing/runs/current` while `status=="running"`; stop on `succeeded` or `failed`.
- Re-index button: POST `/indexing/runs`; 201 starts/polls returned run, 409 means show "indexing is already underway" and poll `run_id`.
- Document count: GET `/indexing/documents/count` returns `{count:number}`; use in complete summary.

---

# 2026-05-15 - T1.7 - Agent Session 13

## What was done
- **Indexing API client** - `shared/api/indexing.ts` added Zod schemas, typed errors, current-run/count/start-run calls.
- **Status widget** - `widgets/indexing-status` added live progress, terminal summary, zero-file state, failed-run retry guidance, and 2s active-run polling.
- **Re-index feature** - `features/reindex` added button with pending state, already-running notice, and generic error alert.
- **Settings composition** - Settings page now shows Indexing section, Re-index button, and status widget; refresh key bumps after start/already-running.
- **shadcn progress** - `@shadcn/progress` added to `shared/ui`; shared barrels now export real surfaces.
- **Tests** - API client, widget, feature, and Settings tests added for AC-001-003 and AC-001-004 UI behaviours.

## Key decisions
- **Polling cadence = 2000ms** - fresh enough for local indexing, low request noise. Widget polls only while `status === "running"`, stops on terminal states.
- **No run yet = document-count summary** - `GET /indexing/runs/current` 404/204 treated as `null`; widget still fetches count for empty initial UI.
- **409 handling** - `IndexingAlreadyRunningError` exposes `runId`; button shows non-blocking `role="status"` notice text `indexing is already underway`.
- **Summary count source** - completed state shows run `processed`/`skipped` plus live document count from `/indexing/documents/count`.

## Handover notes
- Verify passed: `npm test` 8 files / 39 tests, `npm run build`, `npm run lint`, `npm run format:check`, `uv run pytest` 89 tests, `uv run ruff check src tests`, `uv run ruff format --check src tests`.
- Compose smoke passed: frontend `/` 200, backend `/health` ok, current indexing run succeeded with `processed=1`, document count `1`, manual POST started a run and it completed.
- Stack started for smoke was stopped with `docker compose -f docker/docker-compose.yml down`.
- API contract assumed from T1.6: status fields use snake_case timestamps/error fields; 409 body is `{detail, run_id}`.

---

# 2026-05-15 - T1.8 - Agent Session 14

## What was done
- **Compose-owned E2E** - Playwright global setup/teardown now runs `docker compose -p local-rag-e2e -f ../docker/docker-compose.yml down -v --remove-orphans`, `up --build -d`, waits on backend `/health` + frontend `/`, then tears down with volumes.
- **Golden-path spec** - `frontend/tests/e2e/ingestion.spec.ts` seeds one txt file, adds `/docs/sample/<id>` through Settings UI, re-indexes, asserts 1 indexed / 0 skipped / 1 queryable, adds one md file, re-indexes again, asserts 2 / 0 / 2.
- **Playwright config** - Compose replaces Vite `webServer`; E2E runs non-parallel with 120s test timeout + 30s expect timeout.
- **Settings route shim** - App now honors `/settings` URL and nav updates browser history, so E2E can load Settings directly.

## Key decisions
- **Fixture mapping** - Host `sample-docs/<id>` maps to backend `/docs/sample/<id>` via existing compose bind mount.
- **Lifecycle isolation** - `local-rag-e2e` project + `down -v` before/after keeps SQLite/Chroma clean for every E2E run.
- **No query/chat assertion** - T1.8 only verifies ingestion count/summary path; Phase 2 owns chat queryability.

## Handover notes
- Verify passed: `npm test` 8 files / 39 tests, `npm run lint`, `npm run format:check`, `npm run build` (needed escalation because sandbox blocked Vite config read), `npx playwright test` 2 tests / 2 passed using 1 worker (needed escalation for Docker daemon access).
- First sandboxed Playwright run failed before setup because Docker config/daemon access was denied. Escalated rerun passed cleanly; no Ollama/model-pull rerun needed.
- `git status` unavailable in sandbox due dubious ownership for this repo path/current user mismatch; avoid using git unless safe.directory is configured.

---

# 2026-05-15 - T2.1 - Agent Session 15

## What was done
- **Answer graph** - `AnswerQuestion` LangGraph added: embed query -> vector search -> assemble context -> prompt LLM.
- **Citations** - `Citation` domain model added. One retained row = one citation, even same source file.
- **LLM port** - `ChatModelPort` + `ChatModelError` added. Ollama `/api/generate` streaming adapter added for app wiring.
- **Vector metadata** - `QueryResult` now carries `metadatas`; Chroma query includes documents, distances, metadatas.
- **Retrieval config** - `retrieval_top_k`, `retrieval_min_similarity`, `ollama_chat_model` settings + `.env.example` entries added.
- **Composition root** - `app.state.answer_question` built during lifespan with existing embedder/vector store + Ollama chat adapter.
- **Tests** - Unit fakes cover grounded answer, no relevant docs refusal, same-file distinct citations. Real Chroma integration covers prompt snippets + attribution.
- **Plan boxes** - T2.1 verify + task complete ticked.

## Key decisions
- **Similarity metric** - cosine-distance style over L2-normalised embeddings. Lower Chroma distance = more relevant. Similarity = `1.0 - distance`; pass threshold when `similarity >= min_similarity`.
- **Refusal path** - normal answer stream with one token: `I cannot answer from the available documents.` No citations. LLM not called.
- **Prompt scope** - includes grounding instruction, numbered context blocks, optional history verbatim only when non-empty, latest question.
- **History minimal** - no trimming, no persistence. T2.6 owns budget/window policy.
- **Adapter added now** - Ollama chat adapter exists so T2.2 can stream real tokens from `AnswerQuestion`; no HTTP route yet.

## Handover notes
- T2.2 can read `app.state.answer_question` and map `answer_tokens_stream` to SSE `token` events, then emit one `citation` event per `Citation`.
- Empty/whitespace input, SSE contract, cancellation registry, mid-stream error mapping remain T2.2 scope.
- `ChatModelError` should map to `llm_stream_lost` or model-specific SSE error in T2.2.
- `git status` still blocked by dubious ownership; configure safe.directory before commit if needed.
- Verify passed: `uv run pytest` 93/93, `uv run ruff check src tests`, `uv run ruff format --check src tests`.

---

# 2026-05-15 - T2.2 - Agent Session 16

## What was done
- **Chat SSE endpoint** - `/chat/messages` added. Empty/blank `question` returns 400 `empty_input`; valid req streams `token`, `citation`, `done`.
- **Stream failure path** - `ChatModelError` mid-stream maps to terminal `error` event code `llm_stream_lost`; prior tokens stay emitted.
- **History pass-through** - API converts req history to `ChatMessage` list, passes verbatim; empty history stays empty.
- **Message ids** - Server UUID hex `message_id` emitted in first empty `token` event; same id used for all token/citation/done events.
- **Cancel registry** - Thread-safe `ChatCancellationRegistry` added + app state wiring; route registers before stream, unregisters on complete/error. No stop endpoint yet.
- **Contracts** - Backend Pydantic chat schemas + compact SSE formatter added. Frontend Zod mirror added under `shared/api/chat.ts`.
- **Tests** - Backend integration covers AC empty input, happy stream order, mid-stream fail, empty/non-empty history, registry cleanup. Unit tests cover registry dup/unregister/concurrent registration. Contract tests cover SSE format. Frontend tests cover Zod chat payloads.
- **Plan boxes** - T2.2 verification + detailed checklist ticked.

## Key decisions
- **First event = empty `token`** - Avoid new `start` event; matches plan + conventions while giving T2.3 `message_id`.
- **No question mutation** - Schema preserves valid whitespace; only route uses `.strip()` for empty-input guard.
- **No indexing guardrail** - T2.2b owns `indexing_in_progress`; chat route does not check scheduler/docs count.
- **No cancellation semantics yet** - Registry exists for T2.3; stream does not stop on registry event in this task.
- **SSE JSON compact** - `json.dumps(..., separators=(",", ":"))`; Pydantic uses `model_dump(mode="json")`.

## Handover notes
- T2.3 can use `app.state.chat_cancellation_registry` and `message_id` emitted by first token event.
- Manual smoke used compose stack and `curl.exe -N` with stdin body because PowerShell quoting mangled inline JSON:
  `@{ question = 'What documents are indexed?'; history = @() } | ConvertTo-Json -Compress | curl.exe -N -X POST http://localhost:8000/chat/messages -H 'Content-Type: application/json' --data-binary '@-'`
- Smoke output showed `event: token` empty id event, refusal token, then `event: done`. No citations because no relevant docs available.
- Verify passed: `uv run pytest` 106/106, `uv run ruff check src tests`, `uv run ruff format --check src tests`, `npm test` 42/42, `npm run lint`, `npm run format:check`, compose manual `curl -N`.

---

# 2026-05-15 - T2.2b - Agent Session 17

## What was done
- **Chat guardrail** - `/chat/messages` now checks scheduler running + zero queryable docs before message id. Emits terminal `indexing_in_progress` SSE error. No answer call, no registry entry.
- **Tests** - Added AC test for running + zero docs -> one error event, no tokens. Added pass-through test for running + existing docs -> normal token/done stream.
- **Count helper** - Shared queryable doc count helper moved to API deps. Indexing count endpoint and chat guard use same Chroma source-path count.
- **Plan boxes** - T2.2b verification + task complete ticked.

## Key decisions
- **No message id on refusal** - Refusal happens before stream generation starts. Matches task: no in-flight generation to stop.
- **Existing docs unblock chat** - Running scheduler only blocks when Chroma has zero distinct `source_path` values.
- **UI untouched** - T2.4 owns generic inline error handling.

## Handover notes
- Verify passed: `uv run pytest` 108/108, `uv run ruff check src tests`, `uv run ruff format --check src tests`.
- Ruff first hit uv cache permission in sandbox; escalated rerun clean after line-length patch.

---

# 2026-05-15 - T2.3 - Agent Session 18

## What was done
- **Stop endpoint** - `POST /chat/messages/{message_id}/stop` added. Active + finished ids return 204; unknown id returns 404 `message_not_found`.
- **Cancel registry** - `stop()` added with `active` / `finished` / `not_found`; `unregister()` now marks finished ids for idempotent stop.
- **Cancel plumbing** - API passes per-message `threading.Event` through `AnswerQuestion` into `ChatModelPort`.
- **Clean stop stream** - Cancelled generation skips citations, ends with `done` status `stopped`; partial tokens stay valid.
- **Ollama cancel** - adapter checks cancel event while streaming, exits clean, no `ChatModelError` for user stop.
- **Tests** - Registry unit tests, use-case cancel pass-through test, API stop tests added.
- **Plan boxes** - T2.3 verification + task complete ticked.

## Key decisions
- **Finished stop = 204** - idempotent choice from task. Registry keeps finished ids after normal unregister.
- **No new SSE type** - stop uses existing `done` event with `status: "stopped"`.
- **Cancel wins over citations** - once stopped, no citation events emit after partial answer.
- **HTTPX ASGI stream limit** - active stop test drives `_stream_chat()` in thread, then calls real stop route against same app registry; avoids in-memory transport buffering whole stream.

## Handover notes
- Verify passed: `uv run pytest` 116/116, `uv run ruff check src tests`, `uv run ruff format --check src tests`.
- `git status` still blocked by dubious ownership. Configure safe.directory before commit if needed.
- T2.4 can call stop endpoint from UI; backend contract is ready.

---

# 2026-05-15 - T2.4 - Agent Session 19

## What was done
- **Chat stream client** - frontend `shared/api/chat.ts` now parses POST SSE chunks, validates `token` / `citation` / `warning` / `error` / `done`, maps HTTP errors to `ChatApiError`, calls stop endpoint.
- **Message entity + session state** - `entities/message` added; `useChatSession` appends user msg, streams assistant tokens in-place, keeps partial on error/stop, blocks concurrent sends, sends in-memory history.
- **Stop UI** - `StopGenerationButton` added with shadcn `Button` + lucide `Square`; visible only during streaming.
- **Chat page/widget** - default route now Chat. `ChatPanel` has msg list, textarea input, disabled empty send, inline empty prompt, inline stream error.
- **Tests** - API parser, hook, stop btn, chat panel, chat page, app route tests added/updated.

## Key decisions
- **POST stream, no EventSource** - endpoint needs JSON body, so client reads `Response.body` with reader + `TextDecoder`; parser handles split SSE frames.
- **First empty token = backend msg id** - UI swaps local assistant id to backend `message_id`; stop uses active id.
- **Citations ignored by UI for now** - parser validates/preserves event shape, but panel renders no citation UI. T2.5 owns citations.
- **Stop is cooperative** - button only calls stop endpoint; partial text stays until backend emits `done: stopped`.
- **Manual smoke not complete** - no local app/backend available on `localhost:5173` / `8000`; T2.4 task complete left unchecked.

## Handover notes
- Verify passed: `npm test` 60/60, `npm run lint`, `npm run format:check`, escalated `npm run build`, `uv run pytest` 116/116, `uv run ruff check src tests`, `uv run ruff format --check src tests`.
- Manual smoke passed against Vite dev server on `127.0.0.1:4173` with Playwright browser + mocked POST SSE stream: empty send disabled, token `Alpha` rendered, Stop visible, stop endpoint called, partial text preserved, `Stopped` rendered.
- T2.4 plan manual smoke + task complete now ticked.
- Build/dev server needed escalation because sandbox blocked Vite config read, same known issue from prior sessions.
- `git status` still blocked by dubious ownership. Configure safe.directory before commit if needed.

---

# 2026-05-15 - T2.5 - Agent Session 20

## What was done
- **Citation entity** - `entities/citation` add. Zod schema mirror backend payload minus `message_id`. Re-export via `entities/index.ts`.
- **Message extend** - `ChatMessage.citations?: Citation[]` add. Re-export untouched (type-only spread already cover).
- **Reducer** - `chatSessionReducer` handle `citation` event. Append payload (strip `message_id`) to assistant msg whose `id === message_id`. Init array if absent. No dedupe.
- **UI** - `MessageBubble` render `CitationsRegion` when assistant + `citations.length > 0`. Markers = numbered `[n]` shadcn `Button variant="outline" size="sm"`, `aria-expanded` toggle, `aria-label="Citation N: filename"`. Per-marker expand panel show filename heading + full snippet pre-wrapped. Independent toggle via `useState<Set<number>>` scoped to bubble.
- **Refusal path** - No citations region rendered when `citations` undefined/empty.
- **Tests** - Citation schema unit tests (valid + null ordinal + missing/empty filename reject). Reducer tests (single append / same-source distinct / refusal undefined). ChatPanel tests for AC-002-003-001/002/003/004.

## Key decisions
- **No dedupe** - Each citation event = one entry. AC-002-003-003 keep distinct snippets.
- **No new shadcn primitive** - Use existing `Button` outline variant; plain `<div>` panel. Avoid adding Collapsible.
- **Toggle state local to bubble** - `useState<Set<number>>` per `MessageBubble` instance; remount per message id, no global store needed.
- **Marker aria-label include filename** - Disambiguates buttons in RTL queries; passes screen reader needs.
- **Strip `message_id` at reducer** - `ChatMessage.citations` shape matches `Citation` entity (no `message_id`).

## Handover notes
- Verify passed: `npm test` 71/71, `npm run lint`, `npm run format:check`, `npm run build`. Playwright smoke (mocked SSE) confirm markers visible, click expand snippets independently.
- Smoke screenshot: `.task/evidence/t2.5-citations-smoke.png`.
- Vite preview + build still need escalation for config read (same as T2.4 handover).
- T2.6 next - multi-turn context with window-trim. Backend-heavy; frontend already pass full history via `useChatSession.buildHistory`.

---

# 2026-05-15 - T2.6 - Agent Session 21

## What was done
- **Prompt-window service** - `application/services/prompt_window.py` add. `estimate_tokens` = ceil(len/4). `trim_history` drops oldest one at a time until summed estimate <= budget.
- **QuestionTooLargeError** - new exception in `application/errors.py`.
- **AnswerQuestion budgets** - constructor now require `input_budget_tokens` + `context_reserve_tokens`. `__call__` raise `QuestionTooLargeError` when `question_tokens + reserve >= budget`. `_prompt_llm` compute `history_budget = budget - reserve - context_tokens - question_tokens` and trim history before render.
- **Chat API** - `_stream_chat` catch `QuestionTooLargeError` after empty token event, emit terminal `error` SSE `code="question_too_large"`, `recoverable=False`. Registry cleanup via existing `finally`.
- **Config + wiring** - `Settings.chat_input_budget_tokens=4096`, `chat_context_reserve_tokens=1500`. `main.py` pass both into `AnswerQuestion`. `test_answer_question_chroma.py` constructor call updated.
- **Conventions** - §8 error table extend with `question_too_large` row.
- **Tests** - `tests/unit/application/services/test_prompt_window.py` new (5 tests). `test_answer_question.py` extend with AC-002-004-001 / AC-002-004-002 / QuestionTooLarge. `test_chat_api.py` extend with AC-002-004-002 SSE-error test. `test_sse_events.py` extend with `question_too_large` contract assert.
- **Manual smoke** - `task up`. Add `sample-docs/alpha.txt`. POST `/api/indexing/runs` -> succeeded, 2 docs. Q1 `"What is alpha?"` -> tokens stream, `citation` event for `alpha.txt`, `done complete`. Q2 follow-up with history -> answer expand on alpha topic with citation. `task down`.
- **Plan boxes** - T2.6 verification (tests + manual) + detailed checklist + step 10 sub-boxes + task complete all ticked.

## Key decisions
- **Char-based token heuristic** - `CHARS_PER_TOKEN=4`, ceil. Deterministic, model-agnostic, no extra dep. phi3 BPE not exposed offline; this fits budget-decision precision.
- **Trim happen after retrieval** - `_prompt_llm` subtract `context_tokens` from budget so retrieved snippets share the same window. Order preserved; never reorder.
- **Drop one msg at a time** - role-agnostic. Latest user turn is the question (not in history list), so it is never dropped by `trim_history`.
- **Inner try inside `_stream_chat`** - `QuestionTooLargeError` raised by `answer_question(...)` call; caught and turned into terminal SSE error; `finally` still unregister id.
- **Lazy import inside `AnswerQuestion`** - `prompt_window` import inside methods to avoid circular import (`prompt_window` imports `ChatMessage` from `answer_question`).
- **Frontend untouched** - generic `error` handler already surfaces `event.payload.message` from T2.4.
- **Vague follow-up gotcha** - bare `"tell me more about that"` get refusal because retrieval against vague phrase pull nothing. Adding small topic hint (`"...how alpha is used in finance"`) make retrieval hit `alpha.txt` and history give context. AC-002-004-001 ("addresses prior topic") satisfied. Pure-vague follow-up is RAG retrieval limit, not multi-turn bug.
- **Sample folder host path** - `sample-docs/` on host map to `/docs/sample` read-only in container. Add new doc on host side, then trigger reindex via API.

## Handover notes
- Verify passed: `uv run pytest` 126/126, `uv run ruff check src tests`, `uv run ruff format --check src tests`, `npm test` 71/71, `npm run lint`, `npm run format:check`. `task up` + manual smoke + `task down` clean.
- **Compose path gotcha** - first attempt blamed sandbox for `open docker-compose.yml: The system cannot find the file specified.`. Root cause = file lives at `docker/docker-compose.yml`, not repo root. Use `task up` / `task compose-smoke` or `docker compose -f docker/docker-compose.yml ...`. `task compose-smoke` good for health-only check.
- T2.7 next - Playwright golden-path. Spec must seed a tiny known doc, run indexing, ask question, assert stream + citation. Multi-turn follow-up could be bonus; if used, give topic hint to avoid refusal flake.
- New env vars: `LOCAL_RAG_CHAT_INPUT_BUDGET_TOKENS` (4096), `LOCAL_RAG_CHAT_CONTEXT_RESERVE_TOKENS` (1500). Override for tighter ctx models.
- `sample-docs/alpha.txt` left on disk for future smoke runs. Safe to delete.

---

# 2026-05-15 - T2.7 - Agent Session 22

## What was done
- **Chat E2E spec** - `frontend/tests/e2e/chat.spec.ts` new. Single test `AC-002-001-001 AC-002-002-001 AC-002-003-001`. Seed `alpha.txt` with 4-sentence Zog/Mira fixture, add folder + re-index via Settings UI, click top-nav `Chat`, ask `"Tell me about Zog the dragon and the village of Mira."`, assert `Stop` visible -> hidden, assistant bubble contain `/zog/i`, citation marker `^Citation 1: alpha\.txt$` aria-expanded toggle on click, filename text visible in expand panel.
- **Stale spec delete** - `frontend/tests/e2e/home.spec.ts` removed. T2.4 changed `/` route to Chat; old spec asserted defunct HomePage "Backend: ok/unreachable" text. Pre-existing failure unblocked by my run.
- **Ingestion spec isolation** - `frontend/tests/e2e/ingestion.spec.ts` updated to read baseline `Queryable documents` count before adding folder, then assert deltas (`baseline+1`, `baseline+2`). T1.8 spec hardcoded absolute counts assuming sole-spec compose; broke as soon as a second state-mutating spec ran.
- **Plan boxes** - T2.7 verification + task complete + detailed-plan checkboxes all ticked.

## Key decisions
- **`{ exact: true }` on Chat nav button** - container folder path contains `Chat` substring -> matched `Remove folder /docs/sample/...Chat...` aria-label. Exact name disambiguates.
- **Richer seed body + lexically-aligned question** - bare `"Who is Zog?"` against single-sentence doc gave retrieval similarity below 0.3 threshold -> refusal. 4-sentence body + "Tell me about Zog the dragon and the village of Mira." both raised similarity above threshold AND made grounded answer reliable. Keep distinctive `Zog` token for case-insensitive loose match.
- **Delta assertions in ingestion spec** - chat spec leaves orphan vectors in Chroma (Remove-folder and Re-index do NOT purge `delete_by_source_path`; only re-ingesting an existing file calls purge). Test-only delta is the cheapest fix; no app-behaviour change.
- **`Stop` visibility as streaming signal** - per task plan, deterministic and flake-free; LLM token-rate polling avoided.

## Handover notes
- Verify passed: `npx playwright test` 2/2 green (chat 41s, ingestion 7.3s, full run ~3.6m incl. compose up), `npm test` 71/71, `npm run lint`, `npm run format:check`, `uv run pytest` 126/126, `uv run ruff check src tests`, `uv run ruff format --check src tests`.
- **Docker Desktop** - daemon must be running before `npx playwright test`. `global-setup.ts` does `docker compose -p local-rag-e2e -f ../docker/docker-compose.yml down -v && up --build -d` then waits on `/health` (10 min) + `/` (2 min). First-ever run pulls `phi3:mini` + `all-minilm`, can be slow.
- **Vector purge gap (latent)** - `RemoveFolder` use case and `RunIndexing` graph do NOT purge orphan vectors when a folder is removed or its files disappear. Two specs with overlapping Chroma writes will see cumulative `Queryable documents`. Future tasks adding more state-touching E2E specs should follow the delta-assertion pattern, OR a separate task should add orphan-sweep behaviour to indexing.
- Phase 2 exit criteria met: all EPIC-002 AC covered, Stop works against real stream, E2E golden path passes.
- `sample-docs/alpha.txt` (from T2.6) still on disk; not used by E2E specs (each spec writes its own per-run fixture folder).

---

# 2026-05-15 - T3.1 - Agent Session 23

## What was done
- **Migration 0004** - `conversations`, `messages`, `citations` tables. Messages `status` CHECK (`complete`/`stopped`/`errored`), `ordinal` for stable order. FK cascade for T3.2 delete.
- **Domain** - `domain/conversation.py` with `Conversation` + `PersistedMessage` (frozen, slots).
- **Port** - `application/ports/conversation_repository.py` defines `ConversationRepositoryPort` + `ConversationRepositoryError`.
- **Adapter** - `infrastructure/repositories/sqlite_conversation_repository.py`. Per-call `connect()`, `with conn:` tx, wrap all `sqlite3.Error` as `ConversationRepositoryError` (incl. connect failure).
- **Service** - `application/services/chat_persistence.py`. `ChatPersistenceSession` lazy-creates conv on first user save, `_disabled` flag flips on first failure (single warning contract).
- **Wiring** - `app.state.clock = SystemClock()` in lifespan. `deps.get_chat_persistence_factory` returns `(conversation_id|None) -> ChatPersistenceSession`.
- **Route** - `create_chat_message` opens session + saves user msg before stream. `_stream_chat` emits `warning saving_unavailable` first if disabled, accumulates `partial_answer`, persists assistant on each terminal branch (`complete` / `stopped` / `errored`).
- **Schema** - `ChatWarningEventPayload` added.
- **Tests** - 5 unit (`test_chat_persistence`), 5 integration (`test_sqlite_conversation_repository`), 4 new in `test_chat_api` (AC-003-001-001/002/002-existing/003), 1 contract (warning SSE).

## Key decisions
- **`session` kwarg optional on `_stream_chat`** - default `None`. Preserves existing stop test which calls `_stream_chat` directly without going through DI. Route always passes a real session.
- **Wrap connect-level errors too** - adapter try wraps both `_connect()` and the body so a broken connect surfaces as `ConversationRepositoryError`, not raw `sqlite3.Error`.
- **`UPDATE conversations rowcount == 0` raises IntegrityError** - protects against append-to-missing-conversation when FK enforcement timing varies; FK violation usually fires first anyway.
- **`citation_index` 1-based** - matches existing SSE order from T2.5.
- **No `conversation_id` returned to client yet** - T3.2/T3.3 will surface it. T3.1 test discovers id via SQL.
- **Schema diverged from plan slightly** - added `source_path`, `chunk_id` columns on citations (mirror `Citation` entity). Plan only listed `source_filename`, `snippet`, `ordinal`. Extra columns needed so T3.3 UI can render same citation shape as live stream.

## Handover notes
- Verify: `uv run pytest` 141/141 green, `uv run ruff check src tests` clean, `uv run ruff format --check src tests` clean. No frontend changes.
- **Manual smoke passed** - Rebuilt stale backend image first with `docker compose -f docker/docker-compose.yml up -d --build` because plain `task up` reused old image without T3.1 tables. Existing `/docs/sample` folder + 2 indexed docs used. POST `/api/chat/messages` via frontend proxy with `"What does alpha mean in finance?"` streamed tokens, citation for `alpha.txt`, and `done complete`. Then `task down` -> `task up` -> DB query showed persisted rows: `(0, user, complete, question)` + `(1, assistant, complete, answer)` and citation row `(1, alpha.txt, snippet)`.
- **DB query gotcha** - backend image has no `sqlite3` CLI. Use Python stdlib inside container instead: `docker compose -f docker/docker-compose.yml exec backend python -c "... sqlite3.connect('/data/app.db') ..."`.
- **Frontend contract** - `frontend/src/shared/api/chat.ts` already parses `warning` events from T2.4. No code change in T3.1. T3.3 owns the banner UI.
- **T3.2 next** - extend port with `list` / `get_detail` / `delete`. New tables already FK-cascade. `citation_index` provides stable ordering for the detail endpoint.
- **Existing-conversation append test gotcha** - route does not return `conversation_id` yet; test had to read it from SQLite. T3.2 should add it to the response shape so frontend can chain turns.

---

# 2026-05-15 - T3.2 - Agent Session 24

## What was done
- **History API** - added `GET /conversations`, `GET /conversations/{id}`, `DELETE /conversations/{id}`. List sort by latest msg desc. Detail returns ordered msgs + citations. Delete cascades via FK.
- **Repo read/delete** - SQLite repo list/detail/delete added. Title = first user msg, whitespace normalized, 80-char cap with `...`. No-user conv excluded.
- **Domain/use cases** - `ConversationSummary`, `ConversationDetail`, `ListConversations`, `GetConversation`, `DeleteConversation` added. API still depend on app layer.
- **Error paths** - missing conv => 404 `conversation_not_found`. unreadable detail => 500 `conversation_cannot_be_loaded`. delete fail => 500 `conversation_delete_failed`.
- **Chat contract** - first empty `token` event emits `conversation_id` when save ok. Omit when save unavailable. Later token events omit it.
- **Frontend contract** - `shared/api/conversations.ts` added with Zod schemas + list/get/delete client. `ChatTokenEventPayloadSchema` accepts optional/null `conversation_id`.
- **Tests** - repo/API/frontend contract tests added. T3.2 plan boxes ticked.

## Key decisions
- **Title limit = 80** - if normalized title >80 chars, use first 77 + `...`. Empty normalized title => `"(untitled)"`.
- **Delete missing = 404 at API** - repo returns `False`; route maps to missing resource.
- **One repo conn per method** - keep T3.1 pattern. Wrap SQLite/parse errors in repo errors.
- **Citation order** - detail uses `citation_index ASC`, preserving persisted stream order.
- **No UI** - only frontend shared API contract changed. T3.3 owns widgets/banner.

## Handover notes
- Verify passed: `uv run pytest backend/tests` 153/153, `uv run ruff check backend/src backend/tests`, `uv run ruff format --check backend/src backend/tests`, `npm test` 75/75, `npm run lint`, `npm run format:check`.
- `task compose-smoke` passed after escalation. First curl got transient `Empty reply from server`, retry returned `{"status":"ok"}`, then stack tore down clean.
- `git status` needs `-c safe.directory=C:/Users/petemcg/Downloads/repos/local-rag` or global safe.directory due dubious ownership.
- T3.3 can use `conversation_id` from first token to keep sending follow-up turns into same saved conv.

---

# 2026-05-15 - T3.3 - Agent Session 25

## What was done
- **Conversation mapper** - `entities/conversation` add. Detail API msgs map to `ChatMessage[]`, with `errored` -> `error` and citations kept.
- **Chat session history load** - `useChatSession` now tracks `conversationId`, loads saved conv detail, sends follow-up `conversation_id`, captures first token id, and sets `savingUnavailable` on `warning saving_unavailable`.
- **History sidebar** - `widgets/history-sidebar` add. Lists saved conv titles + latest timestamps, uses shadcn `Empty`, keeps per-row load errors inline.
- **Chat page composition** - `ChatPage` owns session + history state, lists convs on mount, opens detail into chat panel, shows save-unavailable banner.
- **Chat panel control** - `ChatPanel` accepts optional session from page while keeping self-owned session for existing tests.

## Key decisions
- **Token payload optional `conversation_id`** - Zod schema keeps field optional. Backend only sends it on first empty token when save works; older tests/events can omit it.
- **No new-chat/delete controls** - T3.4/T3.5 own those. Sidebar only opens convs.
- **Row error fixed copy** - UI always includes `Conversation cannot be loaded` so AC text stable, even if backend detail differs.
- **shadcn Empty added** - Empty state uses registry component; `Alert`/`Button` already existed.

## Handover notes
- Verify passed: `npm test` 90/90, `npm run lint`, `npm run format:check`, `npm run build` (build needed escalation due esbuild sandbox access denied).
- Manual compose passed after rebuild: initial `task up` used stale image and `/conversations` 404; `docker compose -f docker/docker-compose.yml up -d --build` fixed. `/api/health` ok, `/api/conversations` showed saved alpha conv, detail endpoint returned user/assistant/citation, `/chat` returned 200. `task down` passed with escalation.
- T3.4 next can use `chatSession.conversationId`, `loadConversation`, and save-unavailable flag. It must add reset/new-chat semantics itself.

---

# 2026-05-15 - T3.4 - Agent Session 26

## What was done
- **New chat hook** - `startNewChat` add. Clears msgs/input/conv id/active id. Next req history = `[]`.
- **Active stream reset** - `activeMessageId` exists -> call `stopChatMessage(activeMessageId)` before reset. Prior partial stays backend-owned.
- **Save warning carry** - `savingUnavailable` survives reset. In-memory new chat keeps banner.
- **Header action** - shadcn `Button` `New chat` add beside Stop. Always visible. No delete UI.
- **Tests** - hook + page AC tests for reset, history preserve, stream stop, save-unavailable banner.
- **Plan boxes** - T3.4 verification + task complete ticked.

## Key decisions
- **Reset local only** - no history list mutation. Saved prior conv remains sidebar/server-owned.
- **Stop before clear** - preserves T2.3/T3.1 partial-save path; UI triggers stop then blank view.
- **Banner sticky** - storage outage = app/session state, not per-chat state.
- **No T3.5 bleed** - no delete controls/dialog.

## Handover notes
- Verify passed: `npm test` 97/97, `npm run lint`, `npm run format:check`, `npm run build`.
- Build first failed in sandbox: Vite/esbuild `Access is denied` resolving `vite.config.ts`; escalated run passed.
- Page tests use `getByRole("textbox", { name: /^Question$/ })`; sidebar rows contain "question", so broad label regex can collide.

---

# 2026-05-15 - T3.5 - Agent Session 27

## What was done
- **Sidebar delete UI** - row `Trash2Icon` -> shadcn `AlertDialog`. Cancel -> row stays. Confirm -> page delete handler.
- **Page delete flow** - `ChatPage` calls `deleteConversation(id)`. Success -> drop summary, clear row err, reset chat if selected row deleted.
- **Delete fail banner** - API fail -> row stays + destructive `Alert` with backend reason.
- **Tests** - `HistorySidebar` cancel/confirm. `ChatPage` success/fail API mutation.
- **Plan boxes** - T3.5 verify + complete + detailed-plan boxes ticked.

## Key decisions
- **Manual `AlertDialog` add** - CLI prompt wanted overwrite `button.tsx`; used CLI `--view` output for `alert-dialog.tsx`, no local button overwrite.
- **Page owns mutation** - `HistorySidebar` emits `onDeleteConversation(id)` only. API stays in `pages/chat`.
- **Selected delete resets chat** - use existing `chatSession.startNewChat()`. Deleted conv gone from view; active stream stop follows T3.4.

## Handover notes
- Verify pass: `npm test -- history-sidebar`, `npm test -- ChatPage`, `npm test` 101/101, `npm run lint`, `npm run format:check`, `npm run build`, `task compose-smoke`.
- Build needs escalation in sandbox. Same Vite/esbuild `Access is denied` as T3.4.
- `task compose-smoke`: first curl `Empty reply from server`; retry -> `{"status":"ok"}`; task exit 0.

---