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
  - [ ] All listed ACs covered
  - [ ] Tests green
- **Out of scope:** trigger lifecycle, lock, API endpoints (T1.6); UI (T1.7).
- **Task complete:** [ ]

#### T1.5 — Detailed Plan

**Strategic choices locked here** (must be respected by implementation):
- **Partial-progress discard strategy = per-run chunk tagging.** Every vector written during a run carries metadata `{"run_id": <run_id>}` plus the existing `source_path`/`ordinal`. On catastrophic failure, the orchestrator deletes `where={"run_id": <run_id>}` from the collection before marking the run failed. Reason: staging-collection swap requires Chroma alias semantics that are non-trivial and brittle in `PersistentClient`; tagging is one extra metadata field plus one delete call.
- **Default Chroma collection only.** No per-run collections. Collection name comes from `settings.chroma_collection`.
- **Chunk IDs unchanged from T1.4.** Tagging adds metadata, not new IDs. Re-ingest of unchanged file in a later run still no-ops upsert wrt IDs but updates the `run_id` metadata field (acceptable — last-run-id tracking is fine).
- **`IngestOne.__call__` signature gains optional `run_id: str | None = None`.** When set, written into metadata. When `None`, behaviour unchanged (T1.4 tests still green). The orchestrator always passes a `run_id`.
- **Folder-level missing/unreadable check uses `FilesystemProbePort.is_readable_directory` (already exists from T1.1).** Walker is not called for unreadable folders.
- **LangGraph used.** Plan §2 mandates it for RAG orchestration; orchestrator implemented as a `StateGraph` with two compute nodes (`discover`, `process`) and a terminal `finalize` node. Catastrophic failure raised inside a node is caught at the `RunIndexing.__call__` boundary and routed to a cleanup path (delete tagged vectors, persist `failed` status). LangGraph here is mostly structural — we are not branching on LLM output — but the node decomposition gives us testable units and matches the plan.
- **Clock injection** for deterministic timestamps. Application port `ClockPort` with `now() -> datetime` (UTC). Default infra adapter returns `datetime.now(UTC)`; tests inject a fake.

##### Step 1 — Add dependency
1. `backend/pyproject.toml`: add `"langgraph>=0.2"` to runtime `dependencies`.
2. From `backend/`: `uv sync` (regenerates `uv.lock`).
3. Commit lockfile updates with the task.

##### Step 2 — SQLite migration `0003_create_indexing_runs.sql`
Create `backend/src/local_rag/infrastructure/db/migrations/0003_create_indexing_runs.sql`:

```sql
CREATE TABLE indexing_runs (
    id TEXT PRIMARY KEY NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed')),
    total INTEGER NOT NULL DEFAULT 0,
    processed INTEGER NOT NULL DEFAULT 0,
    skipped INTEGER NOT NULL DEFAULT 0,
    failed INTEGER NOT NULL DEFAULT 0,
    error_reason TEXT
);

CREATE TABLE indexing_run_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    path TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('indexed', 'skipped', 'failed', 'folder_missing')),
    reason TEXT,
    FOREIGN KEY (run_id) REFERENCES indexing_runs(id)
);

CREATE INDEX idx_indexing_run_items_run_id ON indexing_run_items(run_id);
```

Notes:
- `error_reason` on `indexing_runs` carries the catastrophic-failure reason (AC-001-004-004).
- `folder_missing` outcome stores folder-level errors (AC-001-003-004); `path` holds the folder path; `reason` holds the missing/unreadable reason.
- `started_at`/`finished_at` ISO-8601 strings to match T1.1 convention.

##### Step 3 — Domain layer
Create `backend/src/local_rag/domain/indexing_run.py`:

```python
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RunStatus(Enum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class ItemOutcome(Enum):
    INDEXED = "indexed"
    SKIPPED = "skipped"
    FAILED = "failed"
    FOLDER_MISSING = "folder_missing"


@dataclass(frozen=True, slots=True)
class IndexingRunItem:
    run_id: str
    path: str
    outcome: ItemOutcome
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class IndexingRun:
    id: str
    started_at: datetime
    finished_at: datetime | None
    status: RunStatus
    total: int
    processed: int
    skipped: int
    failed: int
    error_reason: str | None = None
```

Pure dataclasses, no validation needed beyond what enums enforce.

##### Step 4 — Application ports
Create `backend/src/local_rag/application/ports/clock.py`:

```python
from datetime import datetime
from typing import Protocol


class ClockPort(Protocol):
    def now(self) -> datetime: ...
```

Create `backend/src/local_rag/application/ports/indexing_run_repository.py`:

```python
from typing import Protocol

from local_rag.domain.indexing_run import IndexingRun, IndexingRunItem


class IndexingRunRepositoryPort(Protocol):
    def create(self, *, run: IndexingRun) -> None: ...
    def update_counts(
        self, *, run_id: str, total: int, processed: int, skipped: int, failed: int
    ) -> None: ...
    def mark_succeeded(self, *, run_id: str, finished_at) -> None: ...
    def mark_failed(self, *, run_id: str, finished_at, error_reason: str) -> None: ...
    def add_item(self, *, item: IndexingRunItem) -> None: ...
    def get(self, *, run_id: str) -> IndexingRun | None: ...
```

Extend `backend/src/local_rag/application/ports/vector_store.py`:
- Add method `delete_by_run_id(self, collection: Any, *, run_id: str) -> None: ...`

##### Step 5 — Extend `IngestOne` to accept `run_id`
Edit `backend/src/local_rag/application/use_cases/ingest_one.py`:
- `__call__` signature becomes `def __call__(self, *, path: str, run_id: str | None = None) -> IngestResult`.
- Metadata dict per chunk: `{"source_path": c.source_path, "ordinal": str(c.ordinal)}` becomes `{"source_path": c.source_path, "ordinal": str(c.ordinal), **({"run_id": run_id} if run_id else {})}`.
- All existing T1.4 tests still pass (call site uses default `run_id=None`).

##### Step 6 — Extend `ChromaVectorStore`
Edit `backend/src/local_rag/infrastructure/vector/chroma_client.py`:
- Add `delete_by_run_id(self, collection: Any, *, run_id: str) -> None: collection.delete(where={"run_id": run_id})`.

##### Step 7 — Infrastructure: clock adapter + SQLite run repo
Create `backend/src/local_rag/infrastructure/clock.py`:

```python
from datetime import UTC, datetime


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)
```

Create `backend/src/local_rag/infrastructure/repositories/sqlite_indexing_run_repository.py`:
- Mirror `SqliteFolderRepository` shape: `Callable[[], Connection]` factory injected; one `conn = self._connect()` per method; close in `finally`.
- `create`: `INSERT INTO indexing_runs(id, started_at, finished_at, status, total, processed, skipped, failed, error_reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)` — `finished_at`/`error_reason` `None`-as-SQL-`NULL`.
- `update_counts`: `UPDATE indexing_runs SET total=?, processed=?, skipped=?, failed=? WHERE id=?`.
- `mark_succeeded`: `UPDATE indexing_runs SET status='succeeded', finished_at=? WHERE id=?`.
- `mark_failed`: `UPDATE indexing_runs SET status='failed', finished_at=?, error_reason=? WHERE id=?`.
- `add_item`: `INSERT INTO indexing_run_items(run_id, path, outcome, reason) VALUES (?, ?, ?, ?)` (id autoincrement).
- `get`: `SELECT ... FROM indexing_runs WHERE id=?` → `IndexingRun` or `None`. Map enum from string.

##### Step 8 — Application use case `RunIndexing` (LangGraph)
Create `backend/src/local_rag/application/use_cases/run_indexing.py`.

State (typed dict for LangGraph):

```python
from typing import TypedDict
from local_rag.domain.indexing_run import IndexingRunItem


class RunState(TypedDict):
    run_id: str
    folders: list[str]              # absolute folder paths to process
    folder_errors: list[IndexingRunItem]   # folder_missing items discovered in discover pass
    files: list[str]                # supported files (from walker)
    file_skips: list[IndexingRunItem]      # walker-reported skips (unsupported/parse_error/unreadable)
    processed: int
    skipped: int
    failed: int
```

`RunIndexing` constructor (DI):

```python
class RunIndexing:
    def __init__(
        self,
        *,
        folder_repository: FolderRepositoryPort,
        filesystem_probe: FilesystemProbePort,
        walker: FilesystemWalkerPort,
        ingest_one: IngestOne,
        run_repository: IndexingRunRepositoryPort,
        vector_store: VectorStorePort,
        collection_name: str,
        clock: ClockPort,
        id_factory: Callable[[], str] = lambda: str(uuid.uuid4()),
    ) -> None: ...
```

Public method `def __call__(self) -> IndexingRun:`

Sequence inside `__call__`:

1. `run_id = id_factory()`, `started_at = clock.now()`.
2. Build `IndexingRun(id=run_id, started_at=started_at, finished_at=None, status=RUNNING, total=0, processed=0, skipped=0, failed=0, error_reason=None)`; `run_repository.create(run=...)`.
3. Build LangGraph `StateGraph(RunState)` with nodes `discover`, `process`, `finalize`. Edges: `START → discover → process → finalize → END`.
4. Run the graph inside a `try/except Exception` block. On any unhandled exception:
   - `vector_store.delete_by_run_id(collection, run_id=run_id)` (the partial-progress discard step).
   - `run_repository.mark_failed(run_id=run_id, finished_at=clock.now(), error_reason=str(exc))`.
   - Return the updated `IndexingRun`.
5. On success path (graph completes): `run_repository.mark_succeeded(...)`. Return updated run.

Node behaviour:

- **`discover` node**: iterate `folder_repository.list().folders`. For each folder:
  - If `not filesystem_probe.is_readable_directory(path=folder.path)`: append `IndexingRunItem(run_id, path=folder.path, outcome=FOLDER_MISSING, reason="folder_missing_or_unreadable")` to `state["folder_errors"]`; `run_repository.add_item(...)`; continue.
  - Else: `walker.walk(folder_path=folder.path)`. Extend `state["files"]` with `result.supported_files`. For each `SkippedFile`:
    - reason starts with `unsupported_type` → `outcome=SKIPPED, reason="unsupported_type"`.
    - reason starts with `parse_error:` → `outcome=FAILED, reason=<the parse_error string>`.
    - reason `unreadable` → `outcome=SKIPPED, reason="unreadable"`.
    - Append to `state["file_skips"]` and persist via `run_repository.add_item(...)`.
  - After walking all folders: `total = len(state["files"]) + len(state["file_skips"])` (folder_missing entries do NOT contribute to `total` — they are reported separately; rationale: `total` is "files to attempt", folder-missing is pre-discover). Update `state["skipped"]` with count of walker `unsupported_type`/`unreadable`, `state["failed"]` with count of walker `parse_error`. Call `run_repository.update_counts(run_id, total, processed=0, skipped=state["skipped"], failed=state["failed"])`.
- **`process` node**: iterate `state["files"]`. For each path:
  - `result = ingest_one(path=path, run_id=run_id)`.
  - Map to `IndexingRunItem`:
    - `IngestStatus.SUCCESS` → `outcome=INDEXED, reason=None`; `state["processed"] += 1`.
    - `IngestStatus.SKIP` → `outcome=SKIPPED, reason=result.reason`; `state["skipped"] += 1`.
    - `IngestStatus.FAIL` → `outcome=FAILED, reason=result.reason`; `state["failed"] += 1`.
  - `run_repository.add_item(...)`.
  - After each file (or every N — keep simple: every file): `run_repository.update_counts(run_id, total=len(state["files"]) + len(state["file_skips"]), processed=state["processed"], skipped=state["skipped"], failed=state["failed"])`.
- **`finalize` node**: no-op. Returns state unchanged. (Marker for graph completion; `__call__`'s success path handles `mark_succeeded`.)

Counts contract (anchor for tests):
- `total` = supported files + walker-rejected files (denominator for progress). Folder-missing entries are NOT in `total`.
- `processed` = files that returned `SUCCESS` from `IngestOne`.
- `skipped` = walker `unsupported_type` + walker `unreadable` + IngestOne `SKIP`. (IngestOne can also return SKIP for unsupported ext — should not happen because walker pre-filtered, but be defensive.)
- `failed` = walker `parse_error` + IngestOne `FAIL`.
- `processed + skipped + failed == total` on completion (invariant; assert in a unit test).

`AC-001-004-003` (empty folder) — falls out naturally: walker returns empty `supported_files`, `total=0`, all counts `0`, status `SUCCEEDED`.

##### Step 9 — Infrastructure composition root (none yet)
T1.5 does not wire `RunIndexing` into FastAPI. T1.6 owns that. Do NOT add an endpoint, scheduler, or startup hook in this task — it is explicitly out of scope.

Add the new use case + ports to relevant `__init__.py` re-exports only if existing modules already re-export their siblings (current convention: barrel-less; do not add new barrels).

##### Step 10 — Tests (TDD order: write each test, watch fail, implement, watch pass)

Test files (all under `backend/tests/`):

- `tests/unit/domain/test_indexing_run.py` — minimal sanity: enum values match SQL CHECK constraints; `IndexingRunItem` is frozen.
- `tests/unit/application/use_cases/test_run_indexing.py` — pure-fake test of the orchestrator with in-memory fakes for every port:
  - `test_AC_001_002_002_unsupported_files_are_skipped`: walker fake reports one `.png` skip + one `.txt` supported; assert run has `skipped >= 1`, `processed == 1`, `total == 2`, status `SUCCEEDED`.
  - `test_AC_001_002_003_corrupted_file_is_skipped_with_reason`: walker fake reports `parse_error: ...`; assert run item has `outcome=FAILED, reason starts with "parse_error:"`, `failed == 1`, status `SUCCEEDED` (run continues).
  - `test_AC_001_003_004_missing_folder_reported_and_run_continues`: two folders configured, probe returns `False` for one, `True` for the other; assert one `folder_missing` item recorded, the other folder is walked, status `SUCCEEDED`.
  - `test_AC_001_004_001_progress_total_set_after_discover`: spy on `run_repository.update_counts` — assert it is called with `total > 0` before the first `add_item(outcome=INDEXED)`.
  - `test_AC_001_004_002_summary_counts_after_success`: 3 supported, 1 unsupported, 1 corrupt; assert final `IndexingRun` has `processed=3, skipped=1, failed=1, total=5, status=SUCCEEDED`.
  - `test_AC_001_004_003_empty_folder_completes_without_error`: walker returns empty; assert `total=0, processed=0, skipped=0, failed=0, status=SUCCEEDED`, no error.
  - `test_AC_001_004_004_catastrophic_failure_discards_partial_progress`: configure an `IngestOne` fake that raises `RuntimeError("disk full")` on the second file; assert `vector_store.delete_by_run_id` was called once with the run id; assert `run_repository.mark_failed` called with `error_reason` containing `"disk full"`; assert final run status is `FAILED`.
  - `test_counts_invariant_processed_plus_skipped_plus_failed_equals_total`: parametrise over a few mixes.

- `tests/integration/test_run_indexing_chroma.py` — real SQLite (temp), real Chroma (temp), real loaders, real walker, real folder repo; stub `Embedder` (deterministic 3-dim fake from T1.4 tests); inject a controllable `FailingIngestOneWrapper` only for the catastrophic-failure case (wraps real `IngestOne`, raises after N files).
  - `test_AC_001_004_004_failed_run_leaves_no_queryable_vectors_from_that_run`: seed a folder with two .txt files; run normally → assert collection has chunks with `run_id=run_1`. Then run again with a failing wrapper; after the run, query `collection.get(where={"run_id": run_2_id})` returns empty AND `collection.get(where={"run_id": run_1_id})` still returns the original chunks.
  - `test_full_happy_path_persists_run_and_items`: real walker over a fixture folder containing the existing `tests/fixtures/loaders/` files plus one `.png` and one `corrupted.pdf`. Assert `indexing_runs` row status `succeeded`, counts match, `indexing_run_items` rows match expected outcomes.

Fakes/spies (in `tests/unit/application/use_cases/test_run_indexing.py`, define inline or in a small `_fakes.py` next to the test file):
- `FakeFolderRepo` — backed by a `list[Folder]`.
- `FakeProbe` — `is_readable_directory` returns from a `dict[str, bool]` map.
- `FakeWalker` — returns a pre-baked `WalkResult` per `folder_path`.
- `FakeIngestOne` — call-counted; behaviour driven by `dict[str, IngestResult]`. For the catastrophic test, raises `RuntimeError` on configured trigger.
- `FakeRunRepo` — in-memory dict; records `update_counts` and `add_item` call sequence so progress-order can be asserted.
- `FakeVectorStore` — records `delete_by_run_id` call.
- `FakeClock` — fixed `datetime`.

Mock only true externals: per §3 the integration test runs real Chroma + SQLite + filesystem + loaders. Only the catastrophic-failure injection uses a wrapper.

##### Step 11 — Run the suite + lints
1. From `backend/`: `uv run pytest` — expect all new tests green; all prior T1.1–T1.4 tests still green (count goes 58 → 58 + N_new).
2. `uv run ruff check src tests` — clean.
3. `uv run ruff format --check src tests` — clean.
4. `docker compose up -d --build backend` (compose stays healthy — DoD §5). `/health` still 200. No need to manually trigger a run (no endpoint yet — that's T1.6).
5. `docker compose down`.

##### Step 12 — Plan box updates + progress note
1. Tick all T1.5 Verification boxes (`[x]`).
2. Tick `**Task complete:** [x]`.
3. Append a `# 2026-05-15 — T1.5 — Agent Session 11` block to `.task/progress/PROGRESS.md` in full caveman style, capturing: strategy chosen (per-run tagging), counts invariant, new dep (langgraph), new migration, signature change to `IngestOne` (backward-compatible default), tests added, deferred work for T1.6.

##### Out-of-scope reminders (do NOT do in T1.5)
- No FastAPI endpoint. No scheduler. No startup hook. No lock. (All T1.6.)
- No UI. (T1.7.)
- No removed-file cleanup pass (plan §T1.4 + §T1.5 both explicit).
- Do not rename existing `IngestOne` parameters or remove the back-compat default for `run_id`.
- Do not switch chunk-id scheme or chunker constants.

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
