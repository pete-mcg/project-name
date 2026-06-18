# Conventions for Implementing Tasks

Every agent picking up a task MUST follow this document. Read it once at session start; refer back when unsure.

---

## Philosophies

Engineering philosophies for this project. They take precedence over personal habit and should be visible in the code.

- **TDD (Test-Driven Development)** — failing tests encode the AC first, then minimum code to pass, then refactor. See §3.
- **DRY (Don't Repeat Yourself)** — every piece of knowledge has one authoritative representation. Don't pre-extract on first occurrence; extract on the second or third when the shared shape is clear.
- **YAGNI (You Aren't Gonna Need It)** — implement only what the current task's AC require. No speculative abstractions, no hooks for hypothetical futures.
- **SOLID Principles** — SRP, OCP, LSP, ISP, DIP. **Dependency Inversion** is load-bearing here: it makes the Clean Architecture layering in §4 work — application code depends on ports it owns; infrastructure provides adapters.

When DRY and YAGNI conflict, prefer YAGNI. Duplication is cheaper to fix later than the wrong abstraction.

---

## Tech-stack adherence

Use only the technologies listed. Do not introduce additional frameworks, ORMs, runtime languages, or test runners. If a tech-stack change seems required, stop and surface the question — do not make the change.

This will be a clean repository, adhering to coding best practices.

### Development Approach
Test-Driven Development

### Backend
Architecture: Clean Architecture (core layers `api/`, `application/`, `domain/`, `infrastructure/`)
Framework: Python + FastAPI + Uvicorn
RAG Orchestration: LangGraph
Local LLM Runtime: Ollama
Chat model: phi3:mini
Embeddings: all-minilm:22m
Vector Store: ChromaDB
App Database: SQLite
Package Manager: uv
Formatter: Ruff
Linter: Ruff
Schema Validation: Pydantic

### Frontend
Architecture: Feature-Sliced Design (FSD)
Framework: React 19
Language: TypeScript 5 (strict mode)
Styling: Tailwind CSS 4 + shadcn/ui + lucide-react
Build Tool: Vite 7
Tests: Vitest (unit/integration) + Playwright (E2E)
Package Manager: npm
Formatter: Oxfmt
Linter: Oxlint
Schema Validation: Zod

### Containerisation
Docker

---

## TDD is mandatory

For every task:

1. Write failing tests first that encode the AC.
2. Implement the minimum to pass.
3. Refactor without changing behaviour.
4. Run the full relevant test suite before declaring done.

Per-task rigour:

- **Unit tests:** required for every behaviour added — domain logic, application services, pure utilities.
- **Integration tests:** required when a task touches a real external — HTTP endpoint, SQLite, ChromaDB, filesystem, Ollama. Mock only true externals you cannot run locally; SQLite, Chroma, filesystem run against real temp instances.
- **E2E (Playwright):** added once per epic in the final phase task. Golden path only; edge cases stay in unit/integration layers.

TDD applies to behaviour-bearing code: domain logic, application services, repositories, API endpoints, UI components. It does not sensibly apply to pure scaffolding (creating directories, configuring tooling, writing a Dockerfile, wiring CI).

### Testing strategy — Backend (Python / FastAPI / Clean Architecture)

| Test type         | Tool                              | Scope                                                                 | Location                              |
| ----------------- | --------------------------------- | --------------------------------------------------------------------- | ------------------------------------- |
| Unit tests        | pytest                            | Domain entities, value objects, application use cases (with fakes for ports), pure utilities | `backend/tests/unit/`                 |
| Integration tests | pytest + httpx (ASGI test client) | API endpoints through real SQLite, real Chroma (temp dirs), real filesystem; LangGraph graphs with real adapters and stubbed Ollama | `backend/tests/integration/`          |
| Contract tests    | pytest                            | Pydantic schemas, error response shapes, SSE event payloads (§8)      | `backend/tests/integration/contracts/` |
| E2E tests         | Playwright (driven from frontend) | Full user flows hitting the live backend through the UI               | `frontend/tests/e2e/`                 |

Rules:

- Mock only true externals. SQLite, Chroma, filesystem always run real (temp).
- Ollama stubbed in tests — too slow, model-dependent.
- One test module per source module is the default; deviate only when grouping by behaviour reads better.
- Test name references the AC id when it encodes one.

### Testing strategy — Frontend (React / TypeScript / FSD)

| Test type         | Tool                           | Scope                                       | Location                     |
| ----------------- | ------------------------------ | ------------------------------------------- | ---------------------------- |
| Unit tests        | Vitest                         | Store logic, utility functions, type guards | Co-located `__tests__/` dirs |
| Component tests   | Vitest + React Testing Library | Component rendering, user interactions      | Co-located `__tests__/` dirs |
| Integration tests | Vitest + RTL                   | Multi-component flows                       | `pages/*/__tests__/`         |
| E2E tests         | Playwright                     | Full user flows in browser                  | `frontend/tests/e2e/`        |

Rules:

- Component tests mock the API client at the boundary (typed Zod-validated client in `shared/api/`). Do not hit a real backend from Vitest.
- Page-level integration tests may compose multiple features but still mock the API client.
- E2E specs added once per epic as the final phase task; they hit the live backend (and Ollama where required).

---

## Clean Architecture (backend)

Layers under `backend/`:

- `domain/` — entities, value objects, domain services. Pure Python. No I/O, no framework imports.
- `application/` — use cases, ports (interfaces) for infrastructure. Depends on `domain` only.
- `infrastructure/` — adapters (SQLite repos, ChromaDB client, Ollama client, document loaders, filesystem walker). Implements `application` ports.
- `api/` — FastAPI routers, Pydantic schemas, dependency wiring. Depends on `application` and `infrastructure` only at the composition root.

Dependencies point inward. `domain` knows nothing about anything else. Cross a layer only via an interface defined in the layer being entered.

---

## Feature-Sliced Design (frontend)

Under `frontend/src/`:

- `app/` — entrypoint, providers, routing.
- `pages/` — route-level compositions.
- `widgets/` — composite UI blocks (chat panel, history sidebar).
- `features/` — user-facing capabilities (send-message, add-folder).
- `entities/` — domain entities for the UI (Conversation, Message, Folder, Citation).
- `shared/` — UI kit (shadcn), API client, hooks, utilities, Zod schemas.

Upper layers may import from lower layers, never reverse. Cross-feature imports go through `entities` or `shared`.

---

## API contract discipline

- Request and response bodies validated with **Pydantic** on backend, **Zod** on frontend.
- Frontend imports types derived from Zod schemas — no hand-rolled response types.
- When a task adds or changes an endpoint, both the Pydantic schema and the Zod schema update in the same task. Never leave the contract half-applied across tasks.

---

## Definition of Done (every task)

A task is done only when all of the following hold:

1. Full backend test suite passes (`pytest`).
2. Full frontend test suite passes (`vitest`) — only when the task touches the frontend.
3. Linter and formatter clean (`ruff check` + `ruff format --check` + `deptry` + `lint-imports` backend; `oxlint` + `oxfmt --check` + `npm run lint:fsd` frontend).
4. `docker compose up` still healthy. No service crashes on boot. Applies only after compose exists — from T0.5 onward.
5. No regressions in prior tasks.
6. The task's Verification steps pass.
7. Inline comments only where the *why* is non-obvious. No leftover commented-out code. No TODOs without a tracked follow-up.

---

## Shared SSE chat-stream event protocol

The chat endpoint streams events that multiple phases produce or consume. To prevent drift, event types and error codes are fixed here. Implementers may add fields to payloads but MUST NOT rename event types or invent new top-level error codes without updating this section.

Event types:

- `token` — incremental answer text. Payload: token (or chunk) + `message_id`.
- `citation` — single citation. Multiple `citation` events allowed, one per distinct snippet.
- `warning` — non-terminal advisory. Stream continues. Payload: `{ code, message }`.
- `error` — terminal failure. Stream ends after this event. Payload: `{ code, message, recoverable: bool, hint? }`.
- `done` — clean end-of-stream. Payload: `{ message_id, status: "complete" | "stopped" }`.

Top-level error/warning codes (extend deliberately):

| Code | Type | Meaning |
|---|---|---|
| `empty_input` | HTTP 400 (not in stream) | Empty / whitespace question. Endpoint rejects before opening a stream. |
| `indexing_in_progress` | `error` | Indexing running and no queryable vectors exist yet. Stream never starts. |
| `ollama_unreachable` | `error` | Ollama not reachable at request time, or lost mid-stream. UI shows Ollama-down screen. |
| `model_failed` | `error` | Selected chat model failed to load or respond. Payload `hint` carries failing model name. |
| `llm_stream_lost` | `error` | LLM connection lost mid-generation; partial tokens already emitted are valid. |
| `no_relevant_documents` | not an error; normal answer | Refusal phrasing in the answer text; no citations emitted. |
| `saving_unavailable` | `warning` | Persistence layer cannot write. Stream continues; UI shows a banner. |
| `question_too_large` | `error` | Latest user question alone exceeds input budget after reserve. Stream ends after empty token + error event. |

`indexing_in_progress` fires only when no prior successful indexing run exists (nothing queryable). When prior queryable vectors exist, a new run does not block chat. Intent of AC-002-001-004 read with AC-001-003-002.

---

## Commits

**Conventional Commit** messages.

- Commit Prefixes: `feat:` | `fix:` | `chore:` | `refactor:` | `docs:` | `test:` | `perf:`
- Pull request titles are checked with commitlint and must use the same prefix format.
- You **only** commit if given permission by the user.
- Use the following commit message template:

```
[prefix]([optional scope]): short description.
```

---

## When unsure

- Ambiguous requirement: prefer the simpler interpretation and document the choice in a short comment near the code.
- Two interpretations both defensible and cross-task impact: stop and ask.
