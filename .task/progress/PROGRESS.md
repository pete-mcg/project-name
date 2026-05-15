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
