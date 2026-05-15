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

#### T3.4 — Detailed Plan
1. **Add failing hook-level tests for new-chat state reset in `frontend/src/features/send-message/__tests__/chatSession.test.tsx`.**
   - Add a test named `AC-003-003-001: startNewChat opens a fresh empty conversation with no prior context`.
   - Arrange a mocked `sendChatMessage` that completes one answer and emits `conversation_id: "conv-1"` on the first token.
   - Submit `"First?"`, wait until the assistant is complete, then call the new hook action `result.current.startNewChat()`.
   - Assert:
     - `result.current.messages` equals `[]`.
     - `result.current.conversationId` is `null`.
     - `result.current.input` is `""`.
     - `result.current.isStreaming` is `false`.
   - Then submit `"Second?"` and assert the second `sendChatMessage` request has:
     ```ts
     {
       conversation_id: null,
       question: "Second?",
       history: [],
     }
     ```
     This proves prior context is not sent.

2. **Add failing hook-level test for stopping an active stream before reset.**
   - Add a test named `AC-003-003-003: startNewChat stops an active stream and clears the current view`.
   - Mock `sendChatMessage` so it emits:
     ```ts
     handlers.onEvent({ type: "token", payload: { message_id: "assistant-1", token: "Partial", conversation_id: "conv-1" } });
     await new Promise(() => {});
     ```
   - Mock `stopChatMessage` to resolve.
   - Start submit with `void result.current.submit("First?")`.
   - Wait until `result.current.isStreaming` is `true` and `activeMessageId` is `"assistant-1"`.
   - Call `await result.current.startNewChat()`.
   - Assert `stopChatMessage` was called once with `"assistant-1"`.
   - Assert the hook now has empty messages, `conversationId: null`, `activeMessageId: null`, and `isStreaming: false`.
   - Do not assert backend persistence here; T3.1/T2.3 already own partial-save and stop endpoint behaviour. This test only verifies UI calls stop before opening a fresh chat.

3. **Add failing hook-level test for storage-unavailable carry-over.**
   - Add a test named `AC-003-003-004: startNewChat keeps saving-unavailable state for in-memory chats`.
   - Mock `sendChatMessage` to emit a `warning` event with `code: "saving_unavailable"`, then a token and `done`.
   - Submit a question and assert `savingUnavailable` becomes `true`.
   - Call `startNewChat()`.
   - Assert messages are empty, `conversationId` is `null`, and `savingUnavailable` is still `true`.

4. **Implement `startNewChat` in `frontend/src/features/send-message/model/chatSession.ts`.**
   - Extend `StreamAction` with:
     ```ts
     | { type: "start-new-chat" }
     ```
   - In `chatSessionReducer`, handle it by returning:
     ```ts
     {
       messages: [],
       activeMessageId: null,
       conversationId: null,
       savingUnavailable: state.savingUnavailable,
     }
     ```
   - In `useChatSession`, add:
     ```ts
     const startNewChat = useCallback(async () => {
       const messageIdToStop = state.activeMessageId;
       if (messageIdToStop) {
         await stopChatMessage(messageIdToStop);
       }
       setState((current) => chatSessionReducer(current, { type: "start-new-chat" }));
       setInput("");
     }, [state.activeMessageId]);
     ```
   - Return `startNewChat` from the hook.
   - Keep existing `stop()` behaviour unchanged.

5. **Add failing page-level tests in `frontend/src/pages/chat/__tests__/ChatPage.test.tsx`.**
   - Add `AC-003-003-001: New chat opens an empty chat without prior context`.
     - Mock `listConversations` to return `[]`.
     - Mock `sendChatMessage` to complete and emit `conversation_id: "conv-1"`.
     - Render `ChatPage`, send `"First?"`, wait for answer text, click the new `New chat` button.
     - Assert answer text and user question are gone and the empty prompt `"Ask a question about your indexed documents."` is visible.
     - Submit `"Second?"` and assert last `sendChatMessage` call has `conversation_id: null` and `history: []`.
   - Add `AC-003-003-002: New chat preserves a saved prior conversation in history`.
     - Mock `listConversations` to return one existing summary.
     - Send a first message that receives `conversation_id: "conv-1"`.
     - Click `New chat`.
     - Assert the summary remains visible in the sidebar and no deletion or list-clearing behaviour occurred.
     - This is enough for UI scope because Phase 3 lazy-create persistence already preserves the conversation server-side.
   - Add `AC-003-003-003: New chat stops active streaming before opening an empty chat`.
     - Mock `sendChatMessage` to emit a token with `message_id: "assistant-1"` and never resolve.
     - Mock `stopChatMessage` to resolve.
     - Send a message, wait for `Stop` to be visible, click `New chat`.
     - Assert `stopChatMessage("assistant-1")` was called and the empty prompt is visible.
   - Add `AC-003-003-004: New chat keeps save-unavailable banner`.
     - Reuse the existing warning-event pattern from the AC-003-001-003 test.
     - After banner appears, click `New chat`.
     - Assert empty prompt is visible and the destructive alert still contains `"Saving is unavailable"` / `"will not persist"`.

6. **Add the New-chat affordance to `frontend/src/widgets/chat-panel/ui/ChatPanel.tsx`.**
   - Extend `ChatPanelContent` to read `startNewChat` from `session`.
   - Add a `Button` in the header, next to `StopGenerationButton`, with visible text `New chat`.
   - Use `type="button"` and `variant="outline"` to match existing shadcn button patterns.
   - Handler:
     ```tsx
     onClick={() => void startNewChat()}
     ```
   - Keep `StopGenerationButton` visible only while streaming; `New chat` stays available at all times.
   - Do not add delete controls or dialog work; T3.5 owns that.

7. **Update/extend `frontend/src/widgets/chat-panel/ui/ChatPanel.test.tsx` only if existing tests need explicit coverage for the header control.**
   - Prefer page-level tests for AC coverage.
   - If a snapshot/query expects a fixed header shape, update it narrowly.
   - Do not add duplicate behavioural tests already covered by `ChatPage.test.tsx` and `chatSession.test.tsx`.

8. **Run focused frontend tests while iterating.**
   - From repo root:
     ```powershell
     npm test -- chatSession ChatPage
     ```
   - Fix only failures caused by T3.4 changes.

9. **Run full frontend verification.**
   - From repo root:
     ```powershell
     npm test
     npm run lint
     npm run format:check
     ```
   - `npm run build` is not in T3.4 Verification, but run it if TypeScript errors are not fully exercised by tests/lint.

10. **Update task/progress notes after verification.**
   - Tick T3.4 `Verification` and `Task complete` only if `npm test` is green.
   - Append `.task/progress/PROGRESS.md` entry in full caveman style.
   - Mention:
     - `startNewChat` resets messages/conversation id/history.
     - In-flight stream calls `stopChatMessage(activeMessageId)` before reset.
     - `savingUnavailable` intentionally persists across new in-memory chats.
     - No delete UI was added; T3.5 owns that.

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
