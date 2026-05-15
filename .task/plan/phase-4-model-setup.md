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
  - [ ] Tests green
  - [ ] `docker compose stop ollama && curl /llm/status` shows unreachable
- **Out of scope:** UI (T4.3).
- **Task complete:** [ ]

#### T4.1 — Detailed Plan

Follow TDD per `.task/plan/00-conventions.md` §3. Clean-Architecture layering per §4. Conventional Commit per §10. SSE codes per §8 (use existing `ollama_unreachable`; do not invent new codes).

Step 0 — Read deps
- [ ] Re-read T4.1 spec, `.task/plan/00-conventions.md` §3a/§4/§8, and T2.x chat plumbing: `backend/src/local_rag/api/chat.py`, `backend/src/local_rag/application/use_cases/answer_question.py`, `backend/src/local_rag/infrastructure/llm/ollama_chat_model.py`, `backend/src/local_rag/api/deps.py`, `backend/src/local_rag/main.py`, `backend/src/local_rag/infrastructure/config.py`.

Step 1 — Domain/application port (failing test first)
- [ ] Write `backend/tests/unit/application/test_llm_runtime_status.py` asserting an `LlmRuntimeStatus` value object with fields `reachable: bool`, `models: tuple[str, ...]`, `error_detail: str | None`, `start_command: str`. Frozen dataclass. Defaults: empty `models`, `error_detail=None` on reachable; `models=()`, `error_detail` populated on unreachable.
- [ ] Add `backend/src/local_rag/application/ports/llm_runtime_status.py` containing the frozen dataclass `LlmRuntimeStatus` and `class LlmRuntimeStatusPort(Protocol)` with `def check(self) -> LlmRuntimeStatus: ...`. No I/O, no framework imports.

Step 2 — Infra adapter (Ollama probe) — TDD
- [ ] Add `backend/tests/unit/infrastructure/llm/__init__.py` (if missing) and `backend/tests/unit/infrastructure/llm/test_ollama_runtime_status_probe.py`. Tests use `httpx.MockTransport`:
  - reachable → 200 JSON `{"models":[{"name":"phi3:mini"},{"name":"all-minilm:22m"}]}` → returns `LlmRuntimeStatus(reachable=True, models=("phi3:mini","all-minilm:22m"), error_detail=None, start_command="ollama serve")`.
  - non-200 → `reachable=False`, `error_detail` includes status code.
  - `httpx.ConnectError` → `reachable=False`, `error_detail` non-empty.
  - malformed JSON / missing `models` → `reachable=False`, `error_detail` mentions parse failure.
  - Each call hits transport again (no internal cache).
- [ ] Add `backend/src/local_rag/infrastructure/llm/ollama_runtime_status_probe.py`:
  - `class OllamaRuntimeStatusProbe` with `__init__(self, *, base_url: str, start_command: str, timeout_s: float = 5.0, client: httpx.Client | None = None)`.
  - `check()` GETs `{base_url}/api/tags`, catches `httpx.HTTPError`, validates JSON shape, returns `LlmRuntimeStatus`. No state retained.

Step 3 — Settings extension
- [ ] Edit `backend/src/local_rag/infrastructure/config.py`: add `ollama_start_command: str = "ollama serve"` to `Settings`. Why-comment: shown to user in `ollama_unreachable` hint.

Step 4 — Wiring
- [ ] Edit `backend/src/local_rag/main.py`:
  - In `create_app(...)` accept a new optional `llm_runtime_status_probe_override` kwarg.
  - In `lifespan`, build `app.state.llm_runtime_status_probe = llm_runtime_status_probe_override or OllamaRuntimeStatusProbe(base_url=settings.ollama_base_url, start_command=settings.ollama_start_command)`.
- [ ] Edit `backend/src/local_rag/api/deps.py`: add `def get_llm_runtime_status_probe(request: Request) -> LlmRuntimeStatusPort: return request.app.state.llm_runtime_status_probe`.

Step 5 — `GET /llm/status` API (failing test first)
- [ ] Add `backend/tests/integration/test_llm_status_api.py` using `LifespanManager` + `AsyncClient` (mirror `test_chat_api.py` setup) with a stub probe injected via `llm_runtime_status_probe_override`:
  - reachable → response `{"reachable": true, "models": ["phi3:mini"], "start_command": "ollama serve"}`, `error` omitted/null.
  - unreachable → response `{"reachable": false, "models": [], "start_command": "ollama serve", "error": "..."}`.
  - Two sequential GETs both invoke `probe.check()` (proves no stale cache).
- [ ] Add `backend/src/local_rag/api/schemas/llm.py`: `class LlmStatusResponse(BaseModel)` with `reachable: bool`, `models: list[str]`, `start_command: str`, `error: str | None = None`.
- [ ] Add `backend/src/local_rag/api/llm.py`: `router = APIRouter(prefix="/llm", tags=["llm"])`. `@router.get("/status", response_model=LlmStatusResponse)` reads probe via `Depends(get_llm_runtime_status_probe)`, calls `check()`, maps to response.
- [ ] Register router in `create_app`: `app.include_router(llm_router)` after `chat_router`.

Step 6 — Chat endpoint pre-check (failing test first)
- [ ] In `backend/tests/integration/test_chat_api.py`, add tests:
  - `test_AC_004_002_001_pre_request_ollama_unreachable_emits_error_event`: probe override returns unreachable. POST `/chat/messages` returns 200 SSE stream containing a single `error` event with `code=ollama_unreachable`, `message` mentioning "not reachable", `recoverable=True`, `hint` equal to the configured start command. No `token` event emitted. No user message persisted (assert conversation list unchanged — or assert persistence factory not invoked by spying via override).
  - `test_AC_004_002_003_mid_stream_loss_when_probe_unreachable_emits_ollama_unreachable`: chat model raises `ChatModelError` mid-stream; probe (re-checked at error-handling time) returns unreachable. Stream emits at least one `token`, then `error` with `code=ollama_unreachable` and `hint=start_command`. Assistant partial saved with status `errored`.
  - `test_AC_004_002_003_mid_stream_loss_when_probe_reachable_keeps_llm_stream_lost`: same flow but probe returns reachable → keep existing `llm_stream_lost` behaviour (regression guard for §8 protocol).
- [ ] Edit `backend/src/local_rag/api/chat.py`:
  - Add `LlmRuntimeStatusProbeDep = Annotated[LlmRuntimeStatusPort, Depends(get_llm_runtime_status_probe)]`.
  - In `create_chat_message`, after the `empty_input` and `indexing_in_progress` checks, call `status = probe.check()`. If `not status.reachable`, return a `StreamingResponse` whose body yields a single SSE `error` event: `ChatErrorEventPayload(code="ollama_unreachable", message="Ollama is not reachable.", recoverable=True, hint=status.start_command)`. Do NOT call `persistence_factory` or `registry.register` in that branch.
  - Pass the probe into `_stream_chat` (new kwarg `runtime_status_probe`). In the `except ChatModelError:` branch, re-check via `probe.check()` (after cancellation handling). If unreachable, emit `error` with `code=ollama_unreachable`, `recoverable=True`, `hint=status.start_command`; else keep the existing `llm_stream_lost` payload. Persist partial as today.

Step 7 — Chat schema field
- [ ] No schema change needed (`ChatErrorEventPayload.hint` already exists). Verify in `backend/src/local_rag/api/schemas/chat.py`.

Step 8 — Run suite & lint
- [ ] `uv run pytest backend/tests`
- [ ] `uv run ruff check backend/src backend/tests`
- [ ] `uv run ruff format --check backend/src backend/tests`

Step 9 — Manual verification (Verification block)
- [ ] `task compose-smoke` still green.
- [ ] `docker compose -f docker/docker-compose.yml stop ollama` then `curl http://localhost:5173/api/llm/status` → `reachable:false`, non-empty `error`, `start_command` populated.
- [ ] Restart Ollama, repeat curl → `reachable:true`, `models` non-empty.

Step 10 — Tick boxes & PROGRESS
- [ ] Tick all `[ ]` checkboxes inside this detailed plan and the two task Verification boxes once green.
- [ ] Tick `**Task complete:** [x]`.
- [ ] Append a caveman PROGRESS entry in `.task/progress/PROGRESS.md` per template — record: new port + probe + endpoint, chat pre-check, mid-stream re-probe split between `ollama_unreachable` vs `llm_stream_lost`, settings field added.

Out-of-scope reminders
- No UI work (T4.3).
- No model-selection endpoints (T4.2 owns `/settings/chat-model`).
- Do not add a separate retry endpoint — `GET /llm/status` re-checks each call and serves as the retry primitive.
- Do not cache the probe result.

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
  - [ ] Tests green
- **Out of scope:** UI (T4.3, T4.5).
- **Task complete:** [ ]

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
