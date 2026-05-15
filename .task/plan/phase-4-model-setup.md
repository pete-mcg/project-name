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
- [x] Tests green
- [x] Manual: wipe folders → empty state appears
- [x] Manual: corrupt the DB row manually → notice appears
- **Out of scope:** none.
- **Task complete:** [x]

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
  - [x] `npm test` green
  - [x] Manual against compose with `phi3:mini` selected vs. a deliberately invalid model name
- **Out of scope:** none.
- **Task complete:** [x]

#### T4.5 — Detailed Plan

Sequential, TDD-first. Frontend only — backend `/settings/chat-model*` endpoints already shipped by T4.2; `model_failed` SSE error event already emitted by chat endpoint (carries `hint=<failing model name>`).

**Scope decisions (made up front):**
- Picker UI: native `<select>` + shadcn `<Label>` (no new shadcn component dep — YAGNI, matches `AddFolderDialog`/folder forms pattern).
- Deep-link mechanism: a `<Button>` whose `onClick` calls `window.history.pushState(null, "", "/settings")` then `window.dispatchEvent(new PopStateEvent("popstate"))`. `App.tsx` already listens for `popstate` and re-renders the right view. The settings page anchors the picker with `id="chat-model-picker"` and, on mount with `location.hash === "#chat-model-picker"`, calls `scrollIntoView`.
- `model_failed` surfacing: the SSE `error` event already lands in the streaming assistant bubble via `chatSessionReducer` (status → `error`, `error` → payload `message`). Extend the `ChatMessage` entity with two optional fields: `errorCode?: string` and `errorHint?: string | null`. Reducer copies `payload.code` / `payload.hint` for any `error` event. `MessageBubble` renders the existing destructive `Alert` and, when `errorCode === "model_failed"`, appends a CTA button "Choose a different model" that performs the deep-link navigation above. AC-004-001-003 wording "identifying the failing model" is satisfied by the backend message string (already contains the model name) plus the CTA label.
- Empty-list copy: must reference the same start command as the Ollama-unreachable screen. Re-use `LlmStatusResponseSchema.start_command`. We can read it from the same `GET /settings/chat-model/available` response — already returns `start_command` — so no extra request.

##### Step 1 — API client + Zod schemas (`shared/api`)
1. Create `frontend/src/shared/api/chatModel.ts`:
   - Zod schemas mirroring `backend/.../api/schemas/settings.py`:
     ```ts
     export const ChatModelResponseSchema = z.object({ name: z.string() });
     export const ChatModelUpdateRequestSchema = z.object({ name: z.string() });
     export const AvailableChatModelsResponseSchema = z.object({
       reachable: z.boolean(),
       models: z.array(z.string()),
       start_command: z.string(),
     });
     ```
   - Exported `type ChatModelResponse`, `type AvailableChatModelsResponse`.
   - `class ChatModelApiError extends Error` with `status: number`, `code?: string`, `detail: string` (mirror `LlmStatusApiError` shape; pull `code` out of `{detail:{code,message}}` when present so the picker can branch on `invalid_model_name`).
   - Functions:
     - `getChatModel(): Promise<ChatModelResponse>` — `GET /api/settings/chat-model`.
     - `updateChatModel(name: string): Promise<ChatModelResponse>` — `PUT /api/settings/chat-model` with JSON `{ name }`, headers `Content-Type: application/json`.
     - `getAvailableChatModels(): Promise<AvailableChatModelsResponse>` — `GET /api/settings/chat-model/available`.
   - All non-2xx → throw `ChatModelApiError`; all 2xx → `.parse()` through the relevant schema.
2. Add exports to `frontend/src/shared/api/index.ts` barrel (functions, schemas, types, `ChatModelApiError`).
3. **Tests first** — `frontend/src/shared/api/__tests__/chatModel.test.ts`:
   - GET returns parsed object on 200.
   - PUT returns parsed object on 200, body posted correctly.
   - PUT 400 with `{detail:{code:"invalid_model_name",message:"..."}}` → throws `ChatModelApiError` with `code === "invalid_model_name"`.
   - GET `/available` on 200 returns `{reachable, models[], start_command}`.
   - GET `/available` on 200 with `reachable:false, models:[]` parses fine.
   - Zod failure on bad shape → throws (sanity).
   Use `vi.spyOn(globalThis, "fetch")` to stub.

##### Step 2 — Message entity extension
1. Edit `frontend/src/entities/message/model/message.ts` to add `errorCode?: string` and `errorHint?: string | null`.
2. Edit `frontend/src/features/send-message/model/chatSession.ts`:
   - In the `event.type === "error"` branch of `chatSessionReducer`, also set `errorCode: event.payload.code` and `errorHint: event.payload.hint ?? null` on the assistant message that transitions to `error`.
3. **Tests first** — extend `frontend/src/features/send-message/__tests__/chatSession.test.tsx`:
   - New test: `model_failed` error event lands on assistant message with `status === "error"`, `errorCode === "model_failed"`, `errorHint === "phi3:mini"`.
   - Existing `llm_stream_lost` test: assert `errorCode === "llm_stream_lost"`, `errorHint === null` (regression).

##### Step 3 — `MessageBubble` CTA
1. Edit `frontend/src/widgets/chat-panel/ui/ChatPanel.tsx` `MessageBubble`:
   - Below the existing `<Alert variant="destructive">` for `status === "error"`, when `message.errorCode === "model_failed"` render a `<Button type="button" variant="outline" size="sm" onClick={navigateToPicker}>Choose a different model</Button>` with `aria-label="Choose a different model"`.
   - `navigateToPicker` helper (file-local): `window.history.pushState(null, "", "/settings#chat-model-picker"); window.dispatchEvent(new PopStateEvent("popstate"));`.
2. **Tests first** — `frontend/src/widgets/chat-panel/ui/ChatPanel.test.tsx` (or a new colocated test):
   - AC-004-001-003: assistant message with `status:"error"`, `errorCode:"model_failed"`, `error:"Model 'phi3:mini' is not available."`, renders the CTA and a click triggers `pushState` (spy on `window.history.pushState`) and dispatches `popstate`.
   - Existing `llm_stream_lost` rendering: no CTA shown.

##### Step 4 — `select-chat-model` feature
1. Create `frontend/src/features/select-chat-model/`:
   - `model/useChatModel.ts` — hook returning `{ state, refresh, select }` where `state` is a discriminated union:
     ```ts
     type State =
       | { status: "loading" }
       | { status: "ready"; available: string[]; selected: string; startCommand: string }
       | { status: "no-models"; startCommand: string }
       | { status: "unreachable"; startCommand: string }
       | { status: "error"; message: string };
     ```
     Logic: on mount, `Promise.all([getAvailableChatModels(), getChatModel()])`. If available is 401/500 etc → `error`. Else if `!reachable` → `unreachable`. Else if `models.length === 0` → `no-models`. Else → `ready`. `select(name)` calls `updateChatModel(name)`, on success sets `selected` to the response `name`; on `ChatModelApiError` returns the error so the UI can show it without crashing the hook.
   - `ui/ChatModelPicker.tsx` — pure presentational component receiving `state`, `onSelect`, `selectError`. Renders:
     - Heading `<h2>Chat model</h2>`.
     - `status === "loading"` → small "Loading…" text.
     - `status === "ready"` → `<Label htmlFor="chat-model-select">Chat model</Label>` + native `<select id="chat-model-select" aria-label="Chat model" value={state.selected} onChange={(e) => onSelect(e.target.value)}>` with one `<option>` per model. Shows `selectError` in a destructive `<Alert role="alert">` below when set.
     - `status === "no-models"` or `"unreachable"` → instructions block: "No local models detected." + "Start your local model service and pull a model. Run:" + `<pre><code>{state.startCommand}</code></pre>` + line "Then install a model, e.g. `ollama pull phi3:mini`, and refresh this page." A `<Button>Refresh</Button>` calls `refresh()`.
     - `status === "error"` → destructive `<Alert role="alert">` with message + Retry button.
   - `index.ts` barrel: `export { ChatModelPicker } from "./ui/ChatModelPicker";` `export { useChatModel } from "./model/useChatModel";`
2. **Tests first** — `frontend/src/features/select-chat-model/__tests__/ChatModelPicker.test.tsx`:
   - AC-004-001-001: renders options for `["phi3:mini","llama3:8b"]` w/ `selected="phi3:mini"`; changing the select calls `onSelect("llama3:8b")`.
   - AC-004-001-002: `status: "no-models"` renders the install instructions and the `ollama serve` command (verifies the SAME command surfaces here as on the Ollama-down screen).
   - `status: "unreachable"` renders the same instructions block (re-use copy).
   - `selectError` is rendered inside a `role="alert"`.
3. **Tests first** — `frontend/src/features/select-chat-model/__tests__/useChatModel.test.tsx`:
   - On mount, `getAvailableChatModels` + `getChatModel` resolve → state becomes `ready` with correct `selected` and `available`.
   - Available returns `reachable: false` → `unreachable`.
   - Available returns `models: []` → `no-models`.
   - `select("llama3:8b")` calls `updateChatModel`; on success `selected` updates.
   - `select("bad")` rejecting with `ChatModelApiError("invalid_model_name", "Model name cannot be empty.")` keeps `selected` unchanged and surfaces the error (returned value or hook field).

##### Step 5 — Mount picker on Settings page
1. Edit `frontend/src/pages/settings/ui/SettingsPage.tsx`:
   - Import `useChatModel`, `ChatModelPicker`.
   - Add a `<section id="chat-model-picker" className="flex flex-col gap-3">` between the indexing section and `AddFolderDialog`.
   - Inside the section: instantiate `useChatModel`, render `<ChatModelPicker state={state} onSelect={(name) => void select(name).then(setSelectError)} selectError={selectError} />`.
   - On mount, if `window.location.hash === "#chat-model-picker"`, call `document.getElementById("chat-model-picker")?.scrollIntoView()` once `state.status === "ready"` (so it doesn't scroll into a "loading" placeholder).
2. **Tests first** — extend `frontend/src/pages/settings/__tests__/SettingsPage.test.tsx`:
   - AC-004-001-001 (UI half): mock `getAvailableChatModels` (returns 2 models) + `getChatModel` (returns "phi3:mini"); render; select changes; `updateChatModel("llama3:8b")` is called once. After resolve, `getChatModel` mock for the second render returns "llama3:8b". The select reflects "llama3:8b".
   - AC-004-001-002 (UI half): `getAvailableChatModels` returns `models: []`; renders instructions w/ `ollama serve` and a "Refresh" button.
   - Defensive: existing folder-list tests must still pass — add `getAvailableChatModels` + `getChatModel` to the default `beforeEach` mocks so they don't reject in unrelated tests.

##### Step 6 — Run gates
1. `npm test` — full Vitest suite green; assert the new AC tests are listed.
2. `npm run lint`.
3. `npm run format:check`.
4. `npm run build` (escalate sandbox if Vite/esbuild `Access is denied`, per prior session note).
5. Manual against compose:
   - `task up` (rebuild frontend container if a cached bundle is served — see T4.3 handover).
   - Hit `/settings`, confirm picker lists `phi3:mini` + `all-minilm:22m` (or whatever Ollama reports), select `phi3:mini`, refresh page, selection persists.
   - Manually `PUT /api/settings/chat-model` body `{"name":"no-such-model"}` via `curl`, then ask a question in the UI → assistant bubble shows `model_failed` error + "Choose a different model" CTA → click navigates to `/settings#chat-model-picker` and scrolls the picker into view. Reset to `phi3:mini`.
   - `docker compose stop ollama` → reload `/settings`, picker shows the install instructions w/ `ollama serve` command.

##### Step 7 — Plan bookkeeping
1. Tick all four `Verification` boxes.
2. Tick `Task complete: [x]`.
3. Append a caveman PROGRESS note for session ~33 with key decisions: ChatMessage entity extended w/ `errorCode`/`errorHint`; CTA uses `pushState` + manual `popstate` dispatch (no router lib); native `<select>` (not shadcn) — keep YAGNI; instructions empty state pulls `start_command` from `/available` to avoid a second `/llm/status` round-trip.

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
