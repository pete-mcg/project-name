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
  - [x] `npm test` green
- **Out of scope:** delete (T3.5).
- **Task complete:** [x]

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
  - [x] `npm test` green
  - [x] Manual against compose
- **Out of scope:** none beyond this task.
- **Task complete:** [x]

#### T3.5 — Detailed Plan
- [x] Re-read T3.2 and T3.3 outputs before coding so delete UI uses the existing `deleteConversation(id)` client, history list state in `ChatPage`, and current `HistorySidebar` composition instead of adding a new API path or backend behavior.
- [x] Confirm shadcn `AlertDialog` is installed before importing it. If `frontend/src/shared/ui/alert-dialog.tsx` is missing, run:
  ```bash
  cd frontend
  npx shadcn@latest add @shadcn/alert-dialog
  ```
  Then export the new alert-dialog components from `frontend/src/shared/ui/index.ts`.
- [x] Add Vitest coverage first in `frontend/src/widgets/history-sidebar/ui/HistorySidebar.test.tsx` for `AC-003-004-002`: render one or more conversations, click the row delete control, verify a confirmation dialog opens, click cancel, assert the row remains and no delete callback fired.
- [x] Add Vitest coverage first in `frontend/src/widgets/history-sidebar/ui/HistorySidebar.test.tsx` for the confirm path: click the row delete control, confirm in the dialog, assert the sidebar calls a new `onDeleteConversation(id)` prop with the correct conversation id. Keep this component test focused on user intent and dialog behavior; API mutation belongs in `ChatPage` tests.
- [x] Add Vitest coverage first in `frontend/src/pages/chat/__tests__/ChatPage.test.tsx` for `AC-003-004-001`: mock `listConversations()` with at least two rows, mock `deleteConversation()` resolved, delete and confirm the first row, assert `deleteConversation("conv-1")` was called and the first row disappears while the second remains.
- [x] Add Vitest coverage first in `frontend/src/pages/chat/__tests__/ChatPage.test.tsx` for `AC-003-004-003`: mock `deleteConversation()` rejected with `ConversationApiError(500, "conversation_delete_failed", "Deletion failed.")`, delete and confirm a row, assert the row remains and a destructive error banner states the deletion failed. Prefer text that includes the backend failure reason when present.
- [x] Update `HistorySidebar` props to accept `onDeleteConversation: (id: string) => void | Promise<void>` plus optional per-row deleting state if useful, while keeping `onOpenConversation` unchanged.
- [x] In each history row, add a compact icon-only shadcn `Button` with `variant="ghost"` and `size="icon"` using lucide `Trash2Icon` (or the closest installed trash/delete icon). Give it an accessible name like `Delete conversation: ${conversation.title}`. Stop event propagation if the row layout makes the delete button nested near the open button.
- [x] Wrap the delete button in shadcn `AlertDialog`:
  - `AlertDialogTrigger asChild` around the delete button.
  - `AlertDialogTitle` such as `Delete conversation?`.
  - `AlertDialogDescription` warning that the conversation will be removed from local history.
  - `AlertDialogCancel` for cancel.
  - `AlertDialogAction` for confirm, wired to call `onDeleteConversation(conversation.id)`.
  Keep dialog text accessible and deterministic for tests.
- [x] Preserve existing sidebar behavior: history loading text, empty state, open-row buttons, selected row styling, timestamps, and per-row load errors must keep passing existing T3.3 tests.
- [x] In `ChatPage`, import `deleteConversation` from `@shared/api` and add state for `deleteError: string | null` and optionally `deletingConversationId: string | null`.
- [x] Implement `handleDeleteConversation(id)` in `ChatPage`:
  - Clear any previous delete error before attempting delete.
  - Await `deleteConversation(id)`.
  - On success, remove the deleted summary from `conversations` with a functional state update.
  - On success, remove any stale `rowErrors[id]`.
  - If `selectedConversationId === id`, set `selectedConversationId` to `null` and call `chatSession.startNewChat()` so the deleted conversation is no longer displayed. This may call the stop endpoint if a stream is active; that is acceptable because it uses the existing new-chat behavior.
  - On failure, keep the row in `conversations` and set `deleteError` to `Conversation could not be deleted. ${reason}` or equivalent stable copy containing `delete failed` / `deletion failed`.
- [x] Render `deleteError` as a shadcn destructive `Alert` in the history/sidebar column near the existing history load error banner, without replacing the save-unavailable banner owned by chat persistence.
- [x] Pass `handleDeleteConversation` and deleting state into `HistorySidebar`. If disabling during delete, disable only the active row's delete/open controls and keep labels testable.
- [x] Keep frontend FSD boundaries intact: `HistorySidebar` stays in `widgets`, page-level mutation and API calls stay in `pages/chat`, shared API schemas/client stay in `shared/api`. Do not add backend code; T3.2 already owns the endpoint.
- [x] Run targeted tests while developing:
  ```bash
  cd frontend
  npm test -- history-sidebar
  npm test -- ChatPage
  ```
- [x] Run full frontend verification:
  ```bash
  cd frontend
  npm test
  npm run lint
  npm run format:check
  npm run build
  ```
- [x] Run manual compose smoke from the repo root after tests pass:
  ```bash
  task compose-smoke
  ```
  Then manually create or use an existing saved conversation, open the app, delete a sidebar row, confirm it disappears, refresh, and confirm it stays gone.
- [x] Update this T3.5 verification checkboxes and task-complete checkbox only after tests and manual verification pass. Append a new T3.5 entry to `.task/progress/PROGRESS.md` with key decisions and any caveats for T3.6.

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
