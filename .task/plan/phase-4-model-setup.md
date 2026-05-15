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
  - [ ] Tests green
- **Out of scope:** UI (T4.3, T4.5).
- **Task complete:** [ ]

#### T4.2 — Detailed Plan

> Reminder: full TDD. Red → minimum green → refactor. Reference AC ids in test names.

##### Step 1 — Persistence layer (key/value `app_settings`)
- [ ] Add migration `backend/src/local_rag/infrastructure/db/migrations/0005_create_app_settings.sql`:
  ```sql
  CREATE TABLE app_settings (
      key TEXT PRIMARY KEY NOT NULL,
      value TEXT NOT NULL
  );
  ```
- [ ] Write integration test `backend/tests/integration/test_sqlite_app_settings_repository.py` covering: `get` missing key returns `None`; `set` then `get` returns value; `set` on existing key upserts (replace). Use a temp SQLite + `run_migrations` (mirror `test_sqlite_folder_repository.py`).
- [ ] Add port `backend/src/local_rag/application/ports/app_settings_repository.py`:
  ```python
  class AppSettingsRepositoryPort(Protocol):
      def get(self, *, key: str) -> str | None: ...
      def set(self, *, key: str, value: str) -> None: ...
  ```
- [ ] Add adapter `backend/src/local_rag/infrastructure/repositories/sqlite_app_settings_repository.py` (uses `INSERT ... ON CONFLICT(key) DO UPDATE`). Mirror connect-factory pattern used by `SqliteFolderRepository`.

##### Step 2 — Use cases
- [ ] Add `backend/src/local_rag/application/use_cases/get_selected_chat_model.py`:
  ```python
  class GetSelectedChatModel:
      _KEY = "chat_model"
      def __init__(self, *, repo: AppSettingsRepositoryPort, default: str) -> None: ...
      def __call__(self) -> str:
          return self._repo.get(key=self._KEY) or self._default
  ```
- [ ] Add `backend/src/local_rag/application/use_cases/select_chat_model.py`:
  ```python
  class SelectChatModel:
      _KEY = "chat_model"
      def __init__(self, *, repo: AppSettingsRepositoryPort) -> None: ...
      def __call__(self, *, name: str) -> None:
          if not name.strip(): raise ValueError("model name required")
          self._repo.set(key=self._KEY, value=name.strip())
  ```
- [ ] Add `backend/src/local_rag/application/use_cases/list_available_chat_models.py`:
  ```python
  @dataclass(frozen=True, slots=True)
  class AvailableChatModels:
      reachable: bool
      models: tuple[str, ...]
      start_command: str
  class ListAvailableChatModels:
      def __init__(self, *, probe: LlmRuntimeStatusPort) -> None: ...
      def __call__(self) -> AvailableChatModels:
          status = self._probe.check()
          return AvailableChatModels(reachable=status.reachable, models=status.models, start_command=status.start_command)
  ```
- [ ] Unit tests `backend/tests/unit/application/use_cases/test_chat_model_settings_use_cases.py`:
  - `Get` with empty repo returns default.
  - `Get` after `Select` returns chosen.
  - `Select` rejects empty/whitespace name (AC-004-001-001 input hygiene).
  - `ListAvailableChatModels` returns empty tuple when probe reports unreachable / zero models (covers AC-004-001-002 backend half).

##### Step 3 — Per-request model wiring through chat
- [ ] Extend `ChatModelPort.stream` to accept `model: str | None = None`. Update `OllamaChatModel.stream` to use the passed model or fall back to `self._model`.
- [ ] Add `ModelNotAvailableError(ChatModelError)` to `application/ports/chat_model.py` with `model_name: str` attribute.
- [ ] `OllamaChatModel.stream` failure mapping (keep YAGNI — only two new branches):
  - Treat `httpx.TimeoutException` (any subclass: `ConnectTimeout`/`ReadTimeout`/`WriteTimeout`/`PoolTimeout`) as `ModelNotAvailableError(model_name=<effective model>)`.
  - On non-200 with status 404 OR body containing `"model"` and `"not found"` (case-insensitive) → `ModelNotAvailableError(model_name=<effective model>)`. All other non-200 / `HTTPError` / `JSONDecodeError` keep raising plain `ChatModelError` (preserves existing `llm_stream_lost` behaviour from T2.x).
- [ ] Add chat-model timeout setting `chat_model_timeout_s: float = 120.0` to `Settings` (the existing hardcoded 120 in `OllamaChatModel`). Wire through in `create_app`.
- [ ] Extend `AnswerQuestion.__call__` with `model_name: str | None = None`; pass to `self._chat_model.stream(prompt=..., cancellation_event=..., model=model_name)`.
- [ ] Unit tests in `backend/tests/unit/infrastructure/llm/test_ollama_chat_model.py` (new file if absent): timeout → `ModelNotAvailableError` with correct `model_name`; 404 response → same; effective `model` field is passed in the request JSON when override given; falls back to default otherwise.

##### Step 4 — API surface
- [ ] Add `backend/src/local_rag/api/schemas/settings.py`:
  ```python
  class ChatModelResponse(BaseModel): name: str
  class ChatModelUpdateRequest(BaseModel): name: str
  class AvailableChatModelsResponse(BaseModel):
      reachable: bool
      models: list[str]
      start_command: str
  ```
- [ ] Add `backend/src/local_rag/api/settings.py` router (`prefix="/settings"`, `tags=["settings"]`) with:
  - `GET /chat-model` → `ChatModelResponse(name=GetSelectedChatModel())`.
  - `PUT /chat-model` → validate `name` non-empty (otherwise 400 with code `invalid_model_name`), call `SelectChatModel`, return `ChatModelResponse`.
  - `GET /chat-model/available` → `AvailableChatModelsResponse` from `ListAvailableChatModels`.
- [ ] Wire DI in `backend/src/local_rag/api/deps.py`: `_app_settings_repo`, `get_get_selected_chat_model`, `get_select_chat_model`, `get_list_available_chat_models`. Default model = `settings.ollama_chat_model`.
- [ ] Register router in `main.py` (`app.include_router(settings_router)`).
- [ ] Integration tests `backend/tests/integration/test_settings_api.py` (mirror `test_llm_status_api.py` pattern with `StubProbe` + lifespan):
  - AC-004-001-001 — `GET` returns default when nothing persisted; `PUT` then `GET` returns new value; restart (new `create_app` against same `data_dir`) still returns it (persistence).
  - AC-004-001-002 backend — probe returning empty `models` tuple → `available` endpoint returns `{reachable: true|false, models: []}`.
  - `PUT` with empty / whitespace name → 400 `invalid_model_name`.

##### Step 5 — Chat endpoint uses selection
- [ ] In `backend/src/local_rag/api/chat.py`:
  - Add new dep `get_selected_chat_model: GetSelectedChatModel`.
  - Resolve `model_name = get_selected_chat_model()` before calling `answer_question` — both for new and continuation conversations (single code path; no branching on `conversation_id`).
  - Pass `model_name=model_name` into `answer_question(...)`.
  - In the `except ChatModelError` branch of `_stream_chat`, add a new check before the unreachable/lost-stream branch:
    ```python
    except ModelNotAvailableError as exc:
        ...emit "error" with code "model_failed", message=f"Model '{exc.model_name}' failed to load or respond.", recoverable=True, hint=exc.model_name...
        persist assistant message status="errored"
        return
    ```
  - For the pre-flight model-failure path (AC-004-001-003 covers chat post-selection): a model selected but Ollama returns model-not-available on the request — surfaces only at stream time, so the `_stream_chat` branch above covers both the pre-token and mid-stream cases. No extra pre-check needed (probe `models` list is informational; trust Ollama at request time so a freshly pulled model still works without a refresh).
  - `_stream_chat` signature: add `model_name: str | None = None` so the existing direct-call stop test (which doesn't go through the endpoint) keeps working.
- [ ] Integration tests in `backend/tests/integration/test_chat_api.py`:
  - AC-004-001-001 happy — selecting a model via `PUT /settings/chat-model` then posting `/chat/messages` (new conversation) sends that model to the fake chat client. Extend `FakeAnswerQuestion` to capture the `model_name` kwarg.
  - AC-004-001-001 continuation — same as above but request includes a `conversation_id` for an existing conversation; assert same captured model name (covers "new AND existing chats").
  - AC-004-001-003 unhappy — when `OllamaChatModel`/stub raises `ModelNotAvailableError("phi3:mini")`, stream emits a single `error` event:
    ```json
    {"code":"model_failed","message":"Model 'phi3:mini' failed to load or respond.","recoverable":true,"hint":"phi3:mini"}
    ```
    and persists assistant message as `errored`.

##### Step 6 — Protocol doc + verification
- [ ] No change required to `.task/plan/00-conventions.md` §8: `model_failed` already listed. Confirm `hint` matches the spec ("failing model name").
- [ ] Run:
  ```
  uv run pytest backend/tests
  uv run ruff check
  uv run ruff format --check
  task compose-smoke
  ```
- [ ] Manual smoke (compose up):
  ```
  curl http://localhost:5173/api/settings/chat-model
  curl http://localhost:5173/api/settings/chat-model/available
  curl -X PUT http://localhost:5173/api/settings/chat-model -H 'content-type: application/json' -d '{"name":"phi3:mini"}'
  curl -X PUT http://localhost:5173/api/settings/chat-model -H 'content-type: application/json' -d '{"name":"no-such-model"}'
  curl -N -X POST http://localhost:5173/api/chat/messages -H 'content-type: application/json' -d '{"question":"hi","history":[]}'
  ```
  Confirm `model_failed` event with `hint` = `"no-such-model"` after selecting it.
- [ ] Tick task complete + verification boxes when green.

##### Out-of-scope reminders
- No UI work (T4.5).
- No embedding-model selection (settings stays single-key for now).
- No reactive caching / pub-sub of selection across requests — read-per-request is the contract.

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
