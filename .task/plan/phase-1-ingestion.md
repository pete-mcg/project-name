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
  - [x] `uv run pytest` shows all three ACs covered
- **Out of scope:** embedding, vector storage, API exposure.
- **Task complete:** [x]

#### T1.3 — Detailed Plan

Backend-only task. No frontend, no DB, no API. Clean Architecture: define ports in `application/`, implement adapters in `infrastructure/`. TDD throughout — RED → GREEN → refactor per step.

**Conventions reminders:**
- Loader/walker ports live in `application/ports/`; implementations in `infrastructure/`.
- Domain stays pure — if a domain type is added it must have zero I/O.
- Test names tag the AC id (`test_AC_001_002_001_*`, etc.).
- Ruff clean before declaring done. `uv run pytest` from `backend/` (mirrors prior sessions).

##### Step 1 — Dependencies (add to `backend/pyproject.toml`)
- [x] Add runtime deps: `pypdf>=4.0` (PDF), `python-docx>=1.1` (DOCX). TXT and MD use stdlib (`pathlib.Path.read_text` + minimal Markdown handling — see Step 5). No new dev deps.
- [x] `uv sync` from `backend/` to refresh lock.
- [x] Verify all three FOSS, offline, actively maintained (pypdf MIT, python-docx MIT).

##### Step 2 — Fixtures
- [x] Create `backend/tests/fixtures/loaders/` (committed) containing:
  - `sample.txt` — 2–3 lines plain text, UTF-8, no BOM.
  - `sample.md` — small Markdown with a heading + paragraph + bullet list. Will assert text content survives, formatting may or may not.
  - `sample.pdf` — single-page PDF generated **once** via a tiny helper script committed under `backend/tests/fixtures/loaders/_gen_pdf.py` (uses pypdf to construct, OR commit a hand-made minimal PDF). Pick whichever is smallest/most stable. Content must contain a known phrase (e.g. `"hello from pdf"`) for assertion.
  - `sample.docx` — generated once via a `_gen_docx.py` helper using `python-docx`, containing a known phrase (e.g. `"hello from docx"`).
  - `corrupted.pdf` — a truncated/garbled PDF (e.g. first 50 bytes of `sample.pdf` plus random tail, or a file beginning with `%PDF-` followed by garbage). Goal: pypdf raises on parse.
  - `unsupported.png` — tiny 1×1 PNG (committed binary, ~70 bytes).
- [x] Generator scripts are committed but optional to run; outputs committed. Note in a fixture-level `README.md` (single short paragraph) which files are generated and how to regenerate.

##### Step 3 — Domain (optional, minimal)
- [x] Add `domain/document.py` defining a frozen `LoadedDocument` value object: `source_path: str` (absolute), `text: str`. No I/O, no validation beyond non-None types. Justification: keeps the loader return type in the inward layer; ports return a domain VO.
- [x] Unit test in `tests/unit/domain/test_document.py`: round-trip construct + immutability (`dataclasses.FrozenInstanceError` on mutation). RED → GREEN.

##### Step 4 — Application ports
- [x] `application/ports/document_loader.py`:
  - `DocumentLoaderPort` Protocol with `load(*, path: str) -> LoadedDocument`. Raises `DocumentLoadError` (defined alongside, NOT in `application/errors.py` unless it cleanly groups with existing ones — keep it co-located here for cohesion).
  - `class DocumentLoadError(Exception)` with `reason: str` attribute (set in `__init__`).
- [x] `application/ports/filesystem_walker.py`:
  - `SkippedFile` frozen dc: `path: str`, `reason: str` (free-form short string e.g. `"unsupported_type"`, `"unreadable"`, `"parse_error: ..."`).
  - `WalkResult` frozen dc: `supported_files: tuple[str, ...]` (absolute paths), `skipped: tuple[SkippedFile, ...]`.
  - `FilesystemWalkerPort` Protocol with `walk(*, folder_path: str) -> WalkResult`.
- [x] Unit tests under `tests/unit/application/test_ports_document.py` if non-trivial behaviour exists on the dataclasses (frozen/equality). Otherwise skip — pure type defs do not need tests.

##### Step 5 — Infrastructure: per-type loaders
Create `infrastructure/loaders/` with one module per loader. Each loader implements `DocumentLoaderPort.load`. On any parse/IO failure, raise `DocumentLoadError(reason=...)` — the walker (Step 6) catches it.

- [x] `infrastructure/loaders/__init__.py` — empty.
- [x] `infrastructure/loaders/txt_loader.py` — `TxtLoader`. Read with `Path(path).read_text(encoding="utf-8", errors="strict")`. On `UnicodeDecodeError` / `OSError` → `DocumentLoadError`.
- [x] `infrastructure/loaders/markdown_loader.py` — `MarkdownLoader`. Read as UTF-8 same as txt. **Decision:** keep markdown source as-is (do NOT strip syntax). Reason: retains heading/bullet semantics for later chunking; YAGNI on parser. Document this with a one-line comment.
- [x] `infrastructure/loaders/pdf_loader.py` — `PdfLoader`. Use `pypdf.PdfReader(path)`, iterate `reader.pages`, concatenate `page.extract_text() or ""` with `"\n"` separator. Catch `pypdf.errors.PyPdfError` and broad `Exception` (with a specific log) → `DocumentLoadError`. Empty-page output tolerated.
- [x] `infrastructure/loaders/docx_loader.py` — `DocxLoader`. Use `docx.Document(path)`, join `p.text` over `doc.paragraphs` with `"\n"`. Catch `docx.opc.exceptions.PackageNotFoundError` and `Exception` → `DocumentLoadError`.

**Per-loader unit tests** in `tests/unit/infrastructure/loaders/`:
- [x] `test_txt_loader.py` — loads `sample.txt`, asserts `text` contains known phrase, `source_path` is absolute. AC-tag where it covers happy path of AC-001-002-001 for txt.
- [x] `test_markdown_loader.py` — same pattern for `sample.md`.
- [x] `test_pdf_loader.py` — loads `sample.pdf`, asserts text contains `"hello from pdf"`. Separate test: `corrupted.pdf` → raises `DocumentLoadError` with non-empty `reason`.
- [x] `test_docx_loader.py` — loads `sample.docx`, asserts text contains `"hello from docx"`.
- [x] Each loader test names follow AC tag where applicable: e.g. `test_AC_001_002_001_pdf_loader_extracts_text`, `test_AC_001_002_003_pdf_loader_raises_on_corrupted_file`.

##### Step 6 — Infrastructure: filesystem walker
- [x] `infrastructure/fs/filesystem_walker.py` — `FilesystemWalker` implementing `FilesystemWalkerPort`.
  - Constructor takes a mapping of extensions to loaders, e.g. `{".txt": TxtLoader(), ".md": MarkdownLoader(), ".pdf": PdfLoader(), ".docx": DocxLoader()}`. Module-level factory `default_walker()` wires the defaults.
  - `walk(folder_path)` uses `Path(folder_path).rglob("*")` (recursive). For each entry:
    - Skip directories silently.
    - If `is_file()` and not readable (`os.access(R_OK)` false) → `SkippedFile(reason="unreadable")`.
    - Else look up loader by `suffix.lower()`. If absent → `SkippedFile(reason="unsupported_type")`.
    - Else attempt `loader.load(path=str(p))`. On `DocumentLoadError` → `SkippedFile(reason=f"parse_error: {err.reason}")`. **Important:** walker does NOT return loaded text — it only validates and returns paths. Re-loading at ingest time (T1.4) is intentional; alternative would be eager-load + memoise but YAGNI given file sizes.
  - **Decision to document inline:** the walker invokes loaders during the walk solely to detect parse errors up-front (so corrupt files are reported in the indexing summary). T1.4's `IngestOne` will re-load when chunking. If this proves wasteful, T1.4 may carry the loaded text forward — but for T1.3 the contract is: walk returns paths + skip reasons.
  - Returns `WalkResult(supported_files=tuple(absolute_paths), skipped=tuple(skipped))` — supported list excludes the failed-to-parse ones (they appear in `skipped` instead). This matches AC-001-002-003 ("that single file is skipped, its filename and the reason are listed").
- [x] Returned paths are absolute resolved (`Path(...).resolve()`) for downstream stability.

##### Step 7 — Walker integration test
- [x] `tests/integration/test_filesystem_walker.py`:
  - Build a temp folder (pytest `tmp_path`) by copying every fixture under `tests/fixtures/loaders/` (use `shutil.copy`) including the corrupted PDF and the PNG.
  - Call `default_walker().walk(folder_path=str(tmp_path))`.
  - **`test_AC_001_002_001_walker_returns_all_supported_files`** — assert 4 supported files (txt, md, pdf, docx) all by suffix.
  - **`test_AC_001_002_002_walker_skips_unsupported_types`** — assert the `.png` appears in `skipped` with `reason == "unsupported_type"` AND supported list still contains the 4 valid files.
  - **`test_AC_001_002_003_walker_skips_corrupted_file_with_reason`** — assert corrupted PDF in `skipped` with `reason.startswith("parse_error")`, and the 3 other supported files still in supported list (corrupted excluded). Note: this means total supported count for this test is 3 (txt, md, docx) and skipped contains both PNG + corrupted PDF (assertion form: corrupted-PDF path is in skipped with parse_error reason; PNG is in skipped with unsupported_type reason).
  - Subdirectory smoke (light): add one nested folder containing one extra `sample.txt` copy; assert walker recurses (count of supported `.txt` = 2).

##### Step 8 — Wire-up sanity
- [x] No changes to `main.py`, `api/`, or any FastAPI router — T1.3 outputs are purely application + infrastructure. The walker/loaders will be wired into the indexing use case in T1.5.
- [x] No new migrations (no DB tables for this task).

##### Step 9 — Quality gates
- [x] `uv run pytest` from `backend/` — all prior tests still green (23) plus new tests pass.
- [x] `uv run ruff check src tests` clean.
- [x] `uv run ruff format --check src tests` clean.
- [x] No frontend or compose changes — frontend/Playwright suites untouched (no need to re-run unless paranoia).

##### Step 10 — Plan bookkeeping
- [x] Tick each `[ ]` checkbox in this Detailed Plan as completed.
- [x] Tick the Verification box (`uv run pytest shows all three ACs covered`).
- [x] Tick **Task complete:** `[x]`.
- [x] Append a Progress Notes entry per the template in `.task/progress/PROGRESS.md` (caveman style), recording key decisions: lib choices (pypdf, python-docx), walker-invokes-loader-for-validation decision, fixture-generation approach, markdown-kept-as-source decision.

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
