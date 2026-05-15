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

#### T3.1 — Detailed Plan

**Convention reminders**
- TDD: failing test first per AC, minimum impl, refactor.
- Clean Arch: domain entities → application port → SQLite adapter in `infrastructure/repositories/`. API wires at composition root only.
- Title-limit (T3.2 spec) NOT in this task.
- All datetimes ISO-8601 UTC via `SystemClock` (`infrastructure/clock.py`). Inject clock through composition root; no `datetime.utcnow()` at call sites.
- Conventions §8: warning code `saving_unavailable` already reserved. Emit at start of stream when write fails.
- Conventions §10 commits: only when user authorises.

Reference — existing domain dataclass style (from `backend/src/local_rag/domain/chunk.py`):

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Chunk:
    id: str
    source_path: str
    ordinal: int
    text: str
```

New conversation entities follow the same `@dataclass(frozen=True, slots=True)` pattern.

---

**Step 1 — Migration `0004_create_conversations.sql`**

File: `backend/src/local_rag/infrastructure/db/migrations/0004_create_conversations.sql`.

```sql
CREATE TABLE conversations (
    id TEXT PRIMARY KEY NOT NULL,
    created_at TEXT NOT NULL,
    last_message_at TEXT NOT NULL
);

CREATE TABLE messages (
    id TEXT PRIMARY KEY NOT NULL,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('complete', 'stopped', 'errored')),
    ordinal INTEGER NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);

CREATE TABLE citations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT NOT NULL,
    source_filename TEXT NOT NULL,
    snippet TEXT NOT NULL,
    source_path TEXT NOT NULL,
    chunk_id TEXT NOT NULL,
    ordinal INTEGER,
    citation_index INTEGER NOT NULL,
    FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE
);

CREATE INDEX idx_citations_message_id ON citations(message_id);
```

Notes:
- `messages.ordinal` = per-conversation 0-based sequence, enables T3.2 list ordering without timestamp ties.
- `citations.citation_index` = 1-based stream order, matches existing event order.
- `ON DELETE CASCADE` aligns with T3.2 transactional delete (`PRAGMA foreign_keys = ON` already enabled in `sqlite.py`).
- [x] Step 1 done.

---

**Step 2 — Domain entities**

File: `backend/src/local_rag/domain/conversation.py`.

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from local_rag.domain.citation import Citation

MessageStatus = Literal["complete", "stopped", "errored"]
MessageRole = Literal["user", "assistant"]


@dataclass(frozen=True, slots=True)
class PersistedMessage:
    id: str
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime
    status: MessageStatus
    ordinal: int
    citations: list[Citation] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Conversation:
    id: str
    created_at: datetime
    last_message_at: datetime
```

No I/O, no framework imports. Pure Python.
- [x] Step 2 done.

---

**Step 3 — Application port**

File: `backend/src/local_rag/application/ports/conversation_repository.py`.

```python
from datetime import datetime
from typing import Protocol

from local_rag.domain.citation import Citation
from local_rag.domain.conversation import MessageStatus


class ConversationRepositoryError(Exception):
    """Raised by adapters when the underlying store cannot be written/read."""


class ConversationRepositoryPort(Protocol):
    def create_conversation(self, *, conversation_id: str, now: datetime) -> None: ...

    def append_user_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        created_at: datetime,
    ) -> None: ...

    def append_assistant_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        status: MessageStatus,
        created_at: datetime,
        citations: list[Citation],
    ) -> None: ...

    def conversation_exists(self, *, conversation_id: str) -> bool: ...
```

`append_*` MUST raise `ConversationRepositoryError` on any failure so the API can convert it into the `saving_unavailable` warning. Adapters MUST update `conversations.last_message_at` to the new message's `created_at` in the same transaction. T3.2 will extend with `list` / `get_detail` / `delete` — not in T3.1.
- [x] Step 3 done.

---

**Step 4 — SQLite adapter**

File: `backend/src/local_rag/infrastructure/repositories/sqlite_conversation_repository.py`. Pattern mirrors `SqliteIndexingRunRepository` (lazy `connect()` per call, `with conn:` for tx).

Behaviour:
- `create_conversation`: `INSERT INTO conversations(id, created_at, last_message_at)`.
- `append_user_message`: single tx — compute `ordinal = COALESCE(MAX(ordinal)+1, 0)` over `messages` for that conversation; INSERT message; `UPDATE conversations SET last_message_at = ?`.
- `append_assistant_message`: same shape plus citation INSERTs with `citation_index` from input list order (1-based).
- All methods wrap sqlite errors: `except sqlite3.Error as exc: raise ConversationRepositoryError(...) from exc`. Always `conn.close()` in `finally`.
- [x] Step 4 done.

---

**Step 5 — Chat-persistence application service**

File: `backend/src/local_rag/application/services/chat_persistence.py`. Encapsulates lazy-create + suppress-after-failure rules so the API layer stays thin.

```python
import uuid
from dataclasses import dataclass

from local_rag.application.ports.clock import ClockPort
from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
    ConversationRepositoryPort,
)
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import MessageStatus


@dataclass(slots=True)
class ChatPersistenceSession:
    repository: ConversationRepositoryPort
    clock: ClockPort
    conversation_id: str
    _conversation_created: bool = False
    _disabled: bool = False

    @property
    def saving_unavailable(self) -> bool:
        return self._disabled

    def save_user_message(self, *, message_id: str, content: str) -> None:
        if self._disabled:
            return
        try:
            now = self.clock.now()
            if not self._conversation_created:
                self.repository.create_conversation(
                    conversation_id=self.conversation_id, now=now
                )
                self._conversation_created = True
            self.repository.append_user_message(
                conversation_id=self.conversation_id,
                message_id=message_id,
                content=content,
                created_at=now,
            )
        except ConversationRepositoryError:
            self._disabled = True

    def save_assistant_message(
        self,
        *,
        message_id: str,
        content: str,
        status: MessageStatus,
        citations: list[Citation],
    ) -> None:
        if self._disabled:
            return
        try:
            self.repository.append_assistant_message(
                conversation_id=self.conversation_id,
                message_id=message_id,
                content=content,
                status=status,
                created_at=self.clock.now(),
                citations=citations,
            )
        except ConversationRepositoryError:
            self._disabled = True


def open_session(
    *,
    repository: ConversationRepositoryPort,
    clock: ClockPort,
    conversation_id: str | None,
) -> ChatPersistenceSession:
    cid = conversation_id or uuid.uuid4().hex
    session = ChatPersistenceSession(repository=repository, clock=clock, conversation_id=cid)
    if conversation_id is not None:
        session._conversation_created = True  # append-only into existing conversation
    return session
```

Why: AC-003-001-002 lazy-create lives in `save_user_message`; AC-003-001-003 single-warning semantics lives in `_disabled` flag. API only checks `session.saving_unavailable` to decide whether to emit the warning event.
- [x] Step 5 done.

---

**Step 6 — `Clock` port**

If `application/ports/clock.py` does not yet exist, add it:

```python
from datetime import datetime
from typing import Protocol


class ClockPort(Protocol):
    def now(self) -> datetime: ...
```

`SystemClock` in `infrastructure/clock.py` already satisfies it structurally. DIP intact.
- [x] Step 6 done.

---

**Step 7 — API integration**

Files: `backend/src/local_rag/api/chat.py`, `backend/src/local_rag/api/deps.py`, `backend/src/local_rag/api/schemas/chat.py`, `backend/src/local_rag/main.py`.

Schema addition (`schemas/chat.py`):

```python
class ChatWarningEventPayload(BaseModel):
    code: str
    message: str
```

DI (`deps.py`):

```python
def _conversation_repo(request: Request) -> SqliteConversationRepository:
    settings = request.app.state.settings
    return SqliteConversationRepository(connect=lambda: connect(settings.sqlite_path))


def get_chat_persistence_factory(request: Request):
    clock = request.app.state.clock
    repo = _conversation_repo(request)

    def factory(conversation_id: str | None) -> ChatPersistenceSession:
        return open_session(repository=repo, clock=clock, conversation_id=conversation_id)

    return factory
```

Lifespan (`main.py`): instantiate `SystemClock` once and stash `app.state.clock = SystemClock()`. Migration is picked up automatically by yoyo.

Route changes (`api/chat.py`):

1. Accept `payload.conversation_id` (already in schema).
2. After `indexing_in_progress` early return, open `session = factory(payload.conversation_id)`.
3. `session.save_user_message(message_id=user_message_id, content=payload.question)` BEFORE constructing the `StreamingResponse`, so the Q is durable even if the LLM crashes. (`user_message_id = uuid.uuid4().hex`.)
4. Pass `session` and the assistant `message_id` into `_stream_chat`.

`_stream_chat` changes:
- First event: if `session.saving_unavailable`, yield `warning` SSE event `code="saving_unavailable", message="Saving is unavailable for this session."` BEFORE the existing empty `token` event. No further warnings later in the stream.
- Accumulate streamed tokens into `partial_answer: list[str]`; yield each unchanged.
- Terminal-event hooks:
  - clean `done complete` → `session.save_assistant_message(status="complete", content="".join(partial_answer), citations=result.citations)`.
  - cancel `done stopped` (pre-stream OR mid-stream) → `save_assistant_message(status="stopped", citations=[], content=partial)`.
  - terminal `error` events (`llm_stream_lost`, `question_too_large`) → `save_assistant_message(status="errored", citations=[], content=partial)`.
- If `save_assistant_message` fails (flag flips mid-stream), do NOT emit a late warning — single-warning-at-start contract documented inline.
- `finally`: existing `registry.unregister(message_id)` stays.

Out of scope here: returning the new `conversation_id` to the client. Deferred to T3.2 / T3.3.
- [x] Step 7 done.

---

**Step 8 — Tests (write FIRST per TDD)**

Unit — `backend/tests/unit/application/services/test_chat_persistence.py`:
- `save_user_message` lazy-creates when caller supplied no id; SKIPS `create_conversation` when id was passed.
- Repo raise on first save → `saving_unavailable` flips; subsequent calls no-op (assert repo not called again).
- Status pass-through for `complete` / `stopped` / `errored`.
- Citations forwarded verbatim and in order.

Integration — `backend/tests/integration/test_sqlite_conversation_repository.py` (real temp SQLite):
- Create + append user + append assistant round-trip; `last_message_at` equals each new message's `created_at`.
- `ordinal` increments per conversation, isolated between conversations.
- Citations persisted with stable `citation_index` order.
- Adapter raises `ConversationRepositoryError` when sqlite write fails (point connect at a read-only path).

Integration — extend `backend/tests/integration/test_chat_api.py`:
- `test_AC_003_001_001_round_trip_persists_user_assistant_citations` — full Q+A through the live FastAPI app with a stubbed `AnswerQuestion`; assert one conversation row, two message rows (user, assistant, status=`complete`), citation rows present.
- `test_AC_003_001_002_empty_session_writes_no_row` — no POST → `SELECT COUNT(*) FROM conversations` == 0. Also: 400 `empty_input` leaves zero rows. (Lazy-create proven in unit.)
- `test_AC_003_001_002_existing_conversation_only_appends` — POST with existing `conversation_id`; no duplicate conversation created; new messages appended with monotonically increasing `ordinal`.
- `test_AC_002_002_002_003_stopped_stream_persists_partial_with_status_stopped` — re-use the threaded stop pattern from T2.3 (PROGRESS notes); assert assistant row with `status="stopped"` and partial content.
- `test_AC_003_001_003_write_failure_emits_warning_and_stream_completes` — override factory via `app.dependency_overrides` to inject a fake repo that always raises. Assert:
  - First SSE event is `warning` `code="saving_unavailable"`.
  - Subsequent `token` / `citation` / `done complete` still emitted.
  - No further `warning` event in the same stream.

Contract — `backend/tests/integration/contracts/test_sse_events.py`: add a `warning` event assertion that validates against `ChatWarningEventPayload` and uses `code: "saving_unavailable"` per §8.
- [x] Step 8 done.

---

**Step 9 — Frontend contract sanity check**

Verify `frontend/src/shared/api/chat.ts` already parses `warning` events from Phase 2 (per T2.4 PROGRESS). No frontend code change in T3.1 — banner UI is T3.3. Document the contract addition in PROGRESS for the T3.3 agent.
- [x] Step 9 done.

---

**Step 10 — Verification**

- [x] `uv run pytest` green (new unit + integration tests pass; existing 126 still pass).
- [x] `uv run ruff check src tests` clean.
- [x] `uv run ruff format --check src tests` clean.
- [x] Manual: `task up`, ask a question, `task down`, `task up`, then `sqlite3 /data/app.db 'SELECT id, role, status, content FROM messages;'` shows the persisted Q+A; `task down`.
- [x] `npm test` not required (no frontend changes).
- [x] Tick the two boxes under "Verification" in T3.1 + "Task complete".
- [x] Append a caveman PROGRESS note per the template.

---

**Out of scope reminders (do NOT do)**
- No list / get / delete endpoints — T3.2.
- No UI banner / sidebar — T3.3.
- No "New chat" button — T3.4.
- No delete dialog — T3.5.
- No progressive token persistence — spec forbids.
- No second `warning` if assistant-save fails after user-save succeeded — single warning at stream start only.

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
