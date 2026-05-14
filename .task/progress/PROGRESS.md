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
