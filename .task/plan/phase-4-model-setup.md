# Phase 4 — Local Model Setup & Empty States (EPIC-004)

**Goal:** Make Ollama failure modes legible, let the user choose which local model to use, ensure the first-run / no-folders experience is unambiguous.

**Phase entry:** Phases 0–3 complete. App uses a hardcoded `phi3:mini` / `all-minilm:22m` until this phase.

**Phase exit:** Users can pick from available local models, receive clear errors when Ollama is unreachable, and see the right empty state when no folders are configured. Phase ends with a Playwright golden-path test.

> You have access to the `shadcn` skill, which you should use for `shacn` tasks.
> You have access to the `playwright-cli` skill, which you should use for `playwright` tasks. You must spawn a subagent if using this `playwright` tool, to avoid context pollution.

---

### T4.1 — Ollama reachability & health endpoint (US-004-002)
- **User stories covered:**
  - US-004-002 — As a privacy-minded individual, I want the app to tell me clearly when my local model is not running, so that I can fix it without confusion.
- **Acceptance criteria covered:**
  - AC-004-002-001 (unhappy_path, backend half) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - AC-004-002-002 (happy_path) — Given the local model service was unreachable and I have now started it, when I retry from the error screen, then the connection is re-established and chatting works normally.
  - AC-004-002-003 (edge_case, backend half) — Given the local model becomes unreachable mid-conversation, when I send my next message, then I see the same clear error and my conversation history is preserved.
- **Depends on:** T0.5
- **Inputs:** Ollama service running in compose.
- **Outputs:**
  - Application port `LlmRuntimeStatus` + infra adapter that pings Ollama and returns a structured status: `reachable | unreachable`, optional error detail, and (when reachable) the list of installed models.
  - `GET /llm/status` exposes the status. Includes a `retry` semantic — each call re-checks; no stale cache that would prevent recovery.
  - Chat endpoint behaviour change: before starting generation, check reachability. If unreachable, emit an `error` event with code `ollama_unreachable` and the recommended start command. Mid-generation loss is already covered by Phase 2's mid-stream error path (AC-002-002-003) — verify the error payload here also carries enough info for the UI to show the same "Ollama not reachable" screen (AC-004-002-003).
- **TDD notes:**
  - Integration tests with a stub Ollama client: reachable → status ok; unreachable → status error with command hint; chat against unreachable backend yields the new error event.
- **Verification:**
  - [x] Tests green
  - [x] `docker compose stop ollama && curl /llm/status` shows unreachable
- **Out of scope:** UI (T4.3).
- **Task complete:** [x]

---

### T4.2 — Model selection: list, pick, persist (US-004-001)
- **User stories covered:**
  - US-004-001 — As a privacy-minded individual, I want to choose which local model the chatbot uses, so that I can match it to my hardware and preferences.
- **Acceptance criteria covered:**
  - AC-004-001-001 (happy_path) — Given I open the settings screen, when I select a model from the list of available local models, then that model is used for all subsequent answers in new and existing chats.
  - AC-004-001-002 (edge_case, backend half) — Given no local models are detected, when I open the settings screen, then I see clear instructions on how to install and start a model before continuing.
  - AC-004-001-003 (unhappy_path, backend half) — Given I select a model that fails to load or respond, when I send a question, then I see an error message identifying the failing model and a prompt to choose a different one.
- **Depends on:** T4.1, T0.4
- **Inputs:** Ollama status endpoint exposes installed models.
- **Outputs:**
  - SQLite migration: `app_settings` (key/value) — or equivalent — holding the selected chat model name. Embedding model stays the configured default (`all-minilm:22m`); changing the embedding model is out of scope.
  - Application use cases: `ListAvailableChatModels` (delegates to LLM status), `SelectChatModel(name)` (persists), `GetSelectedChatModel()` (reads, falls back to a default).
  - API endpoints: `GET /settings/chat-model`, `PUT /settings/chat-model`, `GET /settings/chat-model/available`.
  - Chat endpoint uses the persisted selection on **every** request — both new conversations and continuations of existing ones (AC-004-001-001 explicit "new and existing chats"). Selection is read at request time, not cached at process start.
  - "Fails to load or respond" detection: the Ollama client call is wrapped with a timeout (configurable, sensible default) and explicit handling for Ollama returning a model-not-available error code. Either condition produces a terminal `error` event with code `model_failed` and a payload `hint` containing the failing model name (AC-004-001-003).
  - Empty-list response when Ollama reports zero installed models supports the instructions empty state (AC-004-001-002 backend half).
- **TDD notes:**
  - Integration tests covering: list returns available models; PUT persists; restart preserves; chat uses the chosen model name in the request to the stub LLM client (test for both a new conversation and a continued conversation to cover the "new AND existing chats" wording in AC-004-001-001); stub LLM client raising on load produces the `model_failed` error event with the model name in `hint`.
- **Verification:**
  - [x] Tests green
- **Out of scope:** UI (T4.3, T4.5).
- **Task complete:** [x]

---

### T4.3 — Ollama-unreachable error screen + retry (US-004-002 UI)
- **User stories covered:**
  - US-004-002 — As a privacy-minded individual, I want the app to tell me clearly when my local model is not running, so that I can fix it without confusion.
- **Acceptance criteria covered:**
  - AC-004-002-001 (unhappy_path) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - AC-004-002-002 (happy_path) — Given the local model service was unreachable and I have now started it, when I retry from the error screen, then the connection is re-established and chatting works normally.
  - AC-004-002-003 (edge_case, UI) — Given the local model becomes unreachable mid-conversation, when I send my next message, then I see the same clear error and my conversation history is preserved.
- **Depends on:** T4.1
- **Inputs:** status endpoint, structured chat error events.
- **Outputs:**
  - Global error surface (component in `widgets/`) renders when:
    - The app loads and `/llm/status` reports unreachable.
    - The chat endpoint emits an `ollama_unreachable` error event mid-conversation. The existing conversation history must remain on screen (AC-004-002-003).
  - The surface shows: a clear "Ollama is not reachable" message, the exact command to start Ollama, and a "Retry" button.
  - Clicking Retry re-calls `/llm/status`; on success, dismiss the surface and allow chatting to resume (AC-004-002-002).
- **TDD notes:**
  - Vitest tests: unreachable status at load shows the screen; retry success dismisses it; mid-conversation unreachable event shows the surface without wiping the existing message list.
- **Verification:**
  - [x] `npm test` green
  - [x] Manual: `docker compose stop ollama`, reload UI, see the screen with the start command
  - [x] Manual: restart Ollama, click Retry, screen dismisses
- **Out of scope:** model picker (T4.5).
- **Task complete:** [x]

---

### T4.4 — No-folders empty state + corrupt-folder-config recovery (US-004-003)
- **User stories covered:**
  - US-004-003 — As a privacy-minded individual, I want a clear empty state when no documents folders are configured, so that I know exactly what to do before I can start chatting.
- **Acceptance criteria covered:**
  - AC-004-003-001 (happy_path) — Given I launch the app for the first time with no folders configured, when the chat screen loads, then I see an empty state with a single primary button that opens the "Add folder" dialog.
  - AC-004-003-002 (edge_case) — Given I have removed the last remaining configured folder, when I return to the chat screen, then the same empty state reappears prompting me to add a folder before chatting.
  - AC-004-003-003 (unhappy_path) — Given the stored folder configuration file is corrupted or unreadable, when the app loads, then I see the empty state along with a notice that previous folder settings could not be recovered.
- **Depends on:** T1.2 (folder UI), T1.1 (folder API + `recoveryFailed` signal)
- **Inputs:** working folder list endpoint.
- **Outputs:**
  - Chat page renders an empty-state component when `GET /folders` returns an empty list. The empty state has a single primary CTA that opens the existing add-folder dialog (AC-004-003-001, AC-004-003-002).
  - When `GET /folders` returns `recoveryFailed: true` (signal already wired up in T1.1), the empty state renders together with an additional notice that previous folder settings could not be recovered (AC-004-003-003).
- **TDD notes:**
  - Vitest tests for both empty-state variants.
  - Backend corruption-signal coverage already lives in T1.1's tests; do not duplicate.
- **Verification:**
  - [ ] Tests green
  - [ ] Manual: wipe folders → empty state appears
  - [ ] Manual: corrupt the DB row manually → notice appears
- **Out of scope:** none.
- **Task complete:** [ ]

#### T4.4 — Detailed Plan

**Scope summary**
- UI-only. Backend `GET /folders` already returns `{ folders, recoveryFailed }` (Zod schema `ListFoldersResponseSchema` already in `shared/api/folders.ts`).
- Render an empty state on the **chat page** (not settings — settings already has its own folder UI). Empty state replaces the chat panel area when zero folders. Primary CTA opens the existing `AddFolderDialog` from `@features/add-folder`. `recoveryFailed:true` adds a notice alongside the empty state.
- Re-checks on mount (covers AC-004-003-002: user removes last folder in settings → returns to chat → mount re-fetches → empty state reappears).

**Files to add**
- `frontend/src/widgets/no-folders-empty-state/index.ts`
- `frontend/src/widgets/no-folders-empty-state/ui/NoFoldersEmptyState.tsx`
- `frontend/src/widgets/no-folders-empty-state/ui/__tests__/NoFoldersEmptyState.test.tsx`

**Files to modify**
- `frontend/src/widgets/index.ts` — barrel export new widget.
- `frontend/src/pages/chat/ui/ChatPage.tsx` — fetch folders on mount, render new widget instead of `ChatPanel`/`HistorySidebar` grid when zero folders.
- `frontend/src/pages/chat/__tests__/ChatPage.test.tsx` — add AC tests (3) + mock `listFolders` in existing tests (default mock returning ≥1 folder so prior tests keep rendering chat panel).

**Steps**

- [ ] **Step 1 — Widget skeleton (failing test first).**
  Write `NoFoldersEmptyState.test.tsx` with three tests:
  1. `AC-004-003-001`: renders an `Add folder` primary CTA (`role="button"`, name `/add folder/i`); clicking it invokes `onAddFolder` prop. Assert empty-state body text mentions adding a folder before chatting.
  2. `AC-004-003-003`: when `recoveryFailed` prop is `true`, renders an additional notice (`role="status"` or destructive `Alert` with text matching `/previous folder settings could not be recovered/i`).
  3. When `recoveryFailed` is `false`, that notice is **not** present.

- [ ] **Step 2 — Implement `NoFoldersEmptyState`.**
  Props: `{ recoveryFailed: boolean; onAddFolder: () => void }`.
  Use shadcn primitives already in `@shared/ui`: `Button` for the CTA, `Alert`/`AlertTitle`/`AlertDescription` for the recovery notice. Layout: centred card with a short heading ("No folders configured"), a one-sentence explanation, single primary `Button` that calls `onAddFolder`. Recovery notice (when `recoveryFailed`) rendered above the heading using `<Alert variant="destructive" role="status">` so AC-004-003-003 has an accessible landmark.
  No `useState`, no fetching inside the widget — parent owns data.

- [ ] **Step 3 — Barrel export.**
  Add `export * from "./no-folders-empty-state";` to `widgets/index.ts`.
  Add `index.ts` re-exporting the component.

- [ ] **Step 4 — Page-level test scaffolding.**
  In `ChatPage.test.tsx`:
  - Add a top-level `beforeEach` (or per-test default) that `vi.spyOn(api, "listFolders").mockResolvedValue({ folders: [{ id: "f1", path: "/x", ... }], recoveryFailed: false });` — pick any minimal `Folder` shape matching `@entities/folder` `FolderSchema`. This keeps existing tests rendering the chat panel as before.
  - Confirm existing tests still pass conceptually before writing new ones.

- [ ] **Step 5 — Failing AC tests on the page.**
  Add three tests to `ChatPage.test.tsx`:
  1. `AC-004-003-001`: mock `listFolders` → `{ folders: [], recoveryFailed: false }`. Render. Await empty-state heading. Click the `Add folder` CTA. Assert the existing add-folder dialog opens (look for the dialog's `Folder path` label / `Add folder` dialog title — match the role/name used in `AddFolderDialog`). Assert `ChatPanel`'s question textbox is **not** in the document.
  2. `AC-004-003-002`: simulate the "last folder removed" path by mocking `listFolders` → `{ folders: [], recoveryFailed: false }` on this render (mount = "return to chat screen"). Assert the empty-state CTA is visible and the chat panel is absent. (This is functionally identical to test 1; keep both with distinct names referencing each AC id, per conventions §3.)
  3. `AC-004-003-003`: mock `listFolders` → `{ folders: [], recoveryFailed: true }`. Assert the recovery notice text is present *together with* the empty-state CTA.

- [ ] **Step 6 — Wire `ChatPage`.**
  In `ChatPage.tsx`:
  - Import `listFolders` from `@shared/api` and the new `NoFoldersEmptyState` from `@widgets/no-folders-empty-state`.
  - Add state: `const [folders, setFolders] = useState<Folder[] | null>(null);` and `const [recoveryFailed, setRecoveryFailed] = useState(false);` (null = loading).
  - Add `const [addFolderDialogOpen, setAddFolderDialogOpen] = useState(false);`.
  - New `useEffect` on mount calls `listFolders()` and sets both states. Use the same `cancelled` pattern already used for other effects.
  - Render the empty state when `folders !== null && folders.length === 0`:
    - Keep the Ollama-unreachable overlay and the saving-unavailable banner as-is (above the main grid).
    - Replace the `grid` block with `<NoFoldersEmptyState recoveryFailed={recoveryFailed} onAddFolder={() => setAddFolderDialogOpen(true)} />`.
    - While loading (`folders === null`) render nothing in the grid area (no spinner — keeps scope minimal; matches existing loading patterns elsewhere).
  - Render `<AddFolderDialog open={addFolderDialogOpen} onOpenChange={setAddFolderDialogOpen} onAdded={(f) => { setFolders((prev) => [...(prev ?? []), f]); }} />` at the bottom of the main `<main>` element so it overlays correctly. Adding a folder flips `folders.length > 0` → empty state hides → chat panel restored.

- [ ] **Step 7 — Verify all suites green.**
  Run:
  - `npm test` — full vitest suite (expect new AC tests + widget tests + prior 114 still green).
  - `npm run lint`.
  - `npm run format:check`.
  - `npm run build`.
  If sandbox blocks `npm run build` with the same Vite/esbuild `Access is denied` flagged in prior progress notes, escalate exactly like prior sessions; do not work around.

- [ ] **Step 8 — Manual checks (verification block).**
  - `task up`; wipe folders (DELETE each via UI or fresh SQLite) → chat screen shows empty state with the CTA.
  - Manually corrupt the `folders` table row (e.g. set `path` to `NULL` so the row fails Pydantic validation per T1.1's recovery-failed signal) → reload → empty state + recovery notice visible.
  - Tick the three verification checkboxes in the task header on success.

- [ ] **Step 9 — Progress note.**
  Append a caveman-style session note under `.task/progress/PROGRESS.md` per the template at the top of that file. Flag: existing tests need a default `listFolders` mock (subtle regression trap for next agent).

**Edge cases / things to avoid**
- Do **not** auto-redirect to settings — AC-004-003-001 wants the dialog to open *from* the empty state, not navigation away.
- Do **not** duplicate the recovery-failed banner already rendered in `SettingsPage` — that one stays; this is a separate surface on the chat page.
- Do **not** add a new endpoint or change `listFolders` contract — `recoveryFailed` is already there.
- Do **not** touch `HistorySidebar`. AC text says "the chat screen loads … empty state". Hide both sidebar and panel together by replacing the grid block (matches a "single primary button" reading more cleanly than rendering empty state alongside history).
- Make sure the existing Ollama-unreachable overlay (`m-4 mb-0` block) still renders above the empty state if both fire simultaneously — `ollamaUnreachable` check runs first, empty state nested under the grid replacement.

---

### T4.5 — Model picker in settings (US-004-001 UI)
- **User stories covered:**
  - US-004-001 — As a privacy-minded individual, I want to choose which local model the chatbot uses, so that I can match it to my hardware and preferences.
- **Acceptance criteria covered:**
  - AC-004-001-001 (happy_path, UI) — Given I open the settings screen, when I select a model from the list of available local models, then that model is used for all subsequent answers in new and existing chats.
  - AC-004-001-002 (edge_case, UI) — Given no local models are detected, when I open the settings screen, then I see clear instructions on how to install and start a model before continuing.
  - AC-004-001-003 (unhappy_path, UI) — Given I select a model that fails to load or respond, when I send a question, then I see an error message identifying the failing model and a prompt to choose a different one.
- **Depends on:** T4.2, T1.2
- **Inputs:** settings page from Phase 1, model endpoints from T4.2.
- **Outputs:**
  - Model-picker section in the settings page lists available models. Selecting one calls `PUT /settings/chat-model`. Selection is reflected in future chat responses (AC-004-001-001).
  - When the available list is empty, render instructions on how to install and start a model (AC-004-001-002). Exact wording is implementer's; it must reference the same command shown by the Ollama-unreachable screen for consistency.
  - When a chat returns an error identifying a failing model, the chat-side error surface includes a deep-link / CTA back to the model picker (AC-004-001-003).
- **TDD notes:**
  - Vitest tests for: list renders + selection persists (via mocked API); empty-list renders instructions; failing-model error event renders a link to the picker.
- **Verification:**
  - [ ] `npm test` green
  - [ ] Manual against compose with `phi3:mini` selected vs. a deliberately invalid model name
- **Out of scope:** none.
- **Task complete:** [ ]

---

### T4.6 — E2E golden-path for setup & error states (Playwright)
- **User stories covered:** EPIC-004 as a whole — As a privacy-minded individual, I want to configure and verify the local model connection so that the chatbot can run entirely on my machine.
- **Acceptance criteria covered (integration of):**
  - AC-004-003-001 (happy_path) — Given I launch the app for the first time with no folders configured, when the chat screen loads, then I see an empty state with a single primary button that opens the "Add folder" dialog.
  - AC-004-001-001 (happy_path) — Given I open the settings screen, when I select a model from the list of available local models, then that model is used for all subsequent answers in new and existing chats.
  - AC-004-002-001 (unhappy_path) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - AC-004-002-002 (happy_path) — Given the local model service was unreachable and I have now started it, when I retry from the error screen, then the connection is re-established and chatting works normally.
- **Depends on:** T4.1 – T4.5
- **Inputs:** complete EPIC-004 slice.
- **Outputs:**
  - Playwright spec that:
    - Fresh-launches with no folders → sees the empty state → opens the add-folder dialog from it.
    - Opens settings → picks the available model → returns to chat.
    - Simulates Ollama being unreachable. Supported mechanism: launch the backend with the Ollama base URL pointed at a closed local port (env override). For the "now reachable" half, restart the backend with the URL pointed at the real Ollama service, then click Retry. Avoids any docker-socket access from the test. → asserts the error screen with the start command → after the env switch, clicks Retry → confirms chat resumes.
- **TDD notes:** Spec-first.
- **Verification:**
  - [ ] `npx playwright test` green
- **Out of scope:** edge-case E2E.
- **Task complete:** [ ]

---

## Phase 4 exit criteria

- All EPIC-004 AC covered by tests.
- First-run experience is unambiguous from a clean SQLite + zero folders.
- E2E golden path passes.

---

## Project-level exit criteria

- All four E2E specs (T1.8, T2.7, T3.6, T4.6) pass in sequence against a single `docker compose up`.
- All linters and formatters pass.
- A new user can: clone the repo, `docker compose up`, add a folder, see indexing complete, ask a question, see a streamed answer with citations, start a new chat, browse history, change the model, recover from Ollama being stopped — all without documentation beyond the root README.
