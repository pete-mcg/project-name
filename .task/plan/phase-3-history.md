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
  - [x] Tests green
- **Out of scope:** UI.
- **Task complete:** [x]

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

#### T3.3 - Detailed Plan
- [ ] **Step 1 - Confirm contracts before tests**
  - Read `frontend/src/shared/api/conversations.ts` and `frontend/src/shared/api/chat.ts`.
  - Confirm `listConversations()`, `getConversation(id)`, `ConversationApiError`, `sendChatMessage()`, and `warning` stream events already exist from T3.2.
  - Do not change backend contracts in this task unless tests reveal a T3.2 regression.

- [ ] **Step 2 - Add conversation UI entity helpers**
  - Create `frontend/src/entities/conversation/model/conversation.ts`.
  - Re-export it from `frontend/src/entities/conversation/index.ts` and `frontend/src/entities/index.ts`.
  - Add a mapper from `ConversationDetail` to existing `ChatMessage[]`, keeping one source of truth for loaded history conversion:

    ```ts
    import type { ChatMessage } from "@entities/message";
    import type { ConversationDetail } from "@shared/api";

    export function conversationDetailToChatMessages(detail: ConversationDetail): ChatMessage[] {
      return detail.messages.map((message) => ({
        id: message.id,
        role: message.role,
        content: message.content,
        status: message.status === "errored" ? "error" : message.status,
        citations: message.citations.length > 0 ? message.citations : undefined,
      }));
    }
    ```

  - Add unit tests under `frontend/src/entities/conversation/__tests__/conversation.test.ts` for complete, stopped, errored, and citations mapping.

- [ ] **Step 3 - Extend chat session model for loaded conversations and warnings**
  - In `frontend/src/features/send-message/model/chatSession.ts`, extend state with:
    - `conversationId: string | null`
    - `savingUnavailable: boolean`
  - Add reducer actions:
    - `load-conversation` with `{ conversationId, messages }`
    - `saving-unavailable`
    - `clear-warning` only if needed by current UI flow; do not add new-chat semantics.
  - In `submit`, include `conversation_id: state.conversationId` in the `sendChatMessage` request.
  - On first `token` event, if `payload.conversation_id` is present, store it in state so follow-up turns append to the same persisted conversation.
  - On `warning` event with `payload.code === "saving_unavailable"`, set `savingUnavailable=true`; other warning codes can be ignored for now.
  - Return `conversationId`, `savingUnavailable`, and `loadConversation(detail)` from `useChatSession()`.
  - Add/extend hook tests in `frontend/src/features/send-message/__tests__/chatSession.test.ts`:
    - `AC-003-002-002`: `loadConversation` replaces current messages with detail messages and citations.
    - Follow-up submit after a token containing `conversation_id` sends that id.
    - `AC-003-001-003`: warning `saving_unavailable` flips `savingUnavailable` while answer still completes.

- [ ] **Step 4 - Make ChatPanel controlled by caller enough for history**
  - Update `ChatPanel` props to accept an optional existing session object or callbacks only if needed; simplest path is to keep `useChatSession()` in `ChatPage`, then pass session fields into `ChatPanel`.
  - Export and reuse existing message rendering inside the same file; avoid moving components unless tests require it.
  - Ensure loaded conversations render the same `MessageList`, `MessageBubble`, and `CitationsRegion` path as live chat.
  - Keep current empty chat copy for the main panel unchanged unless a test requires different text.

- [ ] **Step 5 - Add history sidebar widget**
  - Create `frontend/src/widgets/history-sidebar/ui/HistorySidebar.tsx` and `frontend/src/widgets/history-sidebar/index.ts`.
  - Export from `frontend/src/widgets/index.ts`.
  - Props should be explicit and easy to test:

    ```ts
    type HistorySidebarProps = {
      conversations: ConversationSummary[];
      loading?: boolean;
      selectedConversationId: string | null;
      rowErrors: Record<string, string>;
      onOpenConversation: (id: string) => void;
    };
    ```

  - Render as an `aside` with `aria-label="Conversation history"`.
  - For each row render:
    - title from `ConversationSummary.title`
    - latest timestamp formatted via a small local helper using `Intl.DateTimeFormat` with `dateStyle: "medium"` and `timeStyle: "short"`; tests should assert title plus a stable year/time fragment, not full locale punctuation.
    - button accessible name including title, e.g. `Open conversation: ${title}`.
  - Empty state text must include: `No saved conversations - start a new chat`.
  - If `rowErrors[id]` exists, render inline error inside that row, with text including `Conversation cannot be loaded`.
  - Do not add delete controls here; T3.5 owns delete.
  - Add `HistorySidebar.test.tsx` for:
    - `AC-003-002-001`: multiple rows show title + timestamp.
    - `AC-003-002-003`: empty state renders.
    - row error renders while other rows remain clickable.

- [ ] **Step 6 - Compose sidebar and chat in ChatPage**
  - Move `useChatSession()` ownership into `frontend/src/pages/chat/ui/ChatPage.tsx`.
  - On mount, call `listConversations()` and store summaries in local page state.
  - If list fails, show a small sidebar-level alert; this is not an AC but avoids a dead blank panel.
  - `openConversation(id)` should:
    - call `getConversation(id)`;
    - on success, call `loadConversation(detail)`, set selected id, clear that row's error;
    - on failure, set only `rowErrors[id] = "Conversation cannot be loaded."` or API detail if it contains that phrase; keep summaries untouched.
  - Layout: full-width shell with left sidebar and right chat panel, e.g. `grid min-h-0 flex-1 grid-cols-[18rem_1fr]`; collapse to stacked layout on small screens.
  - No "New chat" affordance in this task.

- [ ] **Step 7 - Add save-unavailable banner**
  - In `ChatPage`, render top-level shadcn `Alert` above the chat/sidebar content when `chatSession.savingUnavailable` is true.
  - Banner text must tell user saving is unavailable and current session will not persist.
  - Source of truth is the `warning` SSE event handled by `useChatSession`; do not infer from failed history list/detail requests.

- [ ] **Step 8 - Write page-level integration tests first**
  - Update `frontend/src/pages/chat/__tests__/ChatPage.test.tsx` to mock `@shared/api` functions.
  - Tests required:
    - `AC-003-002-001`: mount page, `listConversations` returns two summaries, sidebar lists title + latest message timestamp.
    - `AC-003-002-002`: click history row, `getConversation` returns user + assistant messages with citation, chat panel renders both messages and citation marker/snippet toggle.
    - `AC-003-002-003`: empty list renders empty-state copy.
    - `AC-003-002-004`: `getConversation` rejects for one row, that row shows inline load error, another row still opens successfully.
    - `AC-003-001-003`: mocked chat stream emits `warning saving_unavailable`, tokens, then done; banner renders and assistant answer remains visible.
  - Keep API mocked at `@shared/api` boundary per FSD/testing conventions.

- [ ] **Step 9 - Implement minimum UI to pass tests**
  - Implement entity mapper, chat session changes, sidebar widget, and page composition in that order.
  - Keep imports one-way by FSD:
    - `pages/chat` may import `widgets`, `features`, `entities`, `shared`.
    - `widgets/history-sidebar` may import `entities` and `shared`, not `pages`.
    - `features/send-message` may import `entities` and `shared`, not `widgets` or `pages`.
  - No shadcn additions expected; use existing `Alert`, `Button`, and existing layout primitives.

- [ ] **Step 10 - Regression checks**
  - Run frontend focused tests while iterating:

    ```powershell
    npm test -- chatSession
    npm test -- HistorySidebar
    npm test -- ChatPage
    ```

  - Then run full verification from `frontend/`:

    ```powershell
    npm test
    npm run lint
    npm run format:check
    npm run build
    ```

- [ ] **Step 11 - Manual compose smoke**
  - From repo root, use the Taskfile wrapper, not bare Docker Compose:

    ```powershell
    task up
    ```

  - Open `http://localhost:5173/chat`.
  - Create at least one saved Q+A if needed, then refresh the browser and confirm the sidebar shows the saved conversation title and latest timestamp.
  - Click the row and confirm previous user/assistant messages and citations render.
  - To simulate `saving_unavailable`, either use an existing backend test fixture approach or temporarily make the app DB path unwritable only for manual smoke; revert any local-only change before finishing.
  - Tear down:

    ```powershell
    task down
    ```

- [ ] **Step 12 - Completion notes**
  - Tick only the T3.3 verification boxes that passed.
  - Leave T3.4/T3.5 untouched.
  - Append `.task/progress/PROGRESS.md` with key decisions and any manual-smoke caveats.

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
