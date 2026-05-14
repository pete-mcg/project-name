# Phase 1 — Document Ingestion & Indexing (EPIC-001)

**Goal:** Enable the user to configure document folders, parse supported files into chunks, embed them with `all-minilm:22m` via Ollama, store vectors in ChromaDB, and observe progress + a summary. Delivers a vertical slice for EPIC-001.

**Phase entry:** Phase 0 complete. The stack is up under compose; SQLite + Chroma are reachable from the backend.

**Phase exit:** A user can add a folder via the UI, see indexing run on startup or on demand, see progress + summary, and recover gracefully from missing folders and corrupt files. Phase ends with a Playwright golden-path test.

---

### T1.1 — Folder configuration: domain, persistence, API (US-001-001)
- **User stories covered:** US-001-001; supports AC-004-003-003
- **Acceptance criteria covered:** AC-001-001-001, AC-001-001-002, AC-001-001-003; AC-004-003-003 (corrupt-config recovery signal — backend half)
- **Depends on:** T0.4
- **Inputs:** working SQLite + migrations.
- **Outputs:**
  - Domain entity `Folder` (id, absolute path, added-at). Domain validation: path must be non-empty.
  - Application use case `AddFolder` that performs filesystem validation (exists, readable directory) and persists the folder. Separate use cases for `ListFolders` and `RemoveFolder`.
  - SQLite migration creating a `folders` table.
  - Infrastructure repository implementing the application port. The repository's list operation must catch deserialisation / schema-mismatch errors per row, treat affected rows as missing, and surface a boolean `recovery_failed` signal on the list response so the frontend can render the AC-004-003-003 notice.
  - API endpoints: `POST /folders`, `GET /folders` (returns `{ folders: [...], recoveryFailed: bool }`), `DELETE /folders/{id}`.
  - Pydantic schemas for request/response; well-defined error response shape for the unhappy path (4xx with a human-readable message).
- **TDD notes:**
  - Domain unit tests for validation.
  - Application unit tests for the three use cases, with an in-memory repo fake.
  - Integration tests against a real temp SQLite DB and a real temp filesystem covering the three AC-001-001 cases.
  - Integration test for the corrupt-row case: seed a row that fails to deserialise, assert `GET /folders` returns the remaining valid rows and `recoveryFailed: true`.
- **Verification:** All four ACs covered by named tests; `curl POST /folders` against a running backend returns the new folder; restart preserves it.
- **Out of scope:** any UI, indexing.

---

### T1.2 — Folder configuration UI (US-001-001 frontend half)
- **User stories covered:** US-001-001
- **Acceptance criteria covered:** AC-001-001-001, AC-001-001-002, AC-001-001-003 (UI surface)
- **Depends on:** T1.1
- **Inputs:** working folder API.
- **Outputs:**
  - FSD `entities/folder/` exporting the Folder type (Zod schema + inferred TS type).
  - `features/add-folder/` containing the add-folder dialog component and submit handler.
  - `features/list-folders/` containing the list + per-row remove control.
  - A `pages/settings/` route that composes the two features and is reachable from the app shell.
  - API client functions in `shared/api/folders.ts` matching backend endpoints, with Zod validation of responses.
  - Inline error display when add fails (AC-001-001-003).
- **TDD notes:**
  - Vitest component tests: empty list → add valid → row appears; add invalid → error visible, list unchanged; two adds → two rows.
  - Mock the API client at the boundary; do not hit a real backend in component tests.
- **Verification:** `npm test` green; manual smoke against running backend confirms round-trip.
- **Out of scope:** indexing trigger UI (T1.6), model-selection UI (Phase 4).

---

### T1.3 — Document loaders for PDF, TXT, MD, DOCX (US-001-002)
- **User stories covered:** US-001-002
- **Acceptance criteria covered:** AC-001-002-001, AC-001-002-002, AC-001-002-003
- **Depends on:** T0.2
- **Inputs:** backend scaffold (no DB dependency).
- **Outputs:**
  - Application port `DocumentLoader` returning a normalised representation: `(source_path, text, per-chunk-metadata-friendly fields)`. The exact chunking strategy is decided at implementation time; the requirement is that downstream embedding/retrieval can attribute snippets back to a filename + position in source.
  - Infrastructure implementations for PDF, TXT, MD, DOCX (one per file type). The implementer chooses the library per type (FOSS, offline).
  - A filesystem walker (also application port + infra impl) that yields supported files from a folder and returns a list of skipped paths with reasons (unsupported type, unreadable, parse error).
- **TDD notes:**
  - Unit tests per loader, fed small fixture files committed under `backend/tests/fixtures/`.
  - Integration test for the walker against a temp folder containing: one of each supported type, one unsupported (`.png`), one corrupted (`.pdf` truncated). Asserts the three ACs.
- **Verification:** `uv run pytest` shows all three ACs covered.
- **Out of scope:** embedding, vector storage, API exposure.

---

### T1.4 — Embedding & vector-store pipeline (chunk → embed → upsert)
- **User stories covered:** supports US-001-002, US-001-003
- **Acceptance criteria covered:** underpins AC-001-002-001
- **Depends on:** T1.3, T0.4
- **Inputs:** loaders/walker available; Chroma reachable; Ollama with `all-minilm:22m` available (from T0.5).
- **Outputs:**
  - Application port `Embedder` plus an infrastructure adapter that calls Ollama's embed API using `all-minilm:22m`. Configurable via env.
  - A chunking step that splits loader output into chunks suitable for retrieval. The implementer chooses the strategy (e.g. recursive splitter, token-budget, sentence-aware) subject to two constraints:
    - **Chunk IDs are deterministic and stable across re-index runs for unchanged source files.** Recommended (but not mandated): hash of `(absolute_path, chunk_ordinal, normalised_chunk_text)`. This allows the upsert path (next constraint) to no-op on unchanged files.
    - **Upsert semantics:** writing the same chunk id with the same content is a no-op; updated source content replaces existing vectors for that file; removed source files leave their old vectors in place for now (cleanup is **out of scope** for this plan).
  - A small façade `IngestOne(file) -> IngestResult` that performs `load → chunk → embed → upsert into the default Chroma collection` for one file and returns success/skip/fail with a reason.
- **TDD notes:**
  - Unit tests for the chunker around ID stability (same content → same IDs; changed content → different IDs).
  - Integration test against real Chroma (temp dir) and a stub Embedder (deterministic fake vectors): ingest one fixture file → vectors queryable; re-ingest same file → no duplicates; modify file → vectors updated.
  - Do **not** call the real Ollama model in tests — too slow.
- **Verification:** Integration tests green.
- **Out of scope:** orchestration over multiple folders, run-level status, failure-rollback semantics (T1.5), API surface, UI.

---

### T1.5 — Indexing orchestration: RunIndexing use case, run schema, failure semantics
- **User stories covered:** US-001-003, US-001-004 (data layer)
- **Acceptance criteria covered:** AC-001-002-002, AC-001-002-003, AC-001-003-004, AC-001-004-001 (totals), AC-001-004-002, AC-001-004-003, AC-001-004-004
- **Depends on:** T1.1, T1.3, T1.4
- **Inputs:** folder repo, walker, IngestOne façade.
- **Outputs:**
  - Application use case `RunIndexing` orchestrated as a **LangGraph** graph (tech-stack mandates LangGraph for RAG orchestration; treating ingestion as part of RAG is acceptable). The graph performs two passes: (a) **discover pass** walks all folders and produces the complete list of supported files to process — this is the `total` for progress reporting (AC-001-004-001); (b) **process pass** iterates the discovered list calling `IngestOne` per file, updating `processed` after each.
  - Folder-level handling: missing/unreadable folder is recorded with a reason and the run continues with the remaining folders (AC-001-003-004).
  - File-level handling: unsupported types and corrupted files are recorded with reasons; processing continues (AC-001-002-002, AC-001-002-003).
  - **Partial-progress discard on catastrophic failure (AC-001-004-004):** implementer chooses one of two concrete strategies and documents it in code:
    - *Per-run staging collection:* writes go to a temporary Chroma collection during the run; on success the collection is atomically swapped/aliased into place; on failure the temp collection is dropped.
    - *Per-run chunk tagging:* every chunk written during a run carries the run id in its metadata; on failure all chunks with that run id are deleted before the run is marked failed.
    The testable requirement is: after a simulated catastrophic failure, the previous successful run's vectors remain queryable and no chunks from the failed run are queryable.
  - SQLite migration: `indexing_runs` table (run id, started-at, finished-at, status `running|succeeded|failed`, counts `total/processed/skipped/failed`) plus `indexing_run_items` (run id, file path, outcome, reason).
- **TDD notes:**
  - Integration tests using real SQLite, real Chroma (temp), real loaders, stub Embedder. Cover each AC above with a named test.
- **Verification:** All listed ACs covered; tests green.
- **Out of scope:** trigger lifecycle, lock, API endpoints (T1.6); UI (T1.7).

---

### T1.6 — Indexing trigger lifecycle: startup, manual API, single-run lock, document-count endpoint
- **User stories covered:** US-001-003
- **Acceptance criteria covered:** AC-001-003-001 (count surface), AC-001-003-002, AC-001-003-003
- **Depends on:** T1.5
- **Inputs:** working `RunIndexing` use case.
- **Outputs:**
  - Application service `IndexingScheduler` exposing: `start_if_idle()`, `is_running()`, `current_run_status()`. Uses an in-process lock; concurrent invocations return "already running".
  - FastAPI startup hook: if at least one folder is configured, kicks off indexing as a background task without blocking the event loop. If zero folders, does nothing (delegates to Phase 4 empty state).
  - API endpoints:
    - `POST /indexing/runs` → starts a run, or returns a 409-style response carrying the in-progress run id when already running.
    - `GET /indexing/runs/current` → status of the current/most-recent run including counts (`total`, `processed`, `skipped`, `failed`).
    - `GET /indexing/documents/count` → total number of distinct source files currently represented in the vector store (used by AC-001-003-001's "indexed-document count is shown to me"). Implementer chooses how to compute it (e.g. distinct source paths in Chroma metadata, or a derived counter maintained by T1.5's run).
  - Pydantic schemas for all three payloads.
- **TDD notes:**
  - Unit tests for the scheduler's lock behaviour.
  - Integration tests: startup-with-folder triggers a run; double-POST returns the 409-style response; status endpoint reports counts; document-count endpoint reflects ingested files after a successful run.
- **Verification:** API tests green; manual smoke: start backend with a folder configured → status endpoint reports the run; document-count endpoint returns a non-zero value once it completes.
- **Out of scope:** UI, progress visualisation.

---

### T1.7 — Indexing progress & summary UI; manual re-index button
- **User stories covered:** US-001-004, US-001-003 (UI half)
- **Acceptance criteria covered:** AC-001-003-001 (UI displays count), AC-001-003-002 (UI), AC-001-003-003 (UI), AC-001-004-001, AC-001-004-002, AC-001-004-003, AC-001-004-004
- **Depends on:** T1.6, T1.2
- **Inputs:** indexing status + document-count endpoints, folder UI.
- **Outputs:**
  - `widgets/indexing-status/` showing live progress (`processed / total`) while running, the summary (indexed + skipped counts + document-count) when complete, and a distinct error state with retry guidance when failed.
  - `features/reindex/` containing the "Re-index" button. Click → `POST /indexing/runs`. On a 409-style response, surface a non-blocking notice ("indexing is already underway") (AC-001-003-003).
  - Polling strategy in the status widget (while-running poll at a sensible cadence; stop polling at terminal state). Implementer chooses interval; document it.
  - Zero-files-indexed (AC-001-004-003) and failure (AC-001-004-004) cases render distinctly.
- **TDD notes:**
  - Vitest tests covering the four AC-001-004 cases by feeding the widget mocked status payloads.
  - Vitest tests for the re-index feature covering idle-click and in-progress-click behaviours.
- **Verification:** `npm test` green; manual smoke against compose.
- **Out of scope:** chat (Phase 2).

---

### T1.8 — E2E golden-path for ingestion (Playwright)
- **User stories covered:** EPIC-001 as a whole
- **Acceptance criteria covered:** integration of AC-001-001-001, AC-001-003-001/002, AC-001-004-001/002
- **Depends on:** T1.1 – T1.7
- **Inputs:** complete ingestion slice running under compose.
- **Outputs:**
  - One Playwright spec that boots the stack (or runs against an already-up stack — implementer documents the choice), seeds a temp folder with two tiny test files, opens the app, configures the folder, triggers re-index, and asserts the final summary shows two indexed files and zero skipped.
- **TDD notes:** Write the spec first; it must fail until the slice is wired end-to-end.
- **Verification:** `npx playwright test` green.
- **Out of scope:** edge-case E2E coverage; those stay in unit/integration layers.

---

## Phase 1 exit criteria

- All EPIC-001 user stories deliver value end-to-end through the UI.
- All acceptance criteria are covered by tests.
- The E2E spec passes against the compose stack.
