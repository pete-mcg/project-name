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
  - [x] `npm test` green
  - [x] Manual smoke against compose
- **Out of scope:** chat (Phase 2).
- **Task complete:** [x]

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

#### T1.8 — Detailed Plan
1. **Document the execution model in code comments/config:**
   - Make this E2E own the compose stack lifecycle, not an already-running developer stack.
   - Use a dedicated compose project name such as `local-rag-e2e` and tear it down with volumes after the run so SQLite/Chroma state starts clean for every `npx playwright test`.
   - Keep the existing Playwright `baseURL` at `http://localhost:5173`; compose publishes frontend there.
   - Use the existing compose `sample-docs` bind mount. The browser test creates a unique host subfolder under repo `sample-docs/`, then submits the matching backend-container path `/docs/sample/<unique-folder-name>` in the UI.

2. **Add Playwright compose setup/teardown helpers before the spec:**
   - Create `frontend/tests/e2e/global-setup.ts`.
   - From `globalSetup`, run:
     ```ts
     docker compose -p local-rag-e2e -f ../docker/docker-compose.yml down -v --remove-orphans
     docker compose -p local-rag-e2e -f ../docker/docker-compose.yml up --build -d
     ```
   - Wait for `http://localhost:8000/health` and `http://localhost:5173/` with bounded retries. Do not rely only on container health because Ollama/bootstrap can take longer on first model pull.
   - Create `frontend/tests/e2e/global-teardown.ts` that runs:
     ```ts
     docker compose -p local-rag-e2e -f ../docker/docker-compose.yml down -v --remove-orphans
     ```
   - Use Node `child_process.execFile`/`spawn` with args arrays, not shell string concatenation.
   - Set generous setup timeout in Playwright config because first Ollama model pull can be slow.

3. **Update `frontend/playwright.config.ts`:**
   - Add `globalSetup` and `globalTeardown` paths.
   - Remove or disable the current Vite `webServer` for E2E runs, because compose starts the frontend service.
   - Keep Chromium project.
   - Set `fullyParallel: false` for E2E while compose state is shared.
   - Increase `timeout` and `expect.timeout` enough for local indexing, e.g. test timeout 120s and expect timeout 30s.

4. **Write the failing golden-path spec first in `frontend/tests/e2e/ingestion.spec.ts`:**
   - Test name must reference covered ACs, for example:
     ```ts
     test("AC-001-001-001 AC-001-003-001 AC-001-003-002 AC-001-004-001 AC-001-004-002 ingestion golden path", async ({ page }) => {
     ```
   - In test setup, create a unique host folder under `../sample-docs/`, e.g. `e2e-${Date.now()}-${testInfo.workerIndex}`.
   - Seed it with one tiny supported file before adding the folder:
     ```txt
     alpha.txt -> "alpha local rag fixture"
     ```
   - Keep cleanup best-effort: delete only the unique subfolder after test, never remove `sample-docs` itself.

5. **Drive the UI through user-visible controls only:**
   - `page.goto("/settings")`.
   - Click `Add folder`.
   - Fill `Folder path` with `/docs/sample/<unique-folder-name>`.
   - Submit `Add`.
   - Assert the folder row shows `/docs/sample/<unique-folder-name>` to cover AC-001-001-001.
   - Click `Re-index`.
   - Assert progress appears using visible text `Indexing in progress` and a `processed / total` pattern to cover AC-001-004-001.
   - Wait for terminal summary:
     - `Indexed files: 1`
     - `Skipped files: 0`
     - `Queryable documents: 1`
   - This covers startup/manual count surface for the first indexed document.

6. **Cover new-file re-index in the same spec:**
   - After first success, write a second supported file into the same host folder:
     ```md
     beta.md -> "# Beta\n\nbeta local rag fixture"
     ```
   - Click `Re-index` again.
   - Assert progress appears again.
   - Wait for summary:
     - `Indexed files: 2`
     - `Skipped files: 0`
     - `Queryable documents: 2`
   - This covers AC-001-003-002 and AC-001-004-002 end-to-end.

7. **Make assertions resilient but exact on task outcomes:**
   - Use role/name locators where available: `getByRole("button", { name: "Add folder" })`, `getByLabel("Folder path")`, `getByRole("button", { name: "Re-index" })`.
   - Scope summary assertions to the settings page/indexing section if duplicate text appears.
   - Use `expect.poll` only for API-visible status/count if UI polling race makes DOM-only waiting flaky. Prefer DOM assertions first because this task is UI E2E.
   - Do not assert chat/search queryability; Phase 2 owns chat.

8. **Keep existing E2E smoke compatible:**
   - Leave `frontend/tests/e2e/home.spec.ts` unless it becomes redundant/flaky under compose.
   - If compose-owned config makes the old smoke fail, update it only to match the same running compose UI contract; do not remove meaningful coverage without replacing it.

9. **Run the required verification in order:**
   - From `frontend/`, run:
     ```powershell
     npx playwright test
     ```
   - If first run fails because Ollama models are not downloaded yet, inspect logs, then rerun once after bootstrap completes. Do not mark complete unless a clean `npx playwright test` pass occurs.
   - Run the normal frontend checks because Playwright config/spec changed:
     ```powershell
     npm test
     npm run lint
     npm run format:check
     ```

10. **Finish task bookkeeping only after green verification:**
    - Tick T1.8 verification checkbox.
    - Set `**Task complete:** [x]`.
    - Append `.task/progress/PROGRESS.md` with:
      - compose lifecycle decision,
      - fixture path mapping (`sample-docs/<id>` -> `/docs/sample/<id>`),
      - any first-run Ollama/model-pull caveat,
      - final command results.

---

## Phase 1 exit criteria

- All EPIC-001 user stories deliver value end-to-end through the UI.
- All AC covered by tests.
- E2E spec passes against the compose stack.
