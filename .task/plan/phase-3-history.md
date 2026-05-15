# Phase 3 — Conversation History (EPIC-003)

**Goal:** Auto-persist conversations to SQLite, let the user browse, open, delete past chats, and start fresh ones. Handle the unhappy path where local storage is unavailable.

**Phase entry:** Phase 2 complete; chat works end-to-end in memory.

**Phase exit:** Conversations survive restarts, can be browsed/opened/deleted, with appropriate empty and error states. Phase ends with a Playwright golden-path test.

> You have access to the `shadcn` skill, which you should use for `shacn` tasks.
> You have access to the `playwright-cli` skill, which you should use for `playwright` tasks. You must spawn a subagent if using this `playwright` tool, to avoid context pollution.

---

### T3.1 — Conversation persistence schema, repository, auto-save (US-003-001)
- **User stories covered:**
  - US-003-001 — As a privacy-minded individual, I want my conversations to be saved automatically as I chat, so that I do not lose them when I close the app.
- **Acceptance criteria covered:**
  - AC-003-001-001 (happy_path) — Given I have exchanged at least one question and answer, when I close and reopen the app, then that conversation is still available to view.
  - AC-003-001-002 (edge_case) — Given a chat session has no messages in it, when I close the app, then no empty session is saved to my history.
  - AC-003-001-003 (unhappy_path) — Given the app cannot write to the local storage location, when I send a message, then the chat still functions for the current session and I am told that saving is unavailable.
- **Depends on:** T0.4, T2.2
- **Inputs:** chat endpoint emits structured assistant messages + citations.
- **Outputs:**
  - SQLite migration creating `conversations`, `messages`, and `citations` tables. Conversation: id, created-at, last-message-at. Message: id, conversation_id, role (user/assistant), content (text accumulated as it streamed), created-at, status (complete/stopped/errored). Citation: message_id, source_filename, snippet, ordinal.
  - Application repository port + SQLite implementation.
  - Chat endpoint behaviour change: when `conversation_id` is supplied, append; when absent, create a new conversation **lazily on first persisted message** so an opened-but-empty chat session is NOT saved (AC-003-001-002).
  - Auto-save semantics: user message persisted at request-receive time; assistant message persisted on each terminal event (`done`, `stopped`, `error`) — progressive token-by-token persistence is **not** required and should not be implemented. Stopped or errored streams leave the partial assistant content saved with the appropriate status (cross-references AC-002-002-002/003, AC-003-003-003).
  - Write-failure handling: if SQLite cannot be written to, chat still functions in-memory for the session and the API emits a single `warning` event with code `saving_unavailable` (per conventions §8) at the start of the stream. Stream then proceeds normally; no further save attempts for the rest of that stream. (AC-003-001-003)
- **TDD notes:**
  - Integration tests against a real temp SQLite:
    - Full Q+A round-trip persists user message, assistant message, citations in order.
    - An opened conversation with zero messages persisted writes no row.
    - Stopped stream persists the partial assistant message with status=`stopped`.
    - Simulated write-failure (read-only DB file) produces the `saving_unavailable` warning event and the stream still completes from the model's side.
- **Verification:**
  - [x] Tests green
  - [ ] Manual: chat, restart compose, see the row in SQLite
- **Out of scope:** UI (T3.3 onward).
- **Task complete:** [x]

---

### T3.2 — Conversation list, open, delete API (US-003-002, US-003-004)
- **User stories covered:**
  - US-003-002 — As a privacy-minded individual, I want to browse a list of my past conversations, so that I can find and reopen a previous chat.
  - US-003-004 — As a privacy-minded individual, I want to delete past conversations, so that I can remove ones I no longer want to keep.
- **Acceptance criteria covered:**
  - AC-003-002-001 (happy_path) — Given I have multiple saved conversations, when I open the conversations list, then each conversation is shown with the text of its first user question and the timestamp of its most recent message.
  - AC-003-002-002 (happy_path) — Given I select a past conversation, when I open it, then all prior messages and their citations are displayed in order.
  - AC-003-002-004 (unhappy_path, unreadable conversation) — Given a saved conversation's stored file is missing or unreadable, when I try to open it from the list, then I see an error message explaining the conversation cannot be loaded and the rest of my history remains usable.
  - AC-003-004-001 (happy_path) — Given I am viewing a past conversation in the history list, when I choose to delete it and confirm in the dialog, then the conversation is removed from the list and its stored file is deleted.
  - AC-003-004-003 (unhappy_path, deletion failure) — Given I confirm deletion of a conversation, when the underlying file cannot be removed (for example due to a permission error), then the conversation remains in the list and I see an error banner stating the deletion failed.
- **Depends on:** T3.1
- **Inputs:** populated SQLite schema.
- **Outputs:**
  - `GET /conversations` returns a list sorted by `last_message_at desc`, each with `id`, a `title` field (the **text of the first user question**, truncated to a reasonable single-line length — implementer chooses the limit and documents it), and the **timestamp of the most recent message** (AC-003-002-001). A conversation whose first user message has not been persisted (write-failure case) is not returned, since per T3.1 it has no persisted row.
  - `GET /conversations/{id}` returns the full ordered list of messages including citations (AC-003-002-002). When the row exists in the index but its detail cannot be loaded (corrupt JSON in a column, missing referenced row, etc.) the endpoint returns a structured 4xx/5xx with a "conversation cannot be loaded" message; the list endpoint still works (AC-003-002-004).
  - `DELETE /conversations/{id}` removes the conversation and its messages/citations transactionally. On storage-layer failure, returns an error so the UI can show a banner (AC-003-004-003).
- **TDD notes:**
  - Integration tests covering all five ACs above. For AC-003-002-004 and AC-003-004-003, simulate failures by corrupting a row pre-test or by injecting a failing repository fake at the route level.
- **Verification:**
  - [ ] Tests green
- **Out of scope:** UI.
- **Task complete:** [ ]

#### T3.2 — Detailed Plan
- [ ] **Re-read dependency surface before coding**
  - Confirm T3.1 tables in `backend/src/local_rag/infrastructure/db/migrations/0004_create_conversations.sql` already support `ON DELETE CASCADE` from `conversations -> messages -> citations`.
  - Confirm `ChatPersistenceSession.conversation_id` exists and can be exposed by the chat stream contract without adding a new persistence concept.
  - Keep implementation backend-focused. Frontend work in this task is limited to shared API contract/client code required by conventions §6; no widgets/pages.

- [ ] **Write failing repository integration tests first**
  - Extend `backend/tests/integration/test_sqlite_conversation_repository.py`.
  - Add `test_AC_003_002_001_list_conversations_returns_first_user_question_title_and_latest_timestamp`.
    - Seed at least three conversations with interleaved `last_message_at` values.
    - Include one conversation with only an assistant message or no first user message and assert it is not returned.
    - Assert sort is `last_message_at DESC`.
    - Assert title comes from first persisted user message, single-line normalized, truncated to `80` characters plus `...` when longer than 80. Document this exact limit in code or schema docstring.
  - Add `test_AC_003_002_002_get_conversation_returns_messages_and_citations_in_order`.
    - Seed user/assistant/user messages with nontrivial ordinals.
    - Seed two citations on assistant message with different `citation_index`.
    - Assert response domain objects preserve message ordinal and citation index order.
  - Add `test_AC_003_004_001_delete_conversation_removes_parent_messages_and_citations`.
    - Seed one conversation with messages/citations plus another untouched conversation.
    - Call repository delete.
    - Assert deleted conversation, messages, citations gone and other conversation remains.
  - Add missing/error tests:
    - `get_conversation("missing")` returns `None` or raises typed not-found outcome chosen below.
    - Deleting missing conversation is idempotent 204 at API level, but repository should return `False` so route can choose 404 or 204 deliberately. Prefer 404 for missing resource.
    - Corrupt persisted data path: insert invalid `role`/`status` by bypassing CHECK only if possible; otherwise create a repository fake at route level for API AC-003-002-004.

- [ ] **Add domain read models**
  - Update `backend/src/local_rag/domain/conversation.py`.
  - Add frozen dataclasses:
    ```py
    @dataclass(frozen=True, slots=True)
    class ConversationSummary:
        id: str
        title: str
        last_message_at: datetime

    @dataclass(frozen=True, slots=True)
    class ConversationDetail:
        id: str
        created_at: datetime
        last_message_at: datetime
        messages: list[PersistedMessage]
    ```
  - Reuse existing `PersistedMessage` and `Citation`; do not introduce API-shaped domain objects.

- [ ] **Extend repository port**
  - Update `backend/src/local_rag/application/ports/conversation_repository.py`.
  - Add:
    ```py
    def list_conversations(self) -> list[ConversationSummary]: ...
    def get_conversation(self, *, conversation_id: str) -> ConversationDetail | None: ...
    def delete_conversation(self, *, conversation_id: str) -> bool: ...
    ```
  - Keep `ConversationRepositoryError` as the single storage failure type. Add `ConversationCorruptError(ConversationRepositoryError)` only if adapter needs to distinguish unreadable detail from generic storage failure at API level.

- [ ] **Implement SQLite read/delete methods**
  - Update `backend/src/local_rag/infrastructure/repositories/sqlite_conversation_repository.py`.
  - Use one connection per method; always close in `finally`; wrap `sqlite3.Error`, `ValueError`, and invalid enum/date parsing in `ConversationRepositoryError` or `ConversationCorruptError`.
  - `list_conversations()` SQL should:
    - Join `conversations` to first user message by `MIN(messages.ordinal)` where `role='user'`.
    - Exclude conversations with no user message.
    - Return `id`, title source, `last_message_at`.
    - Order by `conversations.last_message_at DESC`.
  - Title helper:
    - Normalize whitespace with `" ".join(content.split())`.
    - If length `> 80`, return first `77` chars + `"..."`.
    - Empty normalized title should become `"(untitled)"`, though empty questions should already be blocked.
  - `get_conversation()` should:
    - Query conversation row first; return `None` when missing.
    - Query messages ordered by `ordinal ASC`.
    - Query citations for all message ids ordered by `citation_index ASC`.
    - Attach citations to matching assistant messages.
    - Parse ISO timestamps with `datetime.fromisoformat`.
  - `delete_conversation()` should:
    - Run inside one transaction.
    - `DELETE FROM conversations WHERE id = ?`.
    - Return `rowcount > 0`.
    - Rely on existing FK cascade; ensure `PRAGMA foreign_keys = ON` remains handled by shared `connect()`.

- [ ] **Add application use cases**
  - Create focused use cases under `backend/src/local_rag/application/use_cases/`:
    - `list_conversations.py` with `ListConversations(repo)`.
    - `get_conversation.py` with `GetConversation(repo)`.
    - `delete_conversation.py` with `DeleteConversation(repo)`.
  - These should be thin orchestration over the port, but keep API from depending directly on infrastructure.
  - Unit-test only if they add branching; otherwise integration/API tests cover behavior.

- [ ] **Write failing API tests**
  - Create `backend/tests/integration/test_conversations_api.py`.
  - Use `create_app(settings_override=_settings(tmp_path), embedder_override=object())` and seed SQLite through repository or direct SQL after lifespan starts.
  - Add tests:
    - `test_AC_003_002_001_get_conversations_lists_titles_and_latest_timestamps_sorted`.
    - `test_AC_003_002_002_get_conversation_returns_full_messages_with_citations`.
    - `test_AC_003_002_004_unreadable_conversation_returns_error_and_list_still_works`.
      - Override dependency for `get_get_conversation` or repository provider with fake raising `ConversationRepositoryError("conversation cannot be loaded")` only for detail.
      - Assert `GET /conversations/{id}` returns structured error with message containing `"conversation cannot be loaded"`.
      - Assert `GET /conversations` still returns usable list.
    - `test_AC_003_004_001_delete_conversation_removes_it`.
    - `test_AC_003_004_003_delete_failure_returns_error_and_row_remains`.
      - Override delete use case/repo with fake raising `ConversationRepositoryError("permission denied")`.
  - Also update existing chat API test for T3.1 handover:
    - First stream token payload should include `conversation_id` when persistence is available.
    - When saving unavailable, no `conversation_id` is emitted or it is `null`; choose one and document it in schema. Prefer omit/`None` to avoid encouraging client persistence.

- [ ] **Add Pydantic schemas**
  - Create `backend/src/local_rag/api/schemas/conversations.py`.
  - Define:
    ```py
    class ConversationSummaryResponse(BaseModel):
        id: str
        title: str
        last_message_at: datetime

    class ConversationCitationResponse(BaseModel):
        source_filename: str
        snippet: str
        source_path: str
        chunk_id: str
        ordinal: int | None

    class ConversationMessageResponse(BaseModel):
        id: str
        role: Literal["user", "assistant"]
        content: str
        created_at: datetime
        status: Literal["complete", "stopped", "errored"]
        citations: list[ConversationCitationResponse] = Field(default_factory=list)

    class ConversationDetailResponse(BaseModel):
        id: str
        created_at: datetime
        last_message_at: datetime
        messages: list[ConversationMessageResponse]
    ```
  - Add shared error shape if existing routes do not already have one:
    ```py
    {"detail": {"code": "conversation_cannot_be_loaded", "message": "..."}}
    {"detail": {"code": "conversation_delete_failed", "message": "..."}}
    ```
  - Update `ChatTokenEventPayload` in `backend/src/local_rag/api/schemas/chat.py` with `conversation_id: str | None = None`.

- [ ] **Add API router and dependencies**
  - Create `backend/src/local_rag/api/conversations.py` with `APIRouter(prefix="/conversations", tags=["conversations"])`.
  - Add deps in `backend/src/local_rag/api/deps.py`:
    - `get_conversation_repository(request)`.
    - `get_list_conversations(request)`.
    - `get_get_conversation(request)`.
    - `get_delete_conversation(request)`.
  - Register router in `backend/src/local_rag/main.py`.
  - Endpoint behavior:
    - `GET /conversations` -> `list[ConversationSummaryResponse]`, 200.
    - `GET /conversations/{conversation_id}`:
      - 200 with detail when found and readable.
      - 404 with `{"code": "conversation_not_found"}` when absent.
      - 500 with `{"code": "conversation_cannot_be_loaded"}` when repository read fails or detail is corrupt.
    - `DELETE /conversations/{conversation_id}`:
      - 204 when deleted.
      - 404 when absent.
      - 500 with `{"code": "conversation_delete_failed"}` on storage failure.
  - Update `backend/src/local_rag/api/chat.py`:
    - Include `conversation_id=session.conversation_id` in the initial empty `token` event only when `session is not None and not session.saving_unavailable`.
    - Keep all later token event shapes valid with `conversation_id=None`.

- [ ] **Update frontend shared API contract only**
  - Add `frontend/src/shared/api/conversations.ts`.
  - Define Zod schemas matching backend:
    - `conversationSummarySchema`.
    - `conversationCitationSchema`.
    - `conversationMessageSchema`.
    - `conversationDetailSchema`.
  - Export functions:
    - `listConversations(): Promise<ConversationSummary[]>`.
    - `getConversation(id: string): Promise<ConversationDetail>`.
    - `deleteConversation(id: string): Promise<void>`.
  - Reuse existing API error style from `folders.ts` / `indexing.ts`.
  - Export from `frontend/src/shared/api/index.ts`.
  - Update `frontend/src/shared/api/chat.ts` event schema so token payload accepts optional/null `conversation_id`.
  - Add tests in `frontend/src/shared/api/__tests__/conversationsClient.test.ts` for successful list/detail/delete and structured error propagation. Do not build UI.

- [ ] **Run verification**
  - Backend:
    ```powershell
    uv run pytest
    uv run ruff check src tests
    uv run ruff format --check src tests
    ```
  - Frontend contract-only checks:
    ```powershell
    npm test
    npm run lint
    npm run format:check
    ```
  - Compose health:
    ```powershell
    task compose-smoke
    ```
  - Manual optional API smoke after `task up`:
    - Send one chat request.
    - `GET http://localhost:5173/api/conversations` shows title and latest timestamp.
    - `GET /api/conversations/{id}` shows ordered messages and citations.
    - `DELETE /api/conversations/{id}` removes it.
  - Mark `Tests green` and `Task complete` only after required checks pass.

---

### T3.3 — History sidebar, open-conversation flow, empty state, save-unavailable banner (US-003-002, US-003-001 UI)
- **User stories covered:**
  - US-003-002 — As a privacy-minded individual, I want to browse a list of my past conversations, so that I can find and reopen a previous chat.
  - US-003-001 (UI half) — As a privacy-minded individual, I want my conversations to be saved automatically as I chat, so that I do not lose them when I close the app.
- **Acceptance criteria covered:**
  - AC-003-002-001 (happy_path, UI) — Given I have multiple saved conversations, when I open the conversations list, then each conversation is shown with the text of its first user question and the timestamp of its most recent message.
  - AC-003-002-002 (happy_path, UI) — Given I select a past conversation, when I open it, then all prior messages and their citations are displayed in order.
  - AC-003-002-003 (edge_case, empty state) — Given I have no saved conversations, when I open the conversations list, then I see an empty state telling me how to start a new chat.
  - AC-003-002-004 (unhappy_path, UI error) — Given a saved conversation's stored file is missing or unreadable, when I try to open it from the list, then I see an error message explaining the conversation cannot be loaded and the rest of my history remains usable.
  - AC-003-001-003 (unhappy_path, UI banner) — Given the app cannot write to the local storage location, when I send a message, then the chat still functions for the current session and I am told that saving is unavailable.
- **Depends on:** T3.2
- **Inputs:** conversation list + detail endpoints.
- **Outputs:**
  - `widgets/history-sidebar/` lists conversations: title from the first user question, timestamp of latest message.
  - Click → opens that conversation in the chat panel (the chat-panel from Phase 2 now accepts a loaded conversation).
  - Empty-state component when the list is empty: "no saved conversations — start a new chat" (AC-003-002-003).
  - Inline error in the sidebar row when the detail fetch fails for a specific conversation; the rest of the list remains usable (AC-003-002-004).
  - Top-level banner when the backend emits a `warning` event with code `saving_unavailable` so the user knows the session won't persist (AC-003-001-003).
- **TDD notes:**
  - Vitest tests for: list renders, open-flow loads messages + citations into the chat panel, empty state renders, per-row load error renders without breaking the list, save-unavailable banner renders on receiving the warning event.
- **Verification:**
  - [ ] `npm test` green
  - [ ] Manual against compose
- **Out of scope:** new-chat action (T3.4), delete (T3.5).
- **Task complete:** [ ]

---

### T3.4 — New-chat action (US-003-003)
- **User stories covered:**
  - US-003-003 — As a privacy-minded individual, I want to start a new chat at any time, so that I can ask an unrelated question without my prior conversation influencing the answer.
- **Acceptance criteria covered:**
  - AC-003-003-001 (happy_path) — Given I am viewing the app, when I select "New chat", then a fresh empty conversation opens with no prior context.
  - AC-003-003-002 (edge_case) — Given I have an in-progress conversation with at least one message, when I select "New chat", then the prior conversation is preserved in my history and a new empty conversation is opened.
  - AC-003-003-003 (edge_case) — Given an answer is currently streaming, when I select "New chat", then streaming for the previous chat stops, the partial answer is preserved in that prior conversation, and a new empty conversation is opened.
  - AC-003-003-004 (unhappy_path) — Given local storage is unavailable, when I select "New chat", then a new in-memory conversation opens and I am shown a banner stating that the new chat will not be saved.
- **Depends on:** T3.1, T3.3, T2.3
- **Inputs:** chat panel, stop endpoint, save-unavailable signal.
- **Outputs:**
  - "New chat" affordance in the app shell.
  - Clicking it:
    - Opens a fresh empty conversation with no prior context (AC-003-003-001).
    - Preserves any prior conversation that already has at least one message in the history list (AC-003-003-002) — covered by Phase 3's lazy-create rule; verify the UI doesn't accidentally erase.
    - If a stream is in flight, **calls the stop endpoint** for the active message, ensuring the partial answer is preserved on the prior conversation (AC-003-003-003).
    - If the save-unavailable banner is up, the new chat opens as in-memory only and the banner remains (AC-003-003-004).
- **TDD notes:**
  - Vitest tests covering each AC by driving the app with a mocked API client + SSE source.
- **Verification:**
  - [ ] `npm test` green
- **Out of scope:** delete (T3.5).
- **Task complete:** [ ]

---

### T3.5 — Delete conversation with confirm dialog & error banner (US-003-004)
- **User stories covered:**
  - US-003-004 — As a privacy-minded individual, I want to delete past conversations, so that I can remove ones I no longer want to keep.
- **Acceptance criteria covered:**
  - AC-003-004-001 (happy_path, UI) — Given I am viewing a past conversation in the history list, when I choose to delete it and confirm in the dialog, then the conversation is removed from the list and its stored file is deleted.
  - AC-003-004-002 (edge_case, cancel) — Given I have triggered the delete action, when I cancel the confirmation dialog, then the conversation remains in my history unchanged.
  - AC-003-004-003 (unhappy_path, failure) — Given I confirm deletion of a conversation, when the underlying file cannot be removed (for example due to a permission error), then the conversation remains in the list and I see an error banner stating the deletion failed.
- **Depends on:** T3.3, T3.2
- **Inputs:** delete endpoint.
- **Outputs:**
  - Per-row delete action in the sidebar opens a shadcn confirm dialog.
  - Confirm → calls `DELETE /conversations/{id}`, removes the row on success.
  - Cancel → row unchanged (AC-003-004-002).
  - On failure → row stays + error banner shows the failure reason (AC-003-004-003).
- **TDD notes:**
  - Vitest tests for confirm/cancel/failure paths driving the dialog.
- **Verification:**
  - [ ] `npm test` green
  - [ ] Manual against compose
- **Out of scope:** none beyond this task.
- **Task complete:** [ ]

---

### T3.6 — E2E golden-path for history (Playwright)
- **User stories covered:** EPIC-003 as a whole — As a privacy-minded individual, I want my chat conversations saved locally so that I can revisit and continue them later.
- **Acceptance criteria covered (integration of):**
  - AC-003-001-001 (happy_path) — Given I have exchanged at least one question and answer, when I close and reopen the app, then that conversation is still available to view.
  - AC-003-002-001 (happy_path) — Given I have multiple saved conversations, when I open the conversations list, then each conversation is shown with the text of its first user question and the timestamp of its most recent message.
  - AC-003-002-002 (happy_path) — Given I select a past conversation, when I open it, then all prior messages and their citations are displayed in order.
  - AC-003-003-001 (happy_path) — Given I am viewing the app, when I select "New chat", then a fresh empty conversation opens with no prior context.
  - AC-003-003-002 (edge_case) — Given I have an in-progress conversation with at least one message, when I select "New chat", then the prior conversation is preserved in my history and a new empty conversation is opened.
  - AC-003-004-001 (happy_path) — Given I am viewing a past conversation in the history list, when I choose to delete it and confirm in the dialog, then the conversation is removed from the list and its stored file is deleted.
- **Depends on:** T3.1 – T3.5
- **Inputs:** complete history slice on top of Phase 2.
- **Outputs:**
  - Playwright spec asks one question, starts a new chat, returns to the first conversation via the sidebar, confirms its messages render, deletes it, confirms it disappears.
- **TDD notes:** Spec-first.
- **Verification:**
  - [ ] `npx playwright test` green
- **Out of scope:** edge-case E2E.
- **Task complete:** [ ]

---

## Phase 3 exit criteria

- All EPIC-003 AC covered by tests.
- Conversations survive `docker compose down && up`.
- E2E golden path passes.
