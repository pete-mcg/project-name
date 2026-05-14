# Local-RAG Implementation Plan

This plan turns the user stories in `task/USER_REQUIREMENTS/` into a sequence of small, independently-verifiable tasks. Each task is sized to fit in a single ~2-hour focused session for a coding agent with a fresh context window.

## Source of truth

- **Product summary:** `task/USER_REQUIREMENTS/summary.md`
- **Tech stack (mandatory):** `task/USER_REQUIREMENTS/tech-stack.md`
- **Epics & user stories:** `task/USER_REQUIREMENTS/EPIC-001.json` … `EPIC-004.json`
- **Interview decisions:** `task/USER_REQUIREMENTS/EPIC-001_interview.json`

Whenever a task ID references a user story (e.g. `US-001-002`) or acceptance criterion (`AC-002-003-001`), the canonical wording lives in the JSON above. Implementers MUST re-read the relevant JSON before starting.

## Architectural decisions baked into this plan

1. **Monorepo** with `/backend`, `/frontend`, `/docker` at root.
2. **Persistence:** SQLite for conversations, messages, citations, folder list, model selection, and indexing run summaries. ChromaDB for vector embeddings. (References in ACs to a "stored file" map to the SQLite database file unless explicitly stated otherwise — see `phase-3-history.md` for the conversation-loading-failure case.)
3. **Phasing:** Walking-skeleton first (Phase 0), then one phase per epic, each delivering a vertical slice (backend + frontend + tests).
4. **Indexing:** Async background task inside the FastAPI process. Status polled via a status endpoint. A single-run lock prevents concurrent runs.
5. **Streaming:** Chat responses streamed to the browser via **Server-Sent Events (SSE)**. The event protocol (event types + error/warning code taxonomy) is fixed in `00-conventions.md` §8 and shared by Phases 2–4. Cancellation via a separate stop endpoint keyed by `message_id`, with an in-process registry mapping ids to cancellation handles.
6. **Docker:** `docker compose` brings up `backend`, `frontend`, and `ollama` as services. User-document folders enter the backend container via bind-mounts.

## Phases

| Phase | File | Scope | Epic |
|---|---|---|---|
| 0 | `phase-0-foundation.md` | Walking skeleton: monorepo scaffold, FastAPI hello, React hello, Ollama service in compose, SQLite + Chroma bootstrap, CI baseline | — |
| 1 | `phase-1-ingestion.md` | Folder config, document loaders, indexing pipeline, progress + summary | EPIC-001 |
| 2 | `phase-2-chat.md` | RAG retrieval graph, streaming chat endpoint, citations, multi-turn context | EPIC-002 |
| 3 | `phase-3-history.md` | Conversation persistence, list/open/delete, new-chat behaviour | EPIC-003 |
| 4 | `phase-4-model-setup.md` | Model selection, Ollama reachability error states, empty states | EPIC-004 |

Phase 0 must complete before any other phase begins. Phases 1–4 should be tackled in numerical order because later phases consume artefacts from earlier ones (e.g. Phase 2 retrieval depends on Phase 1 indexing).

## Conventions

See `00-conventions.md` for the task template, definition-of-done, TDD workflow, code-quality bar, and the verification protocol every agent must follow.
