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
  - [ ] `npm test` green
  - [ ] Manual: `docker compose stop ollama`, reload UI, see the screen with the start command
  - [ ] Manual: restart Ollama, click Retry, screen dismisses
- **Out of scope:** model picker (T4.5).
- **Task complete:** [ ]

#### T4.3 — Detailed Plan

Goal: surface an `OllamaUnreachableScreen` widget that renders on app load (status check) and on mid-stream `ollama_unreachable` error, preserves chat history, and dismisses on successful retry. TDD throughout.

##### Step 1 — API client for `/llm/status` (Zod + fetch)
- [ ] Create `frontend/src/shared/api/llmStatus.ts` with:
  - `LlmStatusResponseSchema` = z.object({ reachable: z.boolean(), models: z.array(z.string()), start_command: z.string(), error: z.string().nullable().optional().default(null) }) — must mirror `backend/src/local_rag/api/schemas/llm.py` exactly.
  - `type LlmStatusResponse = z.infer<...>`.
  - `class LlmStatusApiError extends Error { constructor(readonly status: number, readonly detail: string) }`.
  - `async function fetchLlmStatus(): Promise<LlmStatusResponse>` → GET `/api/llm/status`; on `!res.ok` throw `LlmStatusApiError`; parse via schema.
- [ ] Add client + types + schema to `frontend/src/shared/api/index.ts` barrel (mirror style of `chat.ts` / `healthClient.ts` exports).
- [ ] First write `frontend/src/shared/api/__tests__/llmStatusClient.test.ts`:
  - `it("parses reachable status", ...)` — mock `fetch` returning 200 + reachable payload; assert shape.
  - `it("parses unreachable status with start_command + error", ...)`.
  - `it("throws LlmStatusApiError on non-200", ...)`.

##### Step 2 — Widget scaffold `OllamaUnreachableScreen`
- [ ] Create `frontend/src/widgets/ollama-unreachable/ui/OllamaUnreachableScreen.tsx`:
  - Props: `{ startCommand: string; errorDetail?: string | null; onRetry: () => void | Promise<void>; isRetrying: boolean }`.
  - Render: shadcn `Alert` (`variant="destructive"`) with `AlertDescription` containing:
    - Heading text `"Ollama is not reachable"` (use `<h2>` or `AlertTitle` if available — check `shared/ui/alert.tsx`).
    - One-line user instruction.
    - `<pre><code>{startCommand}</code></pre>` block for the exact command.
    - Optional small muted line showing `errorDetail` when present.
    - `<Button onClick={onRetry} disabled={isRetrying}>Retry</Button>` — `aria-label="Retry connection"`.
  - `role="alert"` on root container; `aria-live="assertive"`.
- [ ] `frontend/src/widgets/ollama-unreachable/index.ts` re-exports the component.
- [ ] Add the index to `frontend/src/widgets/index.ts`.
- [ ] Vitest `frontend/src/widgets/ollama-unreachable/ui/__tests__/OllamaUnreachableScreen.test.tsx`:
  - `it("AC-004-002-001: shows message, start command, and Retry", ...)` — render with startCommand="ollama serve"; assert text + button + command code rendered.
  - `it("invokes onRetry when Retry clicked", ...)` — spy `onRetry`; `userEvent.click`.
  - `it("disables Retry while isRetrying", ...)`.

##### Step 3 — Page-level wiring (host the widget)
Host in `ChatPage` so the chat layout (including history sidebar) remains and conversation state is preserved (AC-004-002-003). Decision: render the screen as an overlay above the chat panel; do NOT unmount `ChatPanel` (history must remain).

- [ ] Add state to `frontend/src/pages/chat/ui/ChatPage.tsx`:
  - `const [ollamaUnreachable, setOllamaUnreachable] = useState<{ startCommand: string; error: string | null } | null>(null);`
  - `const [retryingOllama, setRetryingOllama] = useState(false);`
- [ ] On mount, in a new `useEffect`, call `fetchLlmStatus()`:
  - On `reachable === false` → `setOllamaUnreachable({ startCommand, error })`.
  - On reachable or thrown error: leave null. (Network error opening the app is out of scope — `/llm/status` itself only fails on backend down; not in this AC.)
- [ ] Bridge mid-stream errors via `chatSession`. Two options — pick (A):
  - (A) Pass an `onOllamaUnreachable` callback into `useChatSession()` so the reducer surfaces it. Implementation: extend `useChatSession` hook signature with an optional `{ onOllamaUnreachable?: (hint: string) => void }` config object. In the `onEvent` handler for `error` events, before reducer dispatch, branch: if `event.payload.code === "ollama_unreachable"`, call `onOllamaUnreachable(event.payload.hint ?? "ollama serve")`.
  - Why callback over reducer field: keeps `chatSession` UI-agnostic; page owns the surface state.
- [ ] In `ChatPage`, pass `{ onOllamaUnreachable: (cmd) => setOllamaUnreachable({ startCommand: cmd, error: null }) }` to `useChatSession`.
- [ ] Render in `ChatPage`: when `ollamaUnreachable` is non-null, render `<OllamaUnreachableScreen ... />` ABOVE the existing grid (or as a fixed overlay) — `ChatPanel` and `HistorySidebar` MUST still mount, so existing `messages` state remains intact.
- [ ] Retry handler:
  ```ts
  async function handleRetry() {
    setRetryingOllama(true);
    try {
      const status = await fetchLlmStatus();
      if (status.reachable) setOllamaUnreachable(null);
      else setOllamaUnreachable({ startCommand: status.start_command, error: status.error ?? null });
    } catch {
      // keep surface visible
    } finally {
      setRetryingOllama(false);
    }
  }
  ```

##### Step 4 — Vitest coverage for ChatPage integration
- [ ] Extend `frontend/src/pages/chat/__tests__/ChatPage.test.tsx`:
  - `it("AC-004-002-001: shows Ollama-down screen when /llm/status reports unreachable on load", ...)` — mock `fetchLlmStatus` (vi.mock the `@shared/api` module or use `msw`-style fetch stub matching existing test style — check the existing test to mirror its mocking approach). Assert screen text + start command present.
  - `it("AC-004-002-002: clicking Retry, when /llm/status now reachable, dismisses the screen", ...)` — first call unreachable, second call reachable; click `Retry`; assert screen unmounts.
  - `it("AC-004-002-003: mid-stream ollama_unreachable error shows screen without clearing message history", ...)` — seed conversation with an existing user+assistant pair, simulate sending a message, drive `sendChatMessage` mock to emit an `error` event with `code: "ollama_unreachable"`, assert (a) screen shown, (b) prior `Messages` region still contains the pre-existing messages.
- [ ] Also extend `frontend/src/features/send-message/__tests__/chatSession.test.tsx`:
  - `it("invokes onOllamaUnreachable callback on error event with code ollama_unreachable", ...)`.
  - `it("preserves prior message history when ollama_unreachable error occurs", ...)` (reducer-level: load conversation, submit, dispatch error event, assert prior user message still present; the streaming assistant transitions to `error` per existing behaviour).

##### Step 5 — Mid-stream history preservation check
- [ ] Confirm `chatSessionReducer` already retains the existing `messages` array on `error` events (line 137-146 of `chatSession.ts`). It does — only the streaming assistant flips to `error`. No reducer change needed; just verify with the new test.

##### Step 6 — Lint + format + tests
- [ ] `npm test` — all green (new + existing).
- [ ] `npm run lint` — clean.
- [ ] `npm run format:check` — clean.
- [ ] `npm run build` — succeeds.

##### Step 7 — Manual verification (record outcomes; do not commit until user grants permission)
- [ ] `task up`, open UI → chat loads normally.
- [ ] `docker compose -f docker/docker-compose.yml stop ollama`, reload UI → see Ollama-unreachable screen with `ollama serve` start command.
- [ ] Restart Ollama (`docker compose -f docker/docker-compose.yml start ollama`), click `Retry` → screen dismisses; sending a question works.
- [ ] (AC-004-002-003) With a chat in progress: stop ollama mid-conversation, send another message → screen appears, prior messages still visible.
- [ ] Tick all three verification boxes in T4.3 once these pass.

##### Notes for the implementer
- Do NOT touch the model-picker (T4.5) — `model_failed` event handling and CTA back to picker is explicitly out of scope.
- The widget is in `widgets/` per the task spec ("Global error surface (component in `widgets/`)") — do not place in `features/` or `shared/`.
- Reuse existing shadcn `Alert` + `Button` (already in `shared/ui`); do NOT add new shadcn components.
- Mirror the mocking style already used in `ChatPage.test.tsx` — read it before writing new tests to keep conventions aligned.
- Append a session note to `PROGRESS.md` in caveman after completion.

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
