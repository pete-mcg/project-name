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
  - [ ] Integration tests green
- **Out of scope:** orchestration over multiple folders, run-level status, failure-rollback semantics (T1.5), API surface, UI.
- **Task complete:** [ ]

#### T1.4 — Detailed Plan

**Scope recap.** Build the per-file ingestion pipeline `IngestOne(path) -> IngestResult` = `load → chunk → embed → upsert`. New: chunker (deterministic IDs), Embedder port + Ollama adapter, vector-store upsert path, default collection name. Real Chroma in tests; stubbed Embedder. No orchestration / API / UI.

##### 1. Dependencies + settings
- [ ] **1.1** Add `httpx>=0.27` to **runtime** deps in `backend/pyproject.toml` (currently dev-only). Run `uv sync`.
- [ ] **1.2** Extend `backend/src/local_rag/infrastructure/config.py` `Settings`:
  - `ollama_base_url: str = "http://ollama:11434"` (env `LOCAL_RAG_OLLAMA_BASE_URL`).
  - `ollama_embed_model: str = "all-minilm:22m"` (env `LOCAL_RAG_OLLAMA_EMBED_MODEL`).
  - `chroma_collection: str = "documents"` (env `LOCAL_RAG_CHROMA_COLLECTION`). Default collection name lives here so T1.5 reuses it.
  - Keep existing `env_prefix="LOCAL_RAG_"`.

##### 2. Domain
- [ ] **2.1** New `backend/src/local_rag/domain/chunk.py`:
  ```python
  @dataclass(frozen=True, slots=True)
  class Chunk:
      id: str
      source_path: str
      ordinal: int
      text: str
  ```
  No validation logic (pure VO). Unit test: round-trip + `FrozenInstanceError`.

##### 3. Application ports
- [ ] **3.1** New `application/ports/chunker.py`:
  ```python
  class ChunkerPort(Protocol):
      def chunk(self, *, document: LoadedDocument) -> list[Chunk]: ...
  ```
- [ ] **3.2** New `application/ports/embedder.py`:
  ```python
  class EmbedderError(Exception):
      def __init__(self, reason: str) -> None:
          super().__init__(reason); self.reason = reason

  class EmbedderPort(Protocol):
      def embed(self, *, texts: list[str]) -> list[list[float]]: ...
  ```
- [ ] **3.3** Extend `application/ports/vector_store.py`:
  - Add method to `VectorStorePort`:
    ```python
    def delete_by_source_path(self, collection: Any, *, source_path: str) -> None: ...
    def upsert(self, collection: Any, *, ids, embeddings, documents, metadatas) -> None: ...
    ```
  - Keep `add` for backward-compat; `upsert` is the new write path. (T1.5 will use upsert.)

##### 4. Infrastructure — Chunker
- [ ] **4.1** New `backend/src/local_rag/infrastructure/chunking/__init__.py`.
- [ ] **4.2** New `infrastructure/chunking/recursive_chunker.py` — `RecursiveCharacterChunker`:
  - Constructor: `chunk_size: int = 800`, `chunk_overlap: int = 100`. Defaults documented; comment why these values (balance between minilm context + retrieval granularity — minilm 256-token window, ~4 chars/token → 800 chars ≈ within window).
  - Algorithm: split by separators in order `["\n\n", "\n", ". ", " ", ""]` recursively, recombine to fit `chunk_size`, with `chunk_overlap` carryover (LangChain-style recursive split, hand-rolled — no LangChain dep yet).
  - Skip empty / whitespace-only chunks.
  - **Chunk ID = `sha256(f"{absolute_path}\x00{ordinal}\x00{normalised_text}").hexdigest()[:32]`** where `normalised_text = " ".join(text.split())` (collapse whitespace → stable across trivial reformatting).
  - Return `list[Chunk]`. Empty doc text → empty list.

##### 5. Infrastructure — Ollama embedder
- [ ] **5.1** New `backend/src/local_rag/infrastructure/embedding/__init__.py`.
- [ ] **5.2** `infrastructure/embedding/ollama_embedder.py` — `OllamaEmbedder`:
  - Ctor: `base_url: str`, `model: str`, `timeout_s: float = 60.0`, `client: httpx.Client | None = None` (DI for tests).
  - `embed(*, texts)` → `POST {base_url}/api/embed` body `{"model": self._model, "input": texts}`; response `{"embeddings": [[...], ...]}`. Validate length matches input.
  - Wrap `httpx.HTTPError` + non-200 status → raise `EmbedderError(reason=...)`.
  - Empty `texts` → return `[]` w/o HTTP call.

##### 6. Infrastructure — Chroma upsert + delete-by-source
- [ ] **6.1** Edit `infrastructure/vector/chroma_client.py` `ChromaVectorStore`:
  - Add `upsert(...)` → `collection.upsert(ids=..., embeddings=..., documents=..., metadatas=...)`.
  - Add `delete_by_source_path(collection, *, source_path)` → `collection.delete(where={"source_path": source_path})`.

##### 7. Application — IngestOne façade
- [ ] **7.1** New `application/use_cases/ingest_one.py`:
  ```python
  class IngestStatus(Enum):
      SUCCESS = "success"; SKIP = "skip"; FAIL = "fail"

  @dataclass(frozen=True, slots=True)
  class IngestResult:
      path: str
      status: IngestStatus
      chunks_written: int
      reason: str | None = None
  ```
- [ ] **7.2** `IngestOne` ctor (DI):
  - `loaders: Mapping[str, DocumentLoaderPort]` (suffix→loader, lowercase keys incl. dot e.g. `".pdf"`).
  - `chunker: ChunkerPort`, `embedder: EmbedderPort`, `vector_store: VectorStorePort`, `collection_name: str`.
- [ ] **7.3** `__call__(self, *, path: str) -> IngestResult`:
  1. Resolve suffix (lowercased). Unknown → `IngestResult(SKIP, reason="unsupported_type: <ext>", 0)`.
  2. `try: doc = loader.load(path=path)` — catch `DocumentLoadError` → `FAIL` w/ `reason=f"parse_error: {err.reason}"`.
  3. `chunks = chunker.chunk(document=doc)`. Empty list → `SUCCESS, chunks_written=0` (empty doc is not an error).
  4. `embeddings = embedder.embed(texts=[c.text for c in chunks])` — catch `EmbedderError` → `FAIL` w/ `reason=f"embed_error: {err.reason}"`.
  5. `collection = vector_store.get_or_create_collection(name=self._collection_name)`.
  6. `vector_store.delete_by_source_path(collection, source_path=path)` — purge prior vectors for this file so updated content replaces (plan: "updated source content replaces existing vectors for that file").
  7. `vector_store.upsert(collection, ids=[c.id], embeddings=embeddings, documents=[c.text], metadatas=[{"source_path": c.source_path, "ordinal": str(c.ordinal)}])`.
  8. Return `IngestResult(SUCCESS, chunks_written=len(chunks))`.
- [ ] **7.4** Note in docstring: removed-file cleanup is out of scope (T1.5+).

##### 8. Tests — Unit (`backend/tests/unit/`)
Write RED → GREEN per item.
- [ ] **8.1** `tests/unit/domain/test_chunk.py` — round-trip + frozen.
- [ ] **8.2** `tests/unit/infrastructure/chunking/test_recursive_chunker.py`:
  - `test_empty_text_returns_empty_list`.
  - `test_short_text_single_chunk` — text < chunk_size → 1 chunk, ordinal=0.
  - `test_long_text_multiple_chunks_with_overlap` — text > 2× chunk_size → ≥2 chunks; consecutive chunks share `chunk_overlap` chars.
  - **`test_chunk_id_stable_for_same_content`** — same `(path, text)` → identical IDs across two chunker instances. (Plan req: deterministic + stable.)
  - **`test_chunk_id_changes_when_text_changes`** — different text @ same ordinal → different ID.
  - **`test_chunk_id_normalises_whitespace`** — `"hello   world"` vs `"hello world"` → same ID (whitespace-normalised hash).
- [ ] **8.3** `tests/unit/infrastructure/embedding/test_ollama_embedder.py` — use `httpx.MockTransport`:
  - `test_empty_texts_returns_empty_no_http`.
  - `test_embed_posts_to_api_embed_with_model_and_input`.
  - `test_embed_raises_embedder_error_on_http_error`.
  - `test_embed_raises_embedder_error_on_non_200`.
- [ ] **8.4** `tests/unit/application/use_cases/test_ingest_one.py` — fakes for all ports:
  - `test_unsupported_extension_returns_skip` (e.g. `.png`).
  - `test_loader_error_returns_fail_with_parse_error_reason`.
  - `test_embedder_error_returns_fail_with_embed_error_reason`.
  - `test_empty_document_returns_success_zero_chunks_no_upsert`.
  - `test_happy_path_calls_delete_then_upsert_with_chunk_metadata` — assert call order via `unittest.mock.call_args_list` or fake recording.

##### 9. Tests — Integration (`backend/tests/integration/`)
Real Chroma (temp dir via tmp_path), stub `EmbedderPort` returning deterministic fake vectors (e.g. `[float(len(t)), 0.0, 0.0]` per text — keep dim small, len-keyed for uniqueness).
- [ ] **9.1** `tests/integration/test_ingest_one_chroma.py` — fixtures wire real `ChromaVectorStore` + real loaders (reuse `default_walker()` loader map or build fresh) + real `RecursiveCharacterChunker`:
  - **`test_ingest_one_writes_vectors_queryable_in_collection`** — ingest `tests/fixtures/loaders/sample.txt`; `collection.get(where={"source_path": path})` returns ≥1 row whose `documents[0]` starts with the file's text.
  - **`test_re_ingest_same_file_no_duplicates`** — ingest twice; total chunks for source_path unchanged.
  - **`test_modified_file_replaces_vectors`** — copy fixture to tmp_path, ingest, mutate file content, re-ingest; `collection.get` returns only chunks whose text matches new content (no stale chunks from first ingest).
  - **`test_unsupported_extension_returns_skip_no_writes`** — ingest `unsupported.png` → status SKIP, collection still empty.
  - **`test_corrupted_pdf_returns_fail_no_writes`** — ingest `corrupted.pdf` → status FAIL w/ `parse_error:` reason; no rows written.

##### 10. Wire-up / composition
- [ ] **10.1** **Do not** wire IngestOne into FastAPI yet (no endpoint per plan "Out of scope: API surface, UI"). Composition will land in T1.5/T1.6.
- [ ] **10.2** Do not touch `api/`, `main.py`, or frontend.

##### 11. Verification
- [ ] **11.1** `uv run pytest` — all suites green (unit + integration). Confirm new tests run.
- [ ] **11.2** `uv run ruff check .` clean.
- [ ] **11.3** `uv run ruff format --check .` clean.
- [ ] **11.4** No new compose services or env in `.env.example` beyond the two new `LOCAL_RAG_OLLAMA_*` vars already documented in T0.5; verify `.env.example` already has them — if missing, add the embed-model + base-url entries.
- [ ] **11.5** Tick plan boxes: T1.4 Verification + `**Task complete:** [x]`.

##### 12. Out-of-scope guardrails (do not do these here)
- No multi-file orchestration / progress / run schema (T1.5).
- No `RunIndexing` graph / LangGraph (T1.5).
- No API endpoints, no `IndexingScheduler` (T1.6).
- No UI (T1.7).
- No removed-file cleanup (explicitly out per plan).
- No real Ollama calls in tests.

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
