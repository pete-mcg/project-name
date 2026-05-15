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

#### T1.1 — Detailed Plan

> **TDD mandatory.** Write tests RED first per step, then minimum impl → GREEN. Order: domain → application → infrastructure → api.

##### 1. Pre-flight
- [x] Re-read `00-conventions.md` §3 (TDD), §4 (Clean Arch), §6 (Pydantic contract).
- [x] Confirm `backend/.devdata/` writable; lifespan from T0.4 boots clean (`uv run pytest -q` baseline 3/3).
- [x] No frontend changes this task. Do NOT touch `frontend/`.

##### 2. Domain layer — `backend/src/local_rag/domain/folder.py`
- [x] **RED:** create `backend/tests/unit/domain/test_folder.py`:
  - `test_folder_construct_valid` — `Folder(id=..., path="/abs/path", added_at=datetime.utcnow())` returns frozen entity with expected fields.
  - `test_folder_rejects_empty_path` — `pytest.raises(ValueError)` on `path=""` and `path="   "`.
- [x] **GREEN:** implement `Folder` as `@dataclass(frozen=True, slots=True)` with `__post_init__` validating `path.strip() != ""`. Fields: `id: str`, `path: str`, `added_at: datetime`. No FS calls here — purely structural validation.
- [x] No infra/framework imports. No `from pydantic …`.

##### 3. Application ports — `backend/src/local_rag/application/ports/folder_repository.py`
- [x] Define `FolderRepositoryPort(Protocol)` with kw-only methods:
  - `add(*, folder: Folder) -> None`
  - `list(*) -> FolderListResult`
  - `get(*, folder_id: str) -> Folder | None`
  - `delete(*, folder_id: str) -> bool` (returns True if a row was deleted).
- [x] Define `FolderListResult` (frozen dataclass) with fields `folders: tuple[Folder, ...]`, `recovery_failed: bool`. Domain-flavoured; **no Pydantic** here.
- [x] Define `FilesystemProbePort(Protocol)`: `is_readable_directory(*, path: str) -> bool`. (Wraps `Path.is_dir()` + `os.access(R_OK)` so use cases stay testable.)

##### 4. Application use cases — `backend/src/local_rag/application/use_cases/`
Create three files: `add_folder.py`, `list_folders.py`, `remove_folder.py`. Each is a small class taking ports via constructor (DI). Use cases own ID generation (`uuid4().hex`) and timestamp (`datetime.now(tz=timezone.utc)`).

- [x] **AddFolder**
  - Inputs: raw `path: str`.
  - Steps: trim, resolve absolute (`Path(path).expanduser().resolve(strict=False)`), call `FilesystemProbePort.is_readable_directory` → if False raise domain error `FolderNotUsableError(path, reason)`. Build `Folder(...)`, call `repo.add`. Return the persisted entity.
- [x] **ListFolders** — pure delegation to `repo.list()`; return `FolderListResult`.
- [x] **RemoveFolder** — delegate to `repo.delete`; raise `FolderNotFoundError(folder_id)` when delete returns False.
- [x] Error classes live in `application/errors.py`: `FolderNotUsableError(path, reason)`, `FolderNotFoundError(folder_id)`. Plain exceptions, carry message attributes for the API layer.

- [x] **RED:** `backend/tests/unit/application/test_folder_use_cases.py` using an in-memory `FakeFolderRepository` + `FakeProbe` (configurable readable set):
  - `test_AC_001_001_001_add_valid_folder_persists_and_returns`
  - `test_AC_001_001_002_add_two_folders_both_returned_by_list`
  - `test_AC_001_001_003_add_nonexistent_path_raises_FolderNotUsableError` (probe → False).
  - `test_AC_001_001_003_add_unreadable_path_raises_FolderNotUsableError` (probe → False, separate reason).
  - `test_remove_unknown_id_raises_FolderNotFoundError`.
  - `test_list_propagates_recovery_failed_flag` (fake set to `recovery_failed=True`).
- [x] **GREEN:** implement use cases minimally to pass.

##### 5. SQLite migration — `backend/src/local_rag/infrastructure/db/migrations/0002_create_folders.sql`
- [x] Single `CREATE TABLE folders (id TEXT PRIMARY KEY NOT NULL, path TEXT NOT NULL UNIQUE, added_at TEXT NOT NULL);`
- [x] Ordinal `0002_` after T0.4's `0001_create_schema_bootstrap.sql`.
- [x] Verify yoyo picks it up: `LOCAL_RAG_DATA_DIR=./.devdata uv run python -c "from local_rag.infrastructure.config import Settings; from local_rag.infrastructure.db.migrator import apply_migrations; apply_migrations(Settings())"` then `sqlite3 .devdata/app.db ".schema folders"`.

##### 6. Infrastructure repository — `backend/src/local_rag/infrastructure/repositories/sqlite_folder_repository.py`
- [x] Class `SqliteFolderRepository(FolderRepositoryPort)` taking a `sqlite3.Connection` (or a connection factory callable — pick callable for test isolation).
- [x] `add`: `INSERT INTO folders(id, path, added_at) VALUES(?,?,?)` with `added_at` as ISO-8601 UTC string. Wrap `sqlite3.IntegrityError` (UNIQUE) into a domain-level `FolderAlreadyExistsError(path)` in `application/errors.py`. Use case re-raises; API maps to 409.
- [x] `list`: `SELECT id, path, added_at FROM folders ORDER BY added_at ASC`. Iterate rows; for each, try to build `Folder(...)` — on `ValueError` (empty path) or `datetime.fromisoformat` failure, increment a `recovery_failed` flag, **continue** (the row is treated as missing). Return `FolderListResult(folders=tuple(valid), recovery_failed=bool(failures))`.
- [x] `get`: `SELECT … WHERE id = ?` → row or None. Same per-row deser-tolerance is **not** required here; only `list` carries the AC-004-003-003 contract.
- [x] `delete`: `DELETE FROM folders WHERE id = ?` → return `cur.rowcount == 1`.
- [x] **Filesystem probe adapter** `infrastructure/fs/filesystem_probe.py`: real `Path.is_dir() and os.access(path, os.R_OK)`.

##### 7. Infrastructure integration tests — `backend/tests/integration/test_sqlite_folder_repository.py`
- [x] Fixture: temp dir → `LOCAL_RAG_DATA_DIR` → run migrations → yield sqlite connection.
- [x] Tests:
  - `test_add_then_list_roundtrip`
  - `test_add_duplicate_path_raises_FolderAlreadyExistsError`
  - `test_delete_removes_row_and_returns_true`
  - `test_AC_004_003_003_corrupt_row_is_skipped_and_flag_set` — insert a raw row with `path=""` (or invalid ISO `added_at` like `"not-a-date"`) via direct SQL bypassing repo; assert `list()` returns the *valid* rows and `recovery_failed is True`.

##### 8. API layer — `backend/src/local_rag/api/folders.py` + Pydantic schemas
- [x] Schemas in `api/schemas/folders.py`:
  - `AddFolderRequest(BaseModel)`: `path: str` (min_length=1, strip_whitespace=True via `StringConstraints`).
  - `FolderResponse(BaseModel)`: `id: str`, `path: str`, `added_at: datetime`.
  - `ListFoldersResponse(BaseModel)`: `folders: list[FolderResponse]`, `recoveryFailed: bool` (use `Field(alias="recoveryFailed")` + `model_config = ConfigDict(populate_by_name=True)`; serialize with `by_alias=True` — frontend contract specifies camelCase per task spec).
  - `ErrorResponse(BaseModel)`: `detail: str` (FastAPI-standard shape; sufficient for the "human-readable message" requirement).
- [x] Router `api/folders.py` (`APIRouter(prefix="/folders", tags=["folders"])`):
  - `POST ""` → 201, body `FolderResponse`. Maps:
    - `FolderNotUsableError` → 400 `ErrorResponse(detail=…)`.
    - `FolderAlreadyExistsError` → 409.
  - `GET ""` → 200, body `ListFoldersResponse` (return with `by_alias=True`).
  - `DELETE "/{folder_id}"` → 204 on success; `FolderNotFoundError` → 404.
- [x] Dependency wiring in `api/deps.py`: `get_folder_repository(request)` reads `app.state` (set in lifespan) to hand back a `SqliteFolderRepository` bound to the per-request connection (open new connection per request via context manager — simpler than threading shared conn). `get_add_folder_use_case`, etc., wire repo + probe.
- [x] Register router in `main.py`: `app.include_router(folders.router)`.
- [x] Lifespan: open/cache a connection factory in `app.state.sqlite_connect` (callable returning a new `sqlite3.Connection`); register `SqliteFolderRepository` factory.

##### 9. API integration tests — `backend/tests/integration/test_folders_api.py`
Use `LifespanManager(app)` + `httpx.AsyncClient(transport=ASGITransport(app))` (T0.4 pattern). Each test sets `LOCAL_RAG_DATA_DIR` to a fresh tmp via `monkeypatch.setenv`.

- [x] `test_AC_001_001_001_post_valid_folder_returns_201_and_get_lists_it` (uses `tmp_path` for an actually-existing dir).
- [x] `test_AC_001_001_002_post_two_folders_get_returns_both`.
- [x] `test_AC_001_001_003_post_missing_path_returns_400_and_not_listed` (path under `tmp_path` that doesn't exist).
- [x] `test_post_duplicate_path_returns_409`.
- [x] `test_delete_returns_204_and_list_no_longer_contains_it`.
- [x] `test_delete_unknown_id_returns_404`.
- [x] `test_AC_004_003_003_corrupt_row_yields_recovery_failed_true_in_get` — open the migrated sqlite directly, insert a row with `path=""`, then `GET /folders` → JSON has `"recoveryFailed": true` and valid rows still present.
- [x] `test_get_response_uses_camelCase_recoveryFailed_key` — explicit contract guard.

##### 10. Verification block
- [x] `cd backend && uv run pytest -q` → all new + prior tests green.
- [x] `cd backend && uv run ruff format --check . && uv run ruff check .` → clean.
- [x] Manual smoke (per task Verification): start backend (`LOCAL_RAG_DATA_DIR=./.devdata uv run uvicorn local_rag.main:app --port 8000`) then:
  ```
  curl -X POST http://localhost:8000/folders -H "content-type: application/json" -d "{\"path\":\"./sample-docs\"}"
  curl http://localhost:8000/folders
  ```
  Stop+restart server, `curl http://localhost:8000/folders` → folder still present.
- [x] `docker compose -f docker/docker-compose.yml up -d --build backend` → `/health` still 200; `POST /folders` against a path that exists *inside* the container (`/docs/sample`) works. Tear down with `down` (no `-v`).
- [x] Tick all four `[ ]` checkboxes in §Verification and `**Task complete:** [x]`.

##### 11. Out-of-scope reminders
- No frontend code. No `entities/folder/` Zod yet (T1.2 owns it).
- No indexing trigger, no walker, no Chroma writes.
- No auth, no path-traversal hardening beyond `Path.resolve`.
- Do not delete old `.devdata/app.db` from prior tasks; migrations are additive.

##### 12. Progress notes
- [x] Append a `# 2026-05-15 — T1.1 — Agent Session N` block to `.task/progress/PROGRESS.md` in full caveman per template.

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
  - [ ] `npm test` green
  - [ ] Manual smoke against running backend confirms round-trip
- **Out of scope:** indexing trigger UI (T1.7), model-selection UI (Phase 4).
- **Task complete:** [ ]

---

### T1.3 — Document loaders for PDF, TXT, MD, DOCX (US-001-002)
- **User stories covered:**
  - US-001-002 — As a privacy-minded individual, I want my PDF, plain text, Markdown, and Word documents in the configured folders to be indexed, so that I can ask questions about their content.
- **Acceptance criteria covered:**
  - AC-001-002-001 (happy_path) — Given I have configured a folder containing PDF, .txt, .md and .docx files, when indexing runs, then all files of these types are read and their content becomes available for chat.
  - AC-001-002-002 (edge_case) — Given a configured folder contains files of unsupported types (for example .png or .zip), when indexing runs, then unsupported files are skipped and the supported files are still indexed.
  - AC-001-002-003 (unhappy_path) — Given a configured folder contains a corrupted or unreadable supported file, when indexing runs, then that single file is skipped, its filename and the reason are listed in the indexing summary, and the rest of the indexing completes successfully.
- **Depends on:** T0.1
- **Inputs:** backend scaffold (no DB dependency).
- **Outputs:**
  - Application port `DocumentLoader` returns a normalised representation: `(source_path, text, per-chunk-metadata-friendly fields)`. Chunking strategy decided at implementation time; requirement: downstream embedding/retrieval can attribute snippets back to a filename + position in source.
  - Infrastructure implementations for PDF, TXT, MD, DOCX (one per type). Implementer chooses the library per type (FOSS, offline).
  - Filesystem walker (application port + infra impl) yields supported files from a folder and returns a list of skipped paths with reasons (unsupported type, unreadable, parse error).
- **TDD notes:**
  - Unit tests per loader against small fixture files committed under `backend/tests/fixtures/`.
  - Integration test for the walker against a temp folder containing: one of each supported type, one unsupported (`.png`), one corrupted (`.pdf` truncated). Asserts the three ACs.
- **Verification:**
  - [ ] `uv run pytest` shows all three ACs covered
- **Out of scope:** embedding, vector storage, API exposure.
- **Task complete:** [ ]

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
  - [ ] Integration tests green
- **Out of scope:** orchestration over multiple folders, run-level status, failure-rollback semantics (T1.5), API surface, UI.
- **Task complete:** [ ]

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
  - [ ] All listed ACs covered
  - [ ] Tests green
- **Out of scope:** trigger lifecycle, lock, API endpoints (T1.6); UI (T1.7).
- **Task complete:** [ ]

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
  - [ ] API tests green
  - [ ] Manual smoke: start backend with a folder configured → status endpoint reports the run
  - [ ] Document-count endpoint returns a non-zero value once the run completes
- **Out of scope:** UI, progress visualisation.
- **Task complete:** [ ]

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
