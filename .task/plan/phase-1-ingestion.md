# Phase 1 — Document Ingestion & Indexing (EPIC-001)

**Goal:** User configures document folders, supported files get parsed into chunks, embedded with `all-minilm:22m` via Ollama, stored in ChromaDB, with visible progress + summary. Vertical slice for EPIC-001.

**Phase entry:** Phase 0 complete. Stack up under compose; SQLite + Chroma reachable from backend.

**Phase exit:** User can add a folder via the UI, see indexing run on startup or on demand, see progress + summary, and recover from missing folders and corrupt files. Phase ends with a Playwright golden-path test.

> You have access to the `shadcn` skill, which you should use for `shacn` tasks.
> You have access to the `playwright-cli` skill, which you should use for `playwright` tasks. You must spawn a subagent if using this `playwright` tool, to avoid context pollution.

---

### T1.1 — Folder configuration: domain, persistence, API (US-001-001)
- **User stories covered:**
  - US-001-001 — As a privacy-minded individual, I want to configure one or more local folders as my document sources, so that the chatbot knows where to read my documents from.
  - Supports US-004-003 — As a privacy-minded individual, I want a clear empty state when no documents folders are configured, so that I know exactly what to do before I can start chatting.
- **Acceptance criteria covered:**
  - AC-001-001-001 (happy_path) — Given I am on the settings screen with no folders configured, when I add a valid local folder path, then the folder appears in my list of indexed sources.
  - AC-001-001-002 (edge_case) — Given I have one folder already configured, when I add a second folder, then both folders are listed and both are included in the next index run.
  - AC-001-001-003 (unhappy_path) — Given I try to add a folder path that does not exist or that I do not have permission to read, when I submit it, then the app shows an error explaining the folder cannot be used and does not add it to the list.
  - AC-004-003-003 (unhappy_path, corrupt-config recovery signal — backend half) — Given the stored folder configuration file is corrupted or unreadable, when the app loads, then I see the empty state along with a notice that previous folder settings could not be recovered.
- **Depends on:** T0.4
- **Inputs:** working SQLite + migrations.
- **Outputs:**
  - Domain entity `Folder` (id, absolute path, added-at). Domain validation: path non-empty.
  - Application use case `AddFolder` performs filesystem validation (exists, readable directory) and persists. Separate use cases for `ListFolders` and `RemoveFolder`.
  - SQLite migration creating a `folders` table.
  - Infrastructure repository implementing the application port. List operation catches deserialisation / schema-mismatch errors per row, treats affected rows as missing, surfaces a boolean `recovery_failed` signal on the list response so the frontend can render the AC-004-003-003 notice.
  - API endpoints: `POST /folders`, `GET /folders` (returns `{ folders: [...], recoveryFailed: bool }`), `DELETE /folders/{id}`.
  - Pydantic schemas; well-defined error response shape for unhappy paths (4xx with a human-readable message).
- **TDD notes:**
  - Domain unit tests for validation.
  - Application unit tests for the three use cases with an in-memory repo fake.
  - Integration tests against real temp SQLite and real temp filesystem covering the three AC-001-001 cases.
  - Integration test for the corrupt-row case: seed a row that fails to deserialise, assert `GET /folders` returns remaining valid rows and `recoveryFailed: true`.
- **Verification:**
  - [x] Four ACs covered by named tests
  - [x] `curl POST /folders` against a running backend returns the new folder
  - [x] Restart preserves the folder
- **Out of scope:** any UI, indexing.
- **Task complete:** [x]

---

### T1.2 — Folder configuration UI (US-001-001 frontend half)
- **User stories covered:**
  - US-001-001 — As a privacy-minded individual, I want to configure one or more local folders as my document sources, so that the chatbot knows where to read my documents from.
- **Acceptance criteria covered (UI surface):**
  - AC-001-001-001 (happy_path) — Given I am on the settings screen with no folders configured, when I add a valid local folder path, then the folder appears in my list of indexed sources.
  - AC-001-001-002 (edge_case) — Given I have one folder already configured, when I add a second folder, then both folders are listed and both are included in the next index run.
  - AC-001-001-003 (unhappy_path) — Given I try to add a folder path that does not exist or that I do not have permission to read, when I submit it, then the app shows an error explaining the folder cannot be used and does not add it to the list.
- **Depends on:** T1.1
- **Inputs:** working folder API.
- **Outputs:**
  - FSD `entities/folder/` exporting the Folder type (Zod schema + inferred TS type).
  - `features/add-folder/` — add-folder dialog component and submit handler.
  - `features/list-folders/` — list + per-row remove control.
  - `pages/settings/` route composes the two features and is reachable from the app shell.
  - API client functions in `shared/api/folders.ts` matching backend endpoints, with Zod validation of responses.
  - Inline error display on add failure (AC-001-001-003).
- **TDD notes:**
  - Vitest component tests: empty list → add valid → row appears; add invalid → error visible, list unchanged; two adds → two rows.
  - Mock the API client at the boundary; no real backend in component tests.
- **Verification:**
  - [x] `npm test` green
  - [x] Manual smoke against running backend confirms round-trip
- **Out of scope:** indexing trigger UI (T1.7), model-selection UI (Phase 4).
- **Task complete:** [x]

---

### T1.4 — Embedding & vector-store pipeline (chunk → embed → upsert)
- **User stories covered (supports):**
  - US-001-002 — As a privacy-minded individual, I want my PDF, plain text, Markdown, and Word documents in the configured folders to be indexed, so that I can ask questions about their content.
  - US-001-003 — As a privacy-minded individual, I want indexing to run automatically when the app starts and on demand via a re-index button, so that my chat answers reflect my latest documents without me having to restart the app every time.
- **Acceptance criteria covered (underpins):**
  - AC-001-002-001 (happy_path) — Given I have configured a folder containing PDF, .txt, .md and .docx files, when indexing runs, then all files of these types are read and their content becomes available for chat.
- **Depends on:** T1.3, T0.4
- **Inputs:** loaders/walker available; Chroma reachable; Ollama with `all-minilm:22m` available (from T0.5).
- **Outputs:**
  - Application port `Embedder` plus infrastructure adapter calling Ollama's embed API using `all-minilm:22m`. Configurable via env.
  - Chunking step splits loader output into chunks suitable for retrieval. Implementer chooses the strategy (recursive splitter, token-budget, sentence-aware) subject to two constraints:
    - **Chunk IDs are deterministic and stable across re-index runs for unchanged source files.** Recommended (not mandated): hash of `(absolute_path, chunk_ordinal, normalised_chunk_text)`. Allows upsert to no-op on unchanged files.
    - **Upsert semantics:** writing the same chunk id with the same content is a no-op; updated source content replaces existing vectors for that file; removed source files leave their old vectors in place for now (cleanup is **out of scope**).
  - Small façade `IngestOne(file) -> IngestResult` performs `load → chunk → embed → upsert into the default Chroma collection` for one file; returns success/skip/fail with a reason.
- **TDD notes:**
  - Unit tests for the chunker around ID stability (same content → same IDs; changed content → different IDs).
  - Integration test against real Chroma (temp) and a stub Embedder (deterministic fake vectors): ingest one fixture file → vectors queryable; re-ingest same file → no duplicates; modify file → vectors updated.
  - Do not call the real Ollama model in tests — too slow.
- **Verification:**
  - [x] Integration tests green
- **Out of scope:** orchestration over multiple folders, run-level status, failure-rollback semantics (T1.5), API surface, UI.
- **Task complete:** [x]

---

### T1.5 — Indexing orchestration: RunIndexing use case, run schema, failure semantics
- **User stories covered (data layer):**
  - US-001-003 — As a privacy-minded individual, I want indexing to run automatically when the app starts and on demand via a re-index button, so that my chat answers reflect my latest documents without me having to restart the app every time.
  - US-001-004 — As a privacy-minded individual, I want to see progress and a summary of indexing, so that I know when my documents are ready to be queried.
- **Acceptance criteria covered:**
  - AC-001-002-002 (edge_case) — Given a configured folder contains files of unsupported types (for example .png or .zip), when indexing runs, then unsupported files are skipped and the supported files are still indexed.
  - AC-001-002-003 (unhappy_path) — Given a configured folder contains a corrupted or unreadable supported file, when indexing runs, then that single file is skipped, its filename and the reason are listed in the indexing summary, and the rest of the indexing completes successfully.
  - AC-001-003-004 (unhappy_path) — Given a configured folder has been deleted or moved since last launch, when indexing runs, then the app reports that the folder is missing and continues indexing any remaining valid folders.
  - AC-001-004-001 (happy_path, totals) — Given indexing has started, when files are being processed, then I see a progress indicator showing the number of files processed so far and the total to process.
  - AC-001-004-002 (happy_path) — Given indexing has completed, when I view the indexing status, then I see the number of files successfully indexed and the number skipped.
  - AC-001-004-003 (edge_case) — Given a configured folder is empty, when indexing completes, then the status shows zero files indexed without reporting an error.
  - AC-001-004-004 (unhappy_path) — Given indexing fails before completing (for example, the disk runs out of space), when the failure occurs, then the status shows an error explaining indexing did not finish and how to retry, and any partial progress is discarded so the next run starts cleanly.
- **Depends on:** T1.1, T1.3, T1.4
- **Inputs:** folder repo, walker, IngestOne façade.
- **Outputs:**
  - Application use case `RunIndexing` orchestrated as a **LangGraph** graph (tech-stack mandates LangGraph for RAG orchestration; ingestion-as-RAG is acceptable). Two passes:
    - **Discover pass** walks all folders and produces the complete list of supported files to process — this is the `total` for progress reporting (AC-001-004-001).
    - **Process pass** iterates the discovered list calling `IngestOne` per file, updating `processed` after each.
  - Folder-level handling: missing/unreadable folder is recorded with a reason; run continues with remaining folders (AC-001-003-004).
  - File-level handling: unsupported types and corrupted files recorded with reasons; processing continues (AC-001-002-002, AC-001-002-003).
  - **Partial-progress discard on catastrophic failure (AC-001-004-004):** implementer picks one strategy and documents it in code:
    - *Per-run staging collection:* writes go to a temporary Chroma collection during the run; on success the collection is atomically swapped/aliased into place; on failure the temp collection is dropped.
    - *Per-run chunk tagging:* every chunk written during a run carries the run id in metadata; on failure all chunks with that run id are deleted before the run is marked failed.
    Testable requirement: after a simulated catastrophic failure, the previous successful run's vectors remain queryable and no chunks from the failed run are queryable.
  - SQLite migration: `indexing_runs` table (run id, started-at, finished-at, status `running|succeeded|failed`, counts `total/processed/skipped/failed`) plus `indexing_run_items` (run id, file path, outcome, reason).
- **TDD notes:**
  - Integration tests using real SQLite, real Chroma (temp), real loaders, stub Embedder. Cover each AC above with a named test.
- **Verification:**
  - [x] All listed ACs covered
  - [x] Tests green
- **Out of scope:** trigger lifecycle, lock, API endpoints (T1.6); UI (T1.7).
- **Task complete:** [x]

---

### T1.6 — Indexing trigger lifecycle: startup, manual API, single-run lock, document-count endpoint
- **User stories covered:**
  - US-001-003 — As a privacy-minded individual, I want indexing to run automatically when the app starts and on demand via a re-index button, so that my chat answers reflect my latest documents without me having to restart the app every time.
- **Acceptance criteria covered:**
  - AC-001-003-001 (happy_path, count surface) — Given I launch the app with at least one configured folder, when the app finishes starting up, then indexing runs and the indexed-document count is shown to me.
  - AC-001-003-002 (happy_path) — Given I have added new files to a configured folder while the app was running, when I press the re-index button, then the new files become queryable and the document count updates to reflect them.
  - AC-001-003-003 (edge_case) — Given indexing is already in progress, when I press the re-index button again, then the app prevents a second simultaneous run and tells me indexing is already underway.
- **Depends on:** T1.5
- **Inputs:** working `RunIndexing` use case.
- **Outputs:**
  - Application service `IndexingScheduler` exposing: `start_if_idle()`, `is_running()`, `current_run_status()`. In-process lock; concurrent invocations return "already running".
  - FastAPI startup hook: if at least one folder is configured, kick off indexing as a background task without blocking the event loop. If zero folders, do nothing (delegates to Phase 4 empty state).
  - API endpoints:
    - `POST /indexing/runs` → starts a run, or returns a 409-style response carrying the in-progress run id when already running.
    - `GET /indexing/runs/current` → status of the current/most-recent run including counts (`total`, `processed`, `skipped`, `failed`).
    - `GET /indexing/documents/count` → total number of distinct source files currently in the vector store (used by AC-001-003-001's "indexed-document count is shown to me"). Implementer chooses how to compute it (distinct source paths in Chroma metadata, or a derived counter maintained by T1.5's run).
  - Pydantic schemas for all three payloads.
- **TDD notes:**
  - Unit tests for the scheduler's lock behaviour.
  - Integration tests: startup-with-folder triggers a run; double-POST returns the 409-style response; status endpoint reports counts; document-count endpoint reflects ingested files after a successful run.
- **Verification:**
  - [x] API tests green
  - [x] Manual smoke: start backend with a folder configured → status endpoint reports the run
  - [x] Document-count endpoint returns a non-zero value once the run completes
- **Out of scope:** UI, progress visualisation.
- **Task complete:** [x]

#### T1.6 — Detailed Plan

Goal: wire `RunIndexing` (T1.5) into the API surface via an `IndexingScheduler` with an in-process lock, a FastAPI startup hook, three endpoints, and a document-count derived from Chroma metadata. TDD-first.

Layering recap: domain untouched. Add one app service + one repo method. Add one vector-store method. Add API schemas + router. Wire in `main.py` lifespan + `api/deps.py`.

##### Step 1 — Extend `IndexingRunRepositoryPort` with `latest()` [x]
- Edit `backend/src/local_rag/application/ports/indexing_run_repository.py`.
- Add: `def latest(self) -> IndexingRun | None: ...` (most-recent by `started_at DESC, rowid DESC`).
- Why: scheduler must return last-completed run status when idle (AC-001-003-001 "indexed-document count is shown" after startup run finishes).

##### Step 2 — Implement `latest()` on sqlite repo [x]
- Edit `backend/src/local_rag/infrastructure/repositories/sqlite_indexing_run_repository.py`.
- `SELECT ... FROM indexing_runs ORDER BY started_at DESC, rowid DESC LIMIT 1`. Return same dataclass mapping as `get`.
- TDD: add unit-ish integration test in `backend/tests/integration/test_sqlite_indexing_run_repository.py` (new file) — none exists today; add minimal coverage: `latest() is None` on empty; `latest()` returns newest after two inserts. Use real temp sqlite + `run_migrations`.

##### Step 3 — Add `count_distinct_source_paths` to `VectorStorePort` + Chroma impl [x]
- Edit `backend/src/local_rag/application/ports/vector_store.py`. Add Protocol method: `def count_distinct_source_paths(self, collection: Any) -> int: ...`.
- Edit `backend/src/local_rag/infrastructure/vector/chroma_client.py`. Implement via `collection.get(include=["metadatas"])` → set of `m["source_path"]` for `m in metadatas if m`. Return `len(...)`.
- TDD: add integration test in `backend/tests/integration/test_chroma_document_count.py` — seed two distinct `source_path` metadatas (3 chunks across 2 files) → expect count `2`; empty collection → `0`.

##### Step 4 — New application service `IndexingScheduler` [x]
- New file `backend/src/local_rag/application/services/__init__.py` and `backend/src/local_rag/application/services/indexing_scheduler.py`.
- API (sync, thread-safe):
  ```python
  class StartResult:
      run_id: str
      already_running: bool

  class IndexingScheduler:
      def __init__(self, *, run_indexing: RunIndexing, run_repository: IndexingRunRepositoryPort, executor: Callable[[Callable[[], None]], None]) -> None: ...
      def start_if_idle(self) -> StartResult: ...
      def is_running(self) -> bool: ...
      def current_run_status(self) -> IndexingRun | None: ...
  ```
- Internals: `threading.Lock` guards `_current_run_id: str | None`. `start_if_idle`:
  - Acquire lock; if `_current_run_id` set → return `StartResult(run_id=_current_run_id, already_running=True)`.
  - Else create the run via `run_indexing` … but `run_indexing.__call__` does its own create. We can't preview the id before. Solution: scheduler delegates id creation by injecting `id_factory` into `RunIndexing` is too invasive. Simpler: scheduler calls `executor(self._run)` where `_run` invokes `run_indexing()` AND sets `_current_run_id` from the returned `IndexingRun.id` inside a *pre-start phase*. To return an id synchronously: scheduler generates `run_id = uuid4()` itself and passes it to `run_indexing` via a new optional `run_id` kw on `RunIndexing.__call__` OR we register the id only after execution. Decision: **add optional `run_id: str | None` parameter to `RunIndexing.__call__`**; scheduler generates the uuid, sets `_current_run_id`, and passes it through. This keeps the public id known to callers immediately.
  - On completion (success or failure), the executor callback clears `_current_run_id` under lock.
- `is_running()` returns `_current_run_id is not None`.
- `current_run_status()`: if `_current_run_id` is not None → `run_repository.get(run_id=_current_run_id)`. Else → `run_repository.latest()`.
- `executor` is injected — production wires `asyncio.get_running_loop().run_in_executor(None, fn)` adapter; tests inject a synchronous executor that runs inline.
- TDD: unit test in `backend/tests/unit/application/services/test_indexing_scheduler.py`:
  - `test_start_if_idle_runs_when_no_run_active` — uses fake `RunIndexing` (records call, marks done immediately via inline executor); asserts `already_running=False`, run id propagated.
  - `test_start_if_idle_returns_already_running_when_in_progress` — fake `RunIndexing` blocks on `threading.Event`; first call kicks off run, second call returns `already_running=True` with the *same* run id, event released, completion clears state.
  - `test_current_run_status_returns_active_run` — while running, returns repo.get(run_id).
  - `test_current_run_status_falls_back_to_latest_when_idle` — after run completes, returns `repo.latest()`.
  - `test_completion_clears_current_even_on_error` — fake `RunIndexing` raises; scheduler still clears state and second start succeeds.

##### Step 5 — Extend `RunIndexing.__call__` with optional `run_id` [x]
- Edit `backend/src/local_rag/application/use_cases/run_indexing.py`.
- Add kw param `def __call__(self, *, run_id: str | None = None) -> IndexingRun`. When `None`, use `self._id_factory()` as today. When given, use as-is.
- All existing callers (tests) pass nothing → behaviour preserved.
- TDD: existing T1.5 tests must remain green; add one unit test asserting "when run_id given, created run uses that id".

##### Step 6 — API schemas [x]
- Edit `backend/src/local_rag/api/schemas/` — new file `indexing.py`.
- `RunStatusResponse(BaseModel)` with fields: `id: str`, `status: Literal["running","succeeded","failed"]`, `total: int`, `processed: int`, `skipped: int`, `failed: int`, `started_at: datetime`, `finished_at: datetime | None`, `error_reason: str | None`.
- `StartRunResponse(BaseModel)` = `RunStatusResponse` (returned 201 on fresh start).
- `AlreadyRunningResponse(BaseModel)` = `{detail: "indexing already running", run_id: str}` (returned 409).
- `DocumentCountResponse(BaseModel)` = `{count: int}`.

##### Step 7 — API router `/indexing` [x]
- New file `backend/src/local_rag/api/indexing.py`.
- `POST /indexing/runs`:
  - Call `scheduler.start_if_idle()`.
  - If `already_running=True` → `JSONResponse(status_code=409, content={"detail":"indexing already running","run_id":result.run_id})`.
  - Else fetch `run = scheduler.current_run_status()` (will be the freshly-created RUNNING row); return `201` with `RunStatusResponse`.
- `GET /indexing/runs/current`:
  - `run = scheduler.current_run_status()`; if `None` → `404 {"detail":"no indexing runs yet"}`; else serialize.
- `GET /indexing/documents/count`:
  - From `request.app.state.vector_store` get `documents` collection (`settings.chroma_collection`), call `count_distinct_source_paths`. Return `DocumentCountResponse(count=n)`.
- Dependency wiring via `api/deps.py`.

##### Step 8 — Wire deps in `api/deps.py` [x]
- Add factories: `get_indexing_scheduler(request)` returns `request.app.state.indexing_scheduler` (singleton built in lifespan; in-process lock state must persist across requests).
- Add `get_vector_store(request)` returning `request.app.state.vector_store`.
- Add `get_run_repository(request)` returning `SqliteIndexingRunRepository(connect=lambda: connect(s.sqlite_path))`. (Could be reused inside scheduler too — see Step 9.)

##### Step 9 — Compose root in `main.py` lifespan [x]
- Edit `backend/src/local_rag/main.py`.
- Inside `lifespan`, after `app.state.vector_store = ChromaVectorStore(...)`:
  - Build folder repository, walker (`default_walker()`), filesystem probe, system clock, run repository, embedder (`OllamaEmbedder` via settings), chunker (`RecursiveCharacterChunker()`), `IngestOne(...)`, `RunIndexing(... collection_name=settings.chroma_collection ...)`.
  - Build `executor` adapter: capture event loop via `asyncio.get_running_loop()`; expose `def submit(fn): loop.run_in_executor(None, fn)`. Store loop on closure.
  - Build `IndexingScheduler(run_indexing=..., run_repository=..., executor=submit)`. Save as `app.state.indexing_scheduler`.
  - **Startup auto-run (AC-001-003-001):** if `folder_repository.list().folders` non-empty → `app.state.indexing_scheduler.start_if_idle()`. Do not await — executor schedules in background.
- Register `indexing_router` via `app.include_router(indexing_router)`.

##### Step 10 — Integration tests (real SQLite, real Chroma, stub embedder, fake walker/loaders allowed) [x]
- New file `backend/tests/integration/test_indexing_api.py` using `httpx.AsyncClient` against the FastAPI app via lifespan override. Pattern: build a minimal app instance that mirrors `main.lifespan` but with stubbed Ollama embedder and pointing at temp data dir.
  - `test_AC_001_003_001_startup_run_kicks_off_when_folder_configured` — preconfigure a `Folder` row via direct SQLite insert before app starts; start app; poll `GET /indexing/runs/current` until `status==succeeded`; assert `total`>=1; assert `GET /indexing/documents/count` returns >0.
  - `test_AC_001_003_002_reindex_picks_up_new_files` — after first run, add a new file to the folder, `POST /indexing/runs`, poll until succeeded, count grows.
  - `test_AC_001_003_003_double_post_returns_409` — block scheduler executor with an event; `POST /indexing/runs` → 201 with `running` status; second `POST` → 409 with same `run_id`; release event; eventually current run is `succeeded`.
  - `test_get_current_returns_404_when_no_runs_and_no_folders` — fresh app, no folders, no runs → `404`.
  - `test_document_count_zero_when_empty_collection` — fresh app → `GET /indexing/documents/count` → `{"count":0}`.
- For the 409 test we must inject a blocking executor → easiest: build a test-only app factory that allows passing a pre-built `IndexingScheduler` (or a `RunIndexing` stub that waits on an event). Add a helper `build_app(*, scheduler=None)` to `main.py` or to a test fixture module that bypasses `main.app`. **Decision:** add `create_app(settings_override=None, scheduler_override=None)` factory function alongside `app = create_app()` to keep test seams clean. Existing tests that import `local_rag.main:app` keep working.

##### Step 11 — Unit tests already covered in Step 4 [x]
- Make sure they assert: lock prevents reentry, completion clears state, current/latest fallback, error path clears state.

##### Step 12 — `IngestOne` already accepts `run_id` (T1.4/T1.5) — verify no change required [x]
- Read `application/use_cases/ingest_one.py` to confirm. (Per T1.5 handover: yes, optional `run_id`.) No code change.

##### Step 13 — Lint + format + full test sweep [x]
- `uv run ruff check src tests`
- `uv run ruff format --check src tests`
- `uv run pytest`
- Expect ≥ existing 74 tests + new tests all green.

##### Step 14 — Manual smoke against running backend [x]
- `docker compose -f docker/docker-compose.yml up -d --build backend`
- `curl.exe -fsS http://localhost:8000/health` → `{"status":"ok"}`.
- If folder already configured from prior smoke (`/docs/sample` in bind mount), startup hook should fire. Poll `curl.exe http://localhost:8000/indexing/runs/current` until status `succeeded`.
- `curl.exe http://localhost:8000/indexing/documents/count` → `{"count":>0}`.
- `curl.exe -X POST http://localhost:8000/indexing/runs` while idle → 201; immediately again → 409 `indexing already running` with `run_id`.
- `docker compose down`.

##### Step 15 — Tick checkboxes [x]
- Update T1.6 Verification block (`[ ]` → `[x]` on all three lines).
- Update `Task complete: [ ]` → `[x]`.
- Tick every `[ ]` in this Detailed Plan as work proceeds.

##### Step 16 — Append PROGRESS.md session note [x]
- Append a new `# 2026-05-15 — T1.6 — Agent Session 12` block in **caveman** style describing key decisions: `create_app` factory, `run_id` param on `RunIndexing`, `latest()` on repo port, lock semantics, document-count via Chroma metadata distinct paths, executor adapter using `loop.run_in_executor`. Leave T1.7 handover notes: status payload shape, polling cadence guidance, 409 detail shape, document count endpoint.

---

**Risks / watch-outs:**
- `run_in_executor` requires capturing the running loop inside `lifespan` (not at module import). Store it; scheduler closure uses it.
- Chroma `delete(where=...)` empties metadata-tagged rows; document count must be computed at request time (don't cache).
- 409 response carries `run_id` of in-progress run — frontend uses to attach to status polling.
- All new tests must NOT call real Ollama. Stub embedder via DI into `IngestOne` inside `create_app` test overrides.
- `create_app` must remain importable without `LOCAL_RAG_DATA_DIR` set — tests pass `Settings(data_dir=tmp_path)` override.

---

### T1.7 — Indexing progress & summary UI; manual re-index button
- **User stories covered:**
  - US-001-004 — As a privacy-minded individual, I want to see progress and a summary of indexing, so that I know when my documents are ready to be queried.
  - US-001-003 (UI half) — As a privacy-minded individual, I want indexing to run automatically when the app starts and on demand via a re-index button, so that my chat answers reflect my latest documents without me having to restart the app every time.
- **Acceptance criteria covered:**
  - AC-001-003-001 (happy_path, UI displays count) — Given I launch the app with at least one configured folder, when the app finishes starting up, then indexing runs and the indexed-document count is shown to me.
  - AC-001-003-002 (happy_path, UI) — Given I have added new files to a configured folder while the app was running, when I press the re-index button, then the new files become queryable and the document count updates to reflect them.
  - AC-001-003-003 (edge_case, UI) — Given indexing is already in progress, when I press the re-index button again, then the app prevents a second simultaneous run and tells me indexing is already underway.
  - AC-001-004-001 (happy_path) — Given indexing has started, when files are being processed, then I see a progress indicator showing the number of files processed so far and the total to process.
  - AC-001-004-002 (happy_path) — Given indexing has completed, when I view the indexing status, then I see the number of files successfully indexed and the number skipped.
  - AC-001-004-003 (edge_case) — Given a configured folder is empty, when indexing completes, then the status shows zero files indexed without reporting an error.
  - AC-001-004-004 (unhappy_path) — Given indexing fails before completing (for example, the disk runs out of space), when the failure occurs, then the status shows an error explaining indexing did not finish and how to retry, and any partial progress is discarded so the next run starts cleanly.
- **Depends on:** T1.6, T1.2
- **Inputs:** indexing status + document-count endpoints, folder UI.
- **Outputs:**
  - `widgets/indexing-status/` shows live progress (`processed / total`) while running, summary (indexed + skipped counts + document-count) when complete, and a distinct error state with retry guidance when failed.
  - `features/reindex/` — "Re-index" button. Click → `POST /indexing/runs`. On a 409-style response, surface a non-blocking notice ("indexing is already underway") (AC-001-003-003).
  - Polling strategy in the status widget (while-running poll at a sensible cadence; stop polling at terminal state). Implementer chooses interval; document it.
  - Zero-files-indexed (AC-001-004-003) and failure (AC-001-004-004) cases render distinctly.
- **TDD notes:**
  - Vitest tests covering the four AC-001-004 cases by feeding the widget mocked status payloads.
  - Vitest tests for the re-index feature covering idle-click and in-progress-click behaviours.
- **Verification:**
  - [ ] `npm test` green
  - [ ] Manual smoke against compose
- **Out of scope:** chat (Phase 2).
- **Task complete:** [ ]

---

### T1.8 — E2E golden-path for ingestion (Playwright)
- **User stories covered:** EPIC-001 as a whole — As a privacy-minded individual, I want to point the app at folders of my personal documents so that their contents become searchable for chat.
- **Acceptance criteria covered (integration of):**
  - AC-001-001-001 (happy_path) — Given I am on the settings screen with no folders configured, when I add a valid local folder path, then the folder appears in my list of indexed sources.
  - AC-001-003-001 (happy_path) — Given I launch the app with at least one configured folder, when the app finishes starting up, then indexing runs and the indexed-document count is shown to me.
  - AC-001-003-002 (happy_path) — Given I have added new files to a configured folder while the app was running, when I press the re-index button, then the new files become queryable and the document count updates to reflect them.
  - AC-001-004-001 (happy_path) — Given indexing has started, when files are being processed, then I see a progress indicator showing the number of files processed so far and the total to process.
  - AC-001-004-002 (happy_path) — Given indexing has completed, when I view the indexing status, then I see the number of files successfully indexed and the number skipped.
- **Depends on:** T1.1 – T1.7
- **Inputs:** complete ingestion slice running under compose.
- **Outputs:**
  - One Playwright spec that boots the stack (or runs against an already-up stack — implementer documents the choice), seeds a temp folder with two tiny test files, opens the app, configures the folder, triggers re-index, and asserts the final summary shows two indexed files and zero skipped.
- **TDD notes:** Write the spec first; it must fail until the slice is wired end-to-end.
- **Verification:**
  - [ ] `npx playwright test` green
- **Out of scope:** edge-case E2E coverage; those stay in unit/integration layers.
- **Task complete:** [ ]

---

## Phase 1 exit criteria

- All EPIC-001 user stories deliver value end-to-end through the UI.
- All AC covered by tests.
- E2E spec passes against the compose stack.
