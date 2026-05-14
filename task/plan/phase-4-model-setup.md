# Phase 4 — Local Model Setup & Empty States (EPIC-004)

**Goal:** Make Ollama failure modes legible, let the user choose which local model to use, and ensure the first-run / no-folders experience is unambiguous.

**Phase entry:** Phases 0–3 complete. The app uses a hardcoded `phi3:mini` / `all-minilm:22m` until this phase.

**Phase exit:** Users can pick from available local models, receive clear errors when Ollama is unreachable, and see the right empty state when no folders are configured. Phase ends with a Playwright golden-path test.

---

### T4.1 — Ollama reachability & health endpoint (US-004-002)
- **User stories covered:** US-004-002
- **Acceptance criteria covered:** AC-004-002-001 (backend half), AC-004-002-002, AC-004-002-003 (backend half)
- **Depends on:** T0.4
- **Inputs:** Ollama service running in compose.
- **Outputs:**
  - Application port `LlmRuntimeStatus` + infra adapter that pings Ollama and returns a structured status: `reachable | unreachable`, optional error detail, and (when reachable) the list of installed models.
  - `GET /llm/status` endpoint exposing the status. Includes a `retry` semantic (i.e. each call re-checks; no stale cache that would prevent recovery).
  - Chat endpoint behaviour change: before starting generation, check reachability. If unreachable, emit an `error` event with code `ollama_unreachable` and the recommended start command. Mid-generation loss already covered by Phase 2's mid-stream error path (AC-002-002-003) — verify the error payload here also carries enough info for the UI to show the same "Ollama not reachable" screen (AC-004-002-003).
- **TDD notes:**
  - Integration tests with a stub Ollama client: reachable → status ok; unreachable → status error with command hint; chat against unreachable backend yields the new error event.
- **Verification:** Tests green; `docker compose stop ollama && curl /llm/status` shows unreachable.
- **Out of scope:** UI (T4.3).

---

### T4.2 — Model selection: list, pick, persist (US-004-001)
- **User stories covered:** US-004-001
- **Acceptance criteria covered:** AC-004-001-001, AC-004-001-002 (backend half), AC-004-001-003 (backend half)
- **Depends on:** T4.1, T0.5
- **Inputs:** Ollama status endpoint exposes installed models.
- **Outputs:**
  - SQLite migration: `app_settings` (key/value) — or equivalent — capable of holding the selected chat model name. Embedding model stays the configured default (`all-minilm:22m`); changing the embedding model is out of scope.
  - Application use cases: `ListAvailableChatModels` (delegates to LLM status), `SelectChatModel(name)` (persists), `GetSelectedChatModel()` (reads, falls back to a default).
  - API endpoints: `GET /settings/chat-model`, `PUT /settings/chat-model`, `GET /settings/chat-model/available`.
  - Chat endpoint uses the persisted selection on **every** request — both new conversations and continuations of existing ones (AC-004-001-001 explicit "new and existing chats"). The selection is read at request time, not cached at process start.
  - "Fails to load or respond" detection: the Ollama client call is wrapped with a timeout (configurable, sensible default) and explicit handling for Ollama returning a model-not-available error code. Either condition produces a terminal `error` event with code `model_failed` and a payload `hint` containing the failing model name (AC-004-001-003).
  - Empty-list response when Ollama reports zero installed models supports the instructions empty state (AC-004-001-002 backend half).
- **TDD notes:**
  - Integration tests covering: list returns available models; PUT persists; restart preserves; chat uses the chosen model name in the request to the stub LLM client (test for both a new conversation and a continued conversation to cover the "new AND existing chats" wording in AC-004-001-001); stub LLM client raising on load produces the `model_failed` error event with the model name in `hint`.
- **Verification:** Tests green.
- **Out of scope:** UI (T4.3, T4.5).

---

### T4.3 — Ollama-unreachable error screen + retry (US-004-002 UI)
- **User stories covered:** US-004-002
- **Acceptance criteria covered:** AC-004-002-001, AC-004-002-002, AC-004-002-003 (UI)
- **Depends on:** T4.1
- **Inputs:** status endpoint, structured chat error events.
- **Outputs:**
  - Global error surface (component in `widgets/`) that renders when:
    - The app loads and `/llm/status` reports unreachable.
    - The chat endpoint emits an `ollama_unreachable` error event mid-conversation. In this case, the existing conversation history must be preserved on screen (AC-004-002-003).
  - The surface shows: a clear "Ollama is not reachable" message, the exact command to start Ollama, and a "Retry" button.
  - Clicking Retry re-calls `/llm/status`; on success, dismiss the surface and allow chatting to resume (AC-004-002-002).
- **TDD notes:**
  - Vitest tests: unreachable status at load shows the screen; retry success dismisses it; mid-conversation unreachable event shows the surface without wiping the existing message list.
- **Verification:** `npm test` green; manual: `docker compose stop ollama`, reload UI, see the screen with the start command, restart Ollama, click Retry, screen dismisses.
- **Out of scope:** model picker (T4.5).

---

### T4.4 — No-folders empty state + corrupt-folder-config recovery (US-004-003)
- **User stories covered:** US-004-003
- **Acceptance criteria covered:** AC-004-003-001, AC-004-003-002, AC-004-003-003
- **Depends on:** T1.2 (folder UI), T1.1 (folder API + `recoveryFailed` signal)
- **Inputs:** working folder list endpoint.
- **Outputs:**
  - Chat page renders an empty-state component when `GET /folders` returns an empty list. The empty state has a single primary CTA that opens the existing add-folder dialog (AC-004-003-001, AC-004-003-002).
  - When `GET /folders` returns `recoveryFailed: true` (signal already wired up in T1.1), the empty state is rendered together with an additional notice that previous folder settings could not be recovered (AC-004-003-003).
- **TDD notes:**
  - Vitest tests for both empty-state variants.
  - (Backend corruption-signal coverage already lives in T1.1's tests; do not duplicate.)
- **Verification:** Tests green; manual: wipe folders → empty state appears; corrupt the DB row manually → notice appears.
- **Out of scope:** none.

---

### T4.5 — Model picker in settings (US-004-001 UI)
- **User stories covered:** US-004-001
- **Acceptance criteria covered:** AC-004-001-001 (UI), AC-004-001-002 (UI), AC-004-001-003 (UI)
- **Depends on:** T4.2, T1.2
- **Inputs:** settings page from Phase 1, model endpoints from T4.2.
- **Outputs:**
  - Model-picker section in the settings page listing available models. Selecting one calls `PUT /settings/chat-model`. Selection is reflected in future chat responses (AC-004-001-001).
  - When the available list is empty, render instructions on how to install and start a model (AC-004-001-002). The exact wording is the implementer's; it must reference the same command shown by the Ollama-unreachable screen for consistency.
  - When a chat returns an error identifying a failing model, the chat-side error surface includes a deep-link / CTA back to the model picker (AC-004-001-003).
- **TDD notes:**
  - Vitest tests for: list renders + selection persists (via mocked API); empty-list renders instructions; failing-model error event renders a link to the picker.
- **Verification:** `npm test` green; manual against compose with `phi3:mini` selected vs. a deliberately invalid model name.
- **Out of scope:** none.

---

### T4.6 — E2E golden-path for setup & error states (Playwright)
- **User stories covered:** EPIC-004 as a whole
- **Acceptance criteria covered:** integration of AC-004-003-001, AC-004-001-001, AC-004-002-001/002
- **Depends on:** T4.1 – T4.5
- **Inputs:** complete EPIC-004 slice.
- **Outputs:**
  - Playwright spec that:
    - Fresh-launches with no folders → sees the empty state → opens the add-folder dialog from it.
    - Opens settings → picks the available model → returns to chat.
    - Simulates Ollama being unreachable. The supported mechanism is: launch the backend with the Ollama base URL pointed at a closed local port (env override). For the "now reachable" half, restart the backend with the URL pointed at the real Ollama service, then click Retry. (This avoids any docker-socket access from the test.) → asserts the error screen with the start command → after the env switch, clicks Retry → confirms chat resumes.
- **TDD notes:** Spec-first.
- **Verification:** `npx playwright test` green.
- **Out of scope:** edge-case E2E.

---

## Phase 4 exit criteria

- All EPIC-004 acceptance criteria covered by tests.
- The first-run experience is unambiguous from a clean SQLite + zero folders.
- E2E golden path passes.

---

## Project-level exit criteria

- All four E2E specs (T1.7, T2.7, T3.6, T4.6) pass in sequence against a single `docker compose up`.
- All linters and formatters pass.
- A new user can: clone the repo, `docker compose up`, add a folder, see indexing complete, ask a question, see a streamed answer with citations, start a new chat, browse history, change the model, and recover from Ollama being stopped — all without any documentation beyond the root README.
