# Local-RAG Implementation Plan

Turns the user stories in `task/USER_REQUIREMENTS/` into a sequence of small, independently-verifiable tasks. Each task fits one ~2-hour focused session for an agent with a fresh context window.

## Source of truth

- **Product summary:** `task/USER_REQUIREMENTS/summary.md`
- **Tech stack (mandatory):** `task/USER_REQUIREMENTS/tech-stack.md`
- **Epics & user stories:** `task/USER_REQUIREMENTS/EPIC-001.json` … `EPIC-004.json`
- **Interview decisions:** `task/USER_REQUIREMENTS/EPIC-001_interview.json`

When a task ID references a user story (`US-001-002`) or AC (`AC-002-003-001`), the canonical wording lives in the JSON. Re-read the relevant JSON before starting.

## Architectural decisions baked in

1. **Monorepo** with `/backend`, `/frontend`, `/docker` at root.
2. **Persistence:** SQLite for conversations, messages, citations, folder list, model selection, indexing run summaries. ChromaDB for vectors. References in ACs to a "stored file" map to the SQLite DB file unless stated otherwise.
3. **Phasing:** Walking skeleton first (Phase 0), then one phase per epic, each a vertical slice (backend + frontend + tests).
4. **Indexing:** Async background task inside the FastAPI process. Status polled. Single-run lock prevents concurrent runs.
5. **Streaming:** Chat responses stream via **SSE**. Event protocol and error/warning codes fixed in `00-conventions.md` §8. Cancellation via stop endpoint keyed by `message_id`; in-process registry maps ids to cancellation handles.
6. **Docker:** `docker compose` runs `backend`, `frontend`, `ollama`. User documents enter the backend via bind-mounts.

## Phases

| Phase | File | Scope | Epic |
|---|---|---|---|
| 0 | `phase-0-foundation.md` | Walking skeleton: monorepo, FastAPI hello, React hello, Ollama service, SQLite + Chroma bootstrap, CI baseline | — |
| 1 | `phase-1-ingestion.md` | Folder config, document loaders, indexing pipeline, progress + summary | EPIC-001 |
| 2 | `phase-2-chat.md` | RAG retrieval graph, streaming chat endpoint, citations, multi-turn context | EPIC-002 |
| 3 | `phase-3-history.md` | Conversation persistence, list/open/delete, new-chat behaviour | EPIC-003 |
| 4 | `phase-4-model-setup.md` | Model selection, Ollama reachability error states, empty states | EPIC-004 |

Phase 0 must finish before any other phase starts. Phases 1–4 run in numerical order; later phases consume artefacts from earlier ones.

## Conventions

See `00-conventions.md` for philosophies, task template, DoD, TDD workflow, testing strategy, layering rules, and the shared SSE protocol.
