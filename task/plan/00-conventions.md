# Conventions for Implementing Tasks

Every agent picking up a task in this plan MUST follow this document. Read it once at the start of your session; refer back when unsure.

---

## 0. Philosophies

These are the engineering philosophies this project follows. They take precedence when in tension with personal habit, and they should be visible in the code you produce.

- **TDD (Test-Driven Development)** — write failing tests that encode the acceptance criteria first, then the smallest code that makes them pass, then refactor. See §3 for how this applies per-task.
- **DRY (Don't Repeat Yourself)** — every piece of knowledge has a single, authoritative representation. If you find yourself copying logic across layers or features, extract it. Caveat: don't pre-extract on the first occurrence; extract on the second or third when the shared shape is clear.
- **YAGNI (You Aren't Gonna Need It)** — implement only what the current task's acceptance criteria require. No speculative abstractions, no "we might need this later" hooks, no flags for hypothetical futures. If a later task needs something, that task will add it.
- **SOLID Principles** — Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion. In this codebase the most load-bearing of the five is **Dependency Inversion**: it is what makes the Clean Architecture layering in §4 actually work — application code depends on ports it owns, infrastructure provides adapters.
- **SLC (Simple, Loveable, Complete)** — each task delivers something **simple** (no incidental complexity), **loveable** (the user-facing surface is pleasant, errors are humane, empty states explain themselves), and **complete** (the slice works end-to-end with no half-implemented edges). A task that ships a backend without its frontend is not complete; a UI that surfaces a raw stack trace is not loveable; a feature gated behind three abstractions on first introduction is not simple.

When two philosophies pull in opposite directions (most often DRY vs. YAGNI), prefer YAGNI. Duplication is cheaper to fix later than the wrong abstraction.

---

## 1. Read before you write

Before touching code, re-read:

1. The task description in its phase file.
2. The user stories and acceptance criteria referenced in the task (in the JSON under `task/USER_REQUIREMENTS/`).
3. `task/USER_REQUIREMENTS/tech-stack.md`.
4. Any prior task's "Outputs" section your task depends on.

If something in the plan contradicts the source JSON or the tech stack, the JSON / tech stack wins. Flag the contradiction in your task notes.

---

## 2. Tech-stack adherence

Use **only** the technologies listed in `tech-stack.md`. Do not introduce additional frameworks, ORMs, runtime languages, or test runners. If you believe a tech-stack change is required to complete a task, **stop and surface the question** rather than making the change.

The plan deliberately avoids prescribing specific libraries within a category (e.g. it does not name a particular PDF parser). Implementers choose the library that best fits the requirement at implementation time, subject to: it must be FOSS-licensed, actively maintained, and runnable offline.

---

## 3. Test-Driven Development is mandatory

For every task:

1. **Write failing tests first** that encode the acceptance criteria.
2. Implement the smallest code that makes them pass.
3. Refactor without changing behaviour.
4. Run the **full** relevant test suite (not just your new tests) before declaring done.

Test rigour per task:

- **Unit tests:** required for every behaviour you add — domain logic, application services, pure utilities.
- **Integration tests:** required when a task touches a real external concern (HTTP endpoint, SQLite, ChromaDB, filesystem, Ollama). Mocks are acceptable only for true externals you cannot run locally; SQLite/Chroma/filesystem should be exercised against real (temp) instances.
- **End-to-end (Playwright) tests:** added **once per epic** in the final task of that phase. Cover only the golden path of the epic; edge cases stay in unit/integration layers.

Acceptance criteria of type `happy_path`, `edge_case`, and `unhappy_path` must each be covered by at least one test. The test name should reference the AC id (e.g. `test_AC_001_002_003_corrupted_file_is_skipped`).

### 3a. Testing strategy — Backend (Python / FastAPI / Clean Architecture)

| Test type         | Tool                              | Scope                                                                 | Location                              |
| ----------------- | --------------------------------- | --------------------------------------------------------------------- | ------------------------------------- |
| Unit tests        | pytest                            | Domain entities, value objects, application use cases (with fakes for ports), pure utilities | `backend/tests/unit/`                 |
| Integration tests | pytest + httpx (ASGI test client) | API endpoints end-to-end through real SQLite, real Chroma (temp dirs), real filesystem; LangGraph graphs with real adapters and stubbed externals (Ollama) | `backend/tests/integration/`          |
| Contract tests    | pytest                            | Pydantic schemas, error response shapes, SSE event payloads (per conventions §8) | `backend/tests/integration/contracts/` |
| E2E tests         | Playwright (driven from frontend) | Full user flows hitting the live backend through the UI               | `frontend/tests/e2e/` (see below)     |

Conventions:

- Mock only true externals you cannot run locally. SQLite, Chroma, and the filesystem are **always** exercised against real (temp) instances. Ollama is stubbed in tests (too slow, model-dependent).
- One test module per source module is a strong default; deviate only when grouping by behaviour reads better.
- Test names reference the AC id when the test encodes one.

### 3b. Testing strategy — Frontend (React / TypeScript / FSD)

| Test type         | Tool                           | Scope                                       | Location                     |
| ----------------- | ------------------------------ | ------------------------------------------- | ---------------------------- |
| Unit tests        | Vitest                         | Store logic, utility functions, type guards | Co-located `__tests__/` dirs |
| Component tests   | Vitest + React Testing Library | Component rendering, user interactions      | Co-located `__tests__/` dirs |
| Integration tests | Vitest + RTL                   | Multi-component flows                       | `pages/*/__tests__/`         |
| E2E tests         | Playwright                     | Full user flows in browser                  | `frontend/tests/e2e/`        |

Conventions:

- Component tests mock the API client at the boundary (the typed Zod-validated client in `shared/api/`). Do not hit a real backend from Vitest.
- Integration tests at the page level may compose multiple features but still mock the API client.
- E2E specs are added **once per epic** as the final task of that phase; they exercise the assembled stack against the live backend (and Ollama where required).

---

## 4. Clean Architecture (backend)

Layers under `backend/`:

- `domain/` — entities, value objects, domain services. Pure Python, no I/O, no framework imports.
- `application/` — use cases, interfaces (ports) for infrastructure. Depends on `domain` only.
- `infrastructure/` — adapters (SQLite repositories, ChromaDB client, Ollama client, document loaders, filesystem walker). Implements `application` ports.
- `api/` — FastAPI routers, Pydantic request/response schemas, dependency wiring. Depends on `application` and `infrastructure` only at the composition root.

Dependencies point inward. `domain` knows nothing about anything else. Cross a layer only via an interface defined in the layer being entered.

---

## 5. Feature-Sliced Design (frontend)

Under `frontend/src/`:

- `app/` — app entrypoint, providers, routing.
- `pages/` — route-level compositions.
- `widgets/` — composite UI blocks (e.g. chat panel, history sidebar).
- `features/` — user-facing capabilities (e.g. send-message, add-folder).
- `entities/` — domain entities for the UI (Conversation, Message, Folder, Citation).
- `shared/` — UI kit (shadcn), API client, hooks, utilities, Zod schemas.

Upper layers may import from lower layers, never the reverse. Cross-feature imports go through `entities` or `shared`.

---

## 6. API contract discipline

- Request and response bodies are validated with **Pydantic** on the backend and **Zod** on the frontend.
- The frontend imports types derived from Zod schemas — no hand-rolled response types.
- When a task adds or changes an endpoint, both the Pydantic schema (backend) and the Zod schema (frontend) must be updated **in the same task**. Do not leave the contract half-applied across tasks.

---

## 7. Definition of Done (every task)

A task is done **only** when all of the following are true:

1. All acceptance criteria for the user stories listed in the task are covered by tests and the tests pass. (Infrastructure-only tasks that list no user stories are exempt from this item; their Verification block is the bar.)
2. The full backend test suite passes (`pytest`).
3. The full frontend test suite passes (`vitest`) — only required when the task touches the frontend.
4. Linter and formatter both report clean (`ruff check` + `ruff format --check` for backend; `oxlint` + `oxfmt --check` for frontend).
5. `docker compose up` still brings the stack to a healthy state. No service crashes on boot. (Applies only **after** the compose stack exists — i.e. from T0.4 onward.)
6. No regressions in tasks completed earlier in the same phase or prior phases.
7. The task's **Verification** steps (from the task entry) have been executed and pass.
8. New code includes inline comments only where the *why* is non-obvious. No leftover commented-out code, no TODOs without a tracked follow-up.

### 7a. TDD applicability

TDD applies to behaviour-bearing code: domain logic, application services, repositories, API endpoints, UI components. It does **not** sensibly apply to pure-scaffolding tasks (creating directories, configuring tooling, writing a Dockerfile, wiring CI). Those tasks are governed entirely by their Verification block. The first scaffolding task that introduces a behaviour (e.g. T0.2's `/health` endpoint) MUST follow TDD for that behaviour.

---

## 8. Shared SSE chat-stream event protocol

The chat endpoint (introduced in Phase 2) streams events that several phases must produce or consume. To prevent semantic drift across phases, the **event types and error codes are fixed here**. Implementers may add fields to event payloads but MUST NOT rename event types or invent new top-level error codes without updating this section.

Event types:

- `token` — incremental answer text. Payload contains the token (or chunk) and the `message_id`.
- `citation` — a single citation. Multiple `citation` events may be emitted, one per distinct snippet.
- `warning` — **non-terminal** advisory. Stream continues. Payload: `{ code, message }`.
- `error` — **terminal** failure. Stream ends after this event. Payload: `{ code, message, recoverable: bool, hint? }`.
- `done` — clean end-of-stream. Payload: `{ message_id, status: "complete" | "stopped" }`.

Top-level error/warning codes (extend deliberately, not casually):

| Code | Type | Meaning |
|---|---|---|
| `empty_input` | HTTP 400 (not in stream) | Empty / whitespace question. Endpoint rejects before opening a stream. |
| `indexing_in_progress` | `error` | Indexing is running and no queryable vectors exist yet. Stream never starts. |
| `ollama_unreachable` | `error` | Ollama runtime not reachable when the request arrives, or lost mid-stream. UI shows the Ollama-down screen. |
| `model_failed` | `error` | The selected chat model failed to load or respond. Payload `hint` carries the failing model name. |
| `llm_stream_lost` | `error` | The LLM connection was lost partway through generation; partial tokens already emitted are valid. |
| `no_relevant_documents` | not an error; expressed as a normal answer | The refusal phrasing is part of the answer text; no citations emitted. |
| `saving_unavailable` | `warning` | Persistence layer cannot write. Stream continues; UI shows a banner. |

The "indexing-in-progress" guard fires only when **no prior successful indexing run exists** (i.e. nothing is queryable). When a prior run produced queryable vectors, a new run does not block chat. (This is the intent of AC-002-001-004 read together with AC-001-003-002.)

## 9. Task template

Every task in the phase files follows this shape:

```
### T<phase>.<n> — <short title>
- **User stories covered:** US-xxx-yyy [, US-xxx-zzz]
- **Acceptance criteria covered:** AC-xxx-yyy-zzz, …
- **Depends on:** T<phase>.<n>, …
- **Inputs:** state of the repo / artefacts this task assumes
- **Outputs:** files, endpoints, UI surfaces this task produces
- **TDD notes:** which tests to write first, what they assert
- **Verification:** the exact commands or manual checks the *next* agent will run to confirm this task is complete
- **Out of scope:** what NOT to do in this task (to keep it within 2h and to leave room for later tasks)
```

If you find yourself wanting to do something listed under "Out of scope", stop and check the later phases — it is almost certainly someone else's task.

---

## 10. When unsure

- If a requirement is ambiguous, prefer the simpler interpretation and document the choice in a short comment near the code.
- If two interpretations are both defensible and the choice has cross-task impact, **stop and ask** rather than silently picking one.
- Never invent new user stories or acceptance criteria. The JSON is the contract.
