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
