# Progress Notes

Progress ALWAYS written in full caveman.

Session notes are appended here after each agent session.
  - If you failed to implement the task, you should leave clues to your next agent to give them a head start.
  - If you completed the task successfully, you should make clear any key decisions you made that the next agent should be aware of, or if anything might be useful for their next task.

```markdown
# YYYY-MM-DD — Step [id] - Agent Session [id]

## What was done
<!-- Bullet list. What changed and why — not a file list. -->
- **{What changed}** — {Why}

## Key decisions
<!-- Decisions that a future agent needs to understand to avoid undoing this work. -->
- **{Decision}** — {Rationale}

## Handover notes
<!-- What the next agent needs to know. -->
- {Lessons learned, rabbit holes that the next agent should avoid or useful information for the next task to be complete}

---
```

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
- **Plan checkboxes** — T0.2 Verification + Detailed Plan + Task complete ticked.

## Key decisions
- **vitest `^3` not `^2`** — plan say `^2` but vitest 2 nest vite 5, hoisted vite 7 type clash → tsc fail. Bumped vitest + `@vitest/coverage-v8` → `^3.2.4`. No API break, tests still green. Flag for plan revision.
- **No `.oxfmtrc.toml`** — defaults fine (plan said optional). oxfmt warns "no config" but exit 0.
- **`export {}` placeholders kept** — oxlint warns (unicorn), not error. Match plan literal. Real exports land in later tasks.
- **`fetchHealth` not interface** — plan show both `HealthClient` interface + standalone `fetchHealth`. Dropped interface (YAGNI — no DI here, component imports module directly + tests `vi.spyOn`). Add interface when 2nd client appears.
- **path aliases duplicated** vite + vitest config — vitest needs own resolve (no auto inherit). Acceptable DRY break, configs small.
- **PROGRESS write per user instruction** — task-execute skill rules say "do not update" but user explicitly told to update. User override wins.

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
- **PROGRESS update** — detailed plan step 12 mandate + T0.2 precedent. Skill rule "do not update" overridden by explicit task plan.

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
