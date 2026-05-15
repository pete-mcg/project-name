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
  - [ ] `npm test` green
  - [ ] Manual smoke against compose
- **Out of scope:** chat (Phase 2).
- **Task complete:** [ ]

#### T1.7 — Detailed Plan

1. **Orient on current frontend contracts and FSD boundaries**
   - Read the current T1.6 backend contract before writing tests:
     - `backend/src/local_rag/api/schemas/indexing.py`
     - `backend/src/local_rag/api/indexing.py`
   - Confirm expected payloads:
     ```ts
     type IndexingRunStatus = {
       id: string;
       status: "running" | "succeeded" | "failed";
       total: number;
       processed: number;
       skipped: number;
       failed: number;
       started_at: string;
       finished_at: string | null;
       error_reason: string | null;
     };

     type AlreadyRunning = {
       detail: string;
       run_id: string;
     };

     type DocumentCount = {
       count: number;
     };
     ```
   - Keep imports one-way by FSD:
     - `widgets/indexing-status` may import `shared/api` and `shared/ui`.
     - `features/reindex` may import `shared/api` and `shared/ui`.
     - `pages/settings` may compose the widget and feature.
     - `shared/api` must not import from `features`, `widgets`, `pages`, or `entities`.

2. **Add API client tests first (`shared/api`)**
   - Create `frontend/src/shared/api/__tests__/indexingClient.test.ts`.
   - Mock `fetch` with `vi.stubGlobal`, matching the existing folder API test style.
   - Add tests for:
     - `getCurrentIndexingRun()` parses `GET /api/indexing/runs/current`.
     - `getDocumentCount()` parses `GET /api/indexing/documents/count`.
     - `startIndexingRun()` parses a successful `POST /api/indexing/runs`.
     - `startIndexingRun()` throws a typed `IndexingAlreadyRunningError` on HTTP 409 and exposes `runId` plus `detail`.
     - Non-409 failures throw a normal typed API error with a useful message.
     - Invalid response payloads are rejected by Zod.
   - Run `npm test -- indexingClient` and confirm the tests fail because the client does not exist.

3. **Implement the indexing API client (`shared/api`)**
   - Add `frontend/src/shared/api/indexing.ts`.
   - Define Zod schemas and inferred types:
     - `IndexingRunStatusSchema`
     - `AlreadyRunningResponseSchema`
     - `DocumentCountResponseSchema`
     - `IndexingRunStatus`
     - `AlreadyRunningResponse`
     - `DocumentCountResponse`
   - Export functions:
     - `getCurrentIndexingRun(): Promise<IndexingRunStatus | null>`
       - Treat `204` and `404` as "no run yet" only if backend currently uses either; otherwise parse the T1.6 payload.
     - `getDocumentCount(): Promise<DocumentCountResponse>`
     - `startIndexingRun(): Promise<IndexingRunStatus>`
   - Add error classes:
     - `IndexingApiError { status, detail }`
     - `IndexingAlreadyRunningError extends IndexingApiError { runId }`
   - Use `/api/indexing/...` URLs, matching existing `folders.ts`.
   - Re-export schemas, functions, and types from `frontend/src/shared/api/index.ts`.
   - Re-run `npm test -- indexingClient`; fix until green.

4. **Add UI primitive needed for progress**
   - If no progress primitive exists, add shadcn progress:
     ```powershell
     npx shadcn@latest add @shadcn/progress
     ```
   - Ensure `frontend/src/shared/ui/progress.tsx` exists and is exported from `frontend/src/shared/ui/index.ts`.
   - If the generated primitive differs from local style, make only minimal style edits needed to match existing `Button`/`Alert` conventions.

5. **Write widget tests first (`widgets/indexing-status`)**
   - Create `frontend/src/widgets/indexing-status/ui/IndexingStatus.test.tsx` or `__tests__/IndexingStatus.test.tsx`, matching local test layout.
   - Mock `@shared/api` at the boundary; do not hit a real backend.
   - Use fake timers for polling:
     ```ts
     vi.useFakeTimers();
     await act(async () => {
       await vi.advanceTimersByTimeAsync(2000);
     });
     ```
   - Cover the four AC-001-004 cases with test names containing AC ids:
     - `AC-001-004-001`: running payload `{ processed: 2, total: 5 }` renders progress text `2 / 5` and a progressbar value near 40%.
     - `AC-001-004-002`: succeeded payload renders indexed count, skipped count, and document count from `getDocumentCount()`.
     - `AC-001-004-003`: succeeded payload with `total: 0`, `processed: 0`, `skipped: 0`, document count `0` renders a distinct zero-files state and no error alert.
     - `AC-001-004-004`: failed payload renders a destructive error state using `error_reason` and retry guidance.
   - Add polling tests:
     - running state polls at the documented interval.
     - terminal `succeeded` or `failed` state stops polling.
   - Run `npm test -- indexing-status`; confirm fail.

6. **Implement `widgets/indexing-status`**
   - Add:
     - `frontend/src/widgets/indexing-status/ui/IndexingStatus.tsx`
     - `frontend/src/widgets/indexing-status/index.ts`
   - Export from `frontend/src/widgets/index.ts`.
   - Implement component contract:
     ```ts
     type IndexingStatusProps = {
       refreshKey?: number;
       pollIntervalMs?: number;
     };
     ```
   - Default `pollIntervalMs` to `2000`.
   - Add a short code comment documenting the cadence:
     ```ts
     // Poll only while a run is active; 2s keeps local UI fresh without noisy requests.
     ```
   - On mount and when `refreshKey` changes:
     - call `getCurrentIndexingRun()`.
     - call `getDocumentCount()` when there is no run or when the run is terminal.
   - While `status === "running"`:
     - render a visible label containing `processed / total`.
     - render progressbar value as `0` when `total === 0`; otherwise `Math.round((processed / total) * 100)`.
     - schedule next status poll.
   - When `status === "succeeded"`:
     - render `processed` as indexed count.
     - render `skipped`.
     - render document count.
     - for `total === 0`, show copy such as `No supported files found yet.` and do not render an error.
   - When `status === "failed"`:
     - render an `Alert variant="destructive"` with `error_reason ?? "Indexing did not finish."`.
     - include concise retry guidance, e.g. `Fix the problem, then run indexing again. Partial progress was discarded.`
   - Add an initial loading state and a non-destructive API-load-error state.
   - Prevent setState after unmount using a `cancelled` flag or `AbortController`.
   - Run `npm test -- indexing-status`; fix until green.

7. **Write re-index feature tests first (`features/reindex`)**
   - Create `frontend/src/features/reindex/__tests__/ReindexButton.test.tsx`.
   - Mock `@shared/api`.
   - Cover:
     - `AC-001-003-002`: click calls `startIndexingRun()`, disables the button while submitting, calls `onRunStarted(run.id)`, and clears any old notice.
     - `AC-001-003-003`: when API throws `IndexingAlreadyRunningError`, render non-blocking notice `indexing is already underway`, do not render destructive error, and call `onRunAlreadyRunning(runId)`.
     - generic API failure renders an error alert and re-enables the button.
   - Run `npm test -- reindex`; confirm fail.

8. **Implement `features/reindex`**
   - Add:
     - `frontend/src/features/reindex/ui/ReindexButton.tsx`
     - `frontend/src/features/reindex/index.ts`
   - Export from `frontend/src/features/index.ts`.
   - Component contract:
     ```ts
     type ReindexButtonProps = {
       onRunStarted?: (runId: string) => void;
       onRunAlreadyRunning?: (runId: string) => void;
     };
     ```
   - Use existing `Button` and `Alert`.
   - Button text: `Re-index`.
   - On click:
     - call `startIndexingRun()`.
     - disable while request is pending.
     - on success, call `onRunStarted(status.id)`.
     - on `IndexingAlreadyRunningError`, show `indexing is already underway` as `role="status"` and call `onRunAlreadyRunning(err.runId)`.
     - on other error, show `role="alert"` with a human-readable message.
   - Keep notice non-modal and non-blocking.
   - Run `npm test -- reindex`; fix until green.

9. **Compose status and re-index into Settings page**
   - Update `frontend/src/pages/settings/ui/SettingsPage.tsx`.
   - Import `IndexingStatus` from `@widgets/indexing-status` and `ReindexButton` from `@features/reindex`.
   - Add local state:
     ```ts
     const [indexingRefreshKey, setIndexingRefreshKey] = useState(0);
     ```
   - Render a compact ingestion section below folder list:
     - heading `Indexing`
     - `ReindexButton` aligned with the section heading.
     - `IndexingStatus refreshKey={indexingRefreshKey}`
   - On `onRunStarted` and `onRunAlreadyRunning`, increment `indexingRefreshKey` so the status widget refreshes immediately.
   - Keep current folder add/remove behaviour unchanged.
   - Do not add routing libraries or global state.

10. **Add or update Settings page integration tests**
   - Update `frontend/src/pages/settings/__tests__/SettingsPage.test.tsx`.
   - Mock folder API plus indexing API.
   - Add tests that:
     - render the indexing section on Settings.
     - `AC-001-003-001`: status summary displays document count.
     - clicking `Re-index` triggers status refresh path.
   - Keep existing T1.2 folder tests green.
   - Run `npm test -- SettingsPage`.

11. **Run full frontend verification**
   - Run:
     ```powershell
     npm test
     npm run build
     npm run lint
     npm run format:check
     ```
   - Fix only issues caused by T1.7.
   - If pre-existing lint warnings remain from empty barrel files, note them only if unchanged; do not churn unrelated files.

12. **Manual smoke against compose**
   - Start stack:
     ```powershell
     docker compose -f docker/docker-compose.yml up -d --build backend frontend
     ```
   - Open frontend and go to Settings.
   - Confirm:
     - indexing status renders without crashing.
     - document count appears after a successful startup/manual run.
     - pressing `Re-index` starts a run and status moves through running to terminal.
     - pressing `Re-index` during a running job shows `indexing is already underway`.
     - failed backend/status request renders a visible error state without breaking folder UI.
   - Stop stack after smoke if this session started it:
     ```powershell
     docker compose -f docker/docker-compose.yml down
     ```

13. **Finish task bookkeeping**
   - In `.task/progress/PROGRESS.md`, append a full-caveman T1.7 note with:
     - files/surfaces changed.
     - polling interval chosen.
     - API contract assumptions.
     - any unchanged pre-existing lint warnings.
   - In this T1.7 block, mark verification boxes `[x]` only after the commands/manual smoke pass.
   - Mark `**Task complete:** [x]` only when tests, build, lint/format, manual smoke, and progress notes are done.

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
