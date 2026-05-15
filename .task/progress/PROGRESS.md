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
