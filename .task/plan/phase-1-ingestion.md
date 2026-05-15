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

#### T1.2 — Detailed Plan

Order: RED tests first per slice, then minimum impl to GREEN, then wire route. shadcn primitives added on demand. No router lib — App shell uses a tiny `useState` page switch (YAGNI; T1.7+ may revisit if route count grows).

##### Step 0 — Read & confirm contract
- [x] Re-read T1.1 handover (`.task/progress/PROGRESS.md` session 7) — backend contract is:
  - `POST /folders` body `{path: string}` → `201 {id, path, added_at}`; errors `400` (invalid path / not usable), `409` (duplicate).
  - `GET /folders` → `200 {folders: [{id,path,added_at}, ...], recoveryFailed: boolean}` (camelCase, validated by integration test `test_get_response_uses_camelCase_recoveryFailed_key`).
  - `DELETE /folders/{id}` → `204`; `404` if missing.
  - All error bodies `{detail: string}` (FastAPI default).
- [x] Confirm vite proxy `/api → backend :8000` still live (see `vite.config.ts`).

##### Step 1 — shadcn primitives (one-shot add, then barrel-export)
- [x] From `frontend/`: `npx shadcn@latest add dialog input label alert --yes`. Writes to `src/shared/ui/`.
- [x] Append re-exports to `src/shared/ui/index.ts`:
  ```ts
  export * from "./dialog";
  export * from "./input";
  export * from "./label";
  export * from "./alert";
  ```
- [x] Run `npx tsc -b` + `npx oxlint` — confirm primitives compile clean before writing slice code.

##### Step 2 — `entities/folder/` (Zod schema + TS type, no UI)
- [x] Create `src/entities/folder/model/folder.ts`:
  ```ts
  import { z } from "zod";

  export const FolderSchema = z.object({
    id: z.string().min(1),
    path: z.string().min(1),
    added_at: z.string().datetime(),
  });
  export type Folder = z.infer<typeof FolderSchema>;
  ```
- [x] Create `src/entities/folder/index.ts` barrel: `export { FolderSchema, type Folder } from "./model/folder";`.
- [x] Replace `src/entities/index.ts` placeholder export with `export * from "./folder";`.

##### Step 3 — `shared/api/folders.ts` (typed client, Zod-validated)
- [x] RED — create `src/shared/api/__tests__/foldersClient.test.ts` covering:
  - `listFolders()` parses response (single folder + `recoveryFailed: false`); rejects malformed payload (missing `recoveryFailed`).
  - `addFolder({path})` posts JSON body, returns parsed folder on `201`.
  - `addFolder` on `400/409` throws `FolderApiError` carrying `status` + `detail` text from body `{detail}`.
  - `removeFolder(id)` resolves on `204`; throws `FolderApiError` on `404` with the body `detail`.
  - Mock global `fetch` via `vi.stubGlobal("fetch", vi.fn())`.
- [x] GREEN — create `src/shared/api/folders.ts`:
  ```ts
  import { z } from "zod";
  import { FolderSchema, type Folder } from "@entities/folder";

  export const ListFoldersResponseSchema = z.object({
    folders: z.array(FolderSchema),
    recoveryFailed: z.boolean(),
  });
  export type ListFoldersResponse = z.infer<typeof ListFoldersResponseSchema>;

  export class FolderApiError extends Error {
    constructor(readonly status: number, readonly detail: string) {
      super(detail);
      this.name = "FolderApiError";
    }
  }

  async function readDetail(res: Response): Promise<string> {
    try {
      const body = await res.json();
      return typeof body?.detail === "string" ? body.detail : res.statusText;
    } catch {
      return res.statusText;
    }
  }

  export async function listFolders(): Promise<ListFoldersResponse> {
    const res = await fetch("/api/folders");
    if (!res.ok) throw new FolderApiError(res.status, await readDetail(res));
    return ListFoldersResponseSchema.parse(await res.json());
  }

  export async function addFolder(input: { path: string }): Promise<Folder> {
    const res = await fetch("/api/folders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    if (!res.ok) throw new FolderApiError(res.status, await readDetail(res));
    return FolderSchema.parse(await res.json());
  }

  export async function removeFolder(id: string): Promise<void> {
    const res = await fetch(`/api/folders/${encodeURIComponent(id)}`, { method: "DELETE" });
    if (!res.ok) throw new FolderApiError(res.status, await readDetail(res));
  }
  ```
- [x] Extend `src/shared/api/index.ts`:
  ```ts
  export { listFolders, addFolder, removeFolder, FolderApiError, ListFoldersResponseSchema } from "./folders";
  export type { ListFoldersResponse } from "./folders";
  ```
- [x] Run vitest — RED → GREEN for folders client only.

##### Step 4 — `features/add-folder/` (dialog + submit + error display)
- [x] RED — create `src/features/add-folder/__tests__/AddFolderDialog.test.tsx`:
  - **AC-001-001-001 happy_path** — render dialog already open (control prop), type a non-empty path, click submit; `addFolder` mock called once with `{path}`, `onAdded` callback fires with returned `Folder`, no error shown.
  - **AC-001-001-003 unhappy_path** — `addFolder` rejects with `new FolderApiError(400, "Folder cannot be used: not a directory")`; assert the rendered alert contains the detail string; assert `onAdded` NOT called; assert dialog stays open.
  - Empty-input guard — submit disabled until path non-blank (trim).
  - Mock at boundary: `vi.mock("@shared/api", async (orig) => ({ ...(await orig()), addFolder: vi.fn() }))` (preserves `FolderApiError` export); cast per-test.
- [x] GREEN — create `src/features/add-folder/ui/AddFolderDialog.tsx`:
  - Controlled `open`/`onOpenChange` props (parent owns visibility, easier to test).
  - shadcn `Dialog` + `DialogContent` + `Input` + `Label` + `Button`.
  - Local `useState` for path + submitting + errorDetail.
  - `handleSubmit`: trim path → call `addFolder` → on success `onAdded(folder)` + reset state + `onOpenChange(false)`; on `FolderApiError` set `errorDetail = err.detail`; on unknown error set generic message.
  - Render shadcn `Alert variant="destructive"` with `role="alert"` when `errorDetail` set.
- [x] Create `src/features/add-folder/index.ts`: `export { AddFolderDialog } from "./ui/AddFolderDialog";`.

##### Step 5 — `features/list-folders/` (fetch + render rows + remove)
- [x] RED — create `src/features/list-folders/__tests__/FolderList.test.tsx`:
  - **Empty state** — `listFolders` resolves `{folders: [], recoveryFailed: false}` → renders empty-list copy ("No folders configured.") (this also feeds AC-004-003 empty-state copy; the AC-004-003-003 *notice* itself is wired in Step 6 / pages/settings, not here).
  - **AC-001-001-002 edge_case** — resolves with two folders → both paths visible as `<li>` rows.
  - **Remove path** — click row's remove button → `removeFolder(id)` called with the right id → row disappears from DOM.
  - Mock `listFolders` + `removeFolder` from `@shared/api`.
- [x] GREEN — `src/features/list-folders/ui/FolderList.tsx`:
  - Props: `folders: Folder[]`, `onRemoved(id: string): void`.
  - Renders `<ul>` of `<li>` rows: path text + shadcn `Button size="sm" variant="ghost"` "Remove" with `aria-label={`Remove folder ${path}`}`.
  - On click → `await removeFolder(id)` → `onRemoved(id)`; swallow `FolderApiError(404)` by still calling `onRemoved` (folder already gone server-side); otherwise surface error via `console.error` for now (no UI requirement for remove-failure in T1.2 AC).
- [x] `src/features/list-folders/index.ts`: `export { FolderList } from "./ui/FolderList";`.

##### Step 6 — `pages/settings/` (composition + data orchestration)
- [x] RED — create `src/pages/settings/__tests__/SettingsPage.test.tsx`:
  - **Initial load empty** — mock `listFolders` `{folders:[], recoveryFailed:false}` → "No folders configured." visible, "Add folder" button visible.
  - **AC-001-001-001 / -002** — click "Add folder" → dialog opens; submit valid path; `addFolder` returns `{id:"a",path:"/x",added_at:"2026-01-01T00:00:00Z"}`; new row appears without a refetch.
  - **AC-001-001-003** — invalid submit shows alert; list still shows whatever was loaded; row count unchanged.
  - **AC-004-003-003 (corrupt-config notice)** — mock `listFolders` resolves `{folders:[], recoveryFailed:true}` → empty-state copy AND a distinct notice (`role="status"` text like "Previous folder settings could not be recovered.") both visible.
- [x] GREEN — `src/pages/settings/ui/SettingsPage.tsx`:
  - `useEffect` on mount → `listFolders()` → store `folders` + `recoveryFailed`; on error set local `loadError` string (rendered as alert).
  - State: `folders`, `recoveryFailed`, `loadError`, `dialogOpen`.
  - Layout: heading "Settings"; "Add folder" Button → opens `AddFolderDialog`; pass `onAdded={(f) => setFolders(prev => [...prev, f])}`. `FolderList` with `onRemoved={(id) => setFolders(prev => prev.filter(...))}`. Recovery-failed notice rendered conditionally above the list.
- [x] `src/pages/settings/index.ts`: `export { SettingsPage } from "./ui/SettingsPage";`.
- [x] Append to `src/pages/index.ts`: `export * from "./settings";`.

##### Step 7 — App shell nav (minimal, no router lib)
- [x] Edit `src/app/App.tsx` to track a `view: "home" | "settings"` state and render a tiny `<nav>` with two `<Button variant="ghost">` controls; default `view = "home"`. Reason: AC requires settings screen to be "reachable from the app shell"; full router adds churn pre-Phase 2.
  ```tsx
  import { useState } from "react";
  import { Button } from "@shared/ui";
  import { HomePage } from "@pages/home";
  import { SettingsPage } from "@pages/settings";

  export function App() {
    const [view, setView] = useState<"home" | "settings">("home");
    return (
      <div className="flex min-h-screen flex-col">
        <nav className="flex gap-2 border-b p-3">
          <Button variant="ghost" onClick={() => setView("home")}>Home</Button>
          <Button variant="ghost" onClick={() => setView("settings")}>Settings</Button>
        </nav>
        {view === "home" ? <HomePage /> : <SettingsPage />}
      </div>
    );
  }
  ```
- [x] Existing `HomePage.test.tsx` still passes (renders HomePage in isolation, not via App).

##### Step 8 — Verification
- [x] `cd frontend && npm test` — all suites green (HomePage 3 + foldersClient + AddFolderDialog + FolderList + SettingsPage). Each AC has a named test that references its AC id in the test title.
- [x] `npx tsc -b` clean.
- [x] `npx oxlint` — no new errors (pre-existing 4 placeholder warns may disappear once `entities/index.ts` and `pages/settings/index.ts` carry real exports; that's fine).
- [x] `npx oxfmt --check` clean (run `npx oxfmt` first to normalise).
- [x] Manual smoke against running compose stack:
  1. `docker compose -f docker/docker-compose.yml up -d --build backend frontend`.
  2. Browser → `http://localhost:5173` → click "Settings".
  3. Add valid path `/docs/sample` (container-visible bind from T0.5) → row appears.
  4. Add the same path again → inline error alert shows backend's 409 detail; row count unchanged.
  5. Add `/does/not/exist` → inline error shows 400 detail.
  6. Remove the row → it disappears; `curl http://localhost:8000/folders` confirms backend agrees.
  7. `docker compose restart backend` → reload Settings → folders survive (round-trip persistence).
- [x] Tick both Verification boxes (`npm test green` + `Manual smoke …`) and `**Task complete:** [x]` in this file.

##### Out-of-scope guardrails (do NOT do)
- No indexing trigger UI / re-index button (T1.7).
- No `react-router-dom` install — App-state switch is intentional.
- No model-selection UI (Phase 4).
- No prettify of `HomePage.tsx`; keep its tests + behaviour intact.
- No backend changes; T1.1 contract is frozen.

##### Handover hints (for the implementer)
- Mocking `@shared/api` with `vi.mock` needs `async (orig) => ({...(await orig()), addFolder: vi.fn()})` so `FolderApiError` (a real class) remains exported. Otherwise `instanceof FolderApiError` checks in the dialog will silently fail in tests.
- shadcn dialog uses Radix portal — RTL queries default scope includes portal, no extra config.
- `npx shadcn` may rewrite `components.json` ordering; revert noise-only changes before commit.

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
