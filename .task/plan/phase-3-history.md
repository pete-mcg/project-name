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

#### T3.6 — Detailed Plan
- [ ] **Confirm current E2E harness before editing.**
  - Read `frontend/playwright.config.ts`, `frontend/tests/e2e/global-setup.ts`, `frontend/tests/e2e/global-teardown.ts`, `frontend/tests/e2e/chat.spec.ts`, and `frontend/tests/e2e/ingestion.spec.ts`.
  - Preserve the current pattern: Playwright owns a clean Docker Compose project named `local-rag-e2e`, runs specs serially with one worker, and uses `http://localhost:5173` as `baseURL`.
  - Do not add new test frameworks, browser projects, or backend-only fixtures.

- [ ] **Write the failing Playwright spec first.**
  - Add `frontend/tests/e2e/history.spec.ts`.
  - Use the existing E2E fixture pattern:
    - Create a unique folder under repo `sample-docs` with `Date.now()` and `testInfo.workerIndex`.
    - Map it to the container path `/docs/sample/<fixtureId>`.
    - Write one deterministic `.txt` document with a unique subject string and enough repeated context for retrieval.
    - Clean the folder in `finally` with `rm(..., { recursive: true, force: true })`.
  - Name the test so it references all covered ACs:

    ```ts
    test("AC-003-001-001 AC-003-002-001 AC-003-002-002 AC-003-003-001 AC-003-003-002 AC-003-004-001 history golden path", async ({ page }, testInfo) => {
      // ...
    });
    ```

- [ ] **Seed a queryable document through the real UI.**
  - Navigate to `/settings`.
  - Add the unique folder via the existing "Add folder" dialog.
  - Click "Re-index".
  - Wait for "Indexed files: 1" and "Queryable documents: 1" or, if prior E2E specs may already have indexed documents in the same run, read the baseline queryable count first and assert it increments by one, matching `ingestion.spec.ts`.
  - This keeps the test full-stack and avoids direct DB/API setup.

- [ ] **Ask the first question and wait for persistence-worthy completion.**
  - Navigate to chat with the "Chat" nav button or `/chat`.
  - Fill the "Question" textarea with a unique first question, for example:

    ```ts
    const firstQuestion = `What does ${fixtureSubject} say about the local history archive?`;
    ```

  - Click "Send".
  - Wait for the "Stop" button to appear, then become hidden, as in `chat.spec.ts`.
  - Assert the `Messages` region has two `article` elements.
  - Assert article 0 contains the exact first question.
  - Assert article 1 contains expected subject text, using a case-insensitive regexp if the model wording varies.
  - Expand `Citation 1: <filename>.txt` and assert the citation panel shows the file name and a stable snippet from the fixture document.

- [ ] **Verify the conversation appears in history with title and timestamp.**
  - In `Conversation history`, find the row by accessible name or button label:

    ```ts
    const firstRow = page.getByRole("button", {
      name: new RegExp(`^Open conversation: ${escapeRegExp(firstQuestion.slice(0, 80))}`),
    });
    ```

  - Prefer exact visible text checks where possible:
    - title contains the first user question text, truncated only if the test question exceeds the backend's 80-char title cap.
    - timestamp text is present under the title; assert with a broad date/time regex or non-empty text from the row container rather than locale-specific full formatting.
  - Keep the first question under 80 chars if possible so the title assertion can be exact.

- [ ] **Start a new chat and assert it opens empty while preserving history.**
  - Click "New chat".
  - Assert the `Messages` region shows the empty prompt "Ask a question about your indexed documents." and has no `article` elements.
  - Assert the first conversation row remains visible in history.
  - This covers AC-003-003-001 and AC-003-003-002 without needing a second submitted chat.

- [ ] **Reopen the saved conversation and verify full detail.**
  - Click the first conversation row.
  - Assert `Messages` has two `article` elements again.
  - Assert the user question, assistant answer subject text, and citation marker render in order.
  - Expand the citation if needed and assert the source file/snippet render.
  - This covers AC-003-002-002 through the real `GET /conversations/{id}` UI flow.

- [ ] **Verify persistence across frontend reload.**
  - Call `await page.reload()`.
  - Wait for the history sidebar to finish loading.
  - Assert the first conversation row is still visible.
  - Open it and re-assert the two messages and citation.
  - This is the practical E2E check for AC-003-001-001 within the current harness. Do not restart Compose inside the spec; `global-setup.ts` owns stack lifecycle.

- [ ] **Delete the saved conversation through the confirm dialog.**
  - Click the row delete button:

    ```ts
    await page.getByRole("button", { name: `Delete conversation: ${firstQuestion}` }).click();
    ```

  - Assert the dialog title "Delete conversation?" is visible.
  - Click the dialog "Delete" action.
  - Assert the row is removed from history.
  - Optionally reload and assert the row is still absent, proving storage deletion through the real backend.
  - This covers AC-003-004-001.

- [ ] **Keep selectors robust and accessible.**
  - Use roles/labels already exposed by the UI:
    - nav buttons: "Chat", "Settings"
    - textarea label: "Question"
    - message region: `region` named "Messages"
    - history sidebar: `complementary`/`aside` named "Conversation history"
    - open row: `Open conversation: <title>`
    - delete row: `Delete conversation: <title>`
    - dialog buttons: "Cancel", "Delete"
  - Add a tiny local `escapeRegExp` helper only if a regex selector needs dynamic user text.
  - Do not change production UI solely for test selectors unless an accessibility gap blocks reliable selection.

- [ ] **Run the E2E spec and then the required verification.**
  - From `frontend/`, run the new spec first:

    ```powershell
    npx playwright test tests/e2e/history.spec.ts
    ```

  - Then run full Playwright:

    ```powershell
    npx playwright test
    ```

  - If Playwright uses the interactive `playwright-cli` skill/tool for diagnosis, spawn a subagent per the phase note to avoid context pollution.
  - If Docker or Playwright commands fail due sandbox/network/daemon permission, rerun with the required escalation instead of changing the test design.

- [ ] **Run normal frontend quality checks because this task touches frontend tests.**
  - From `frontend/`:

    ```powershell
    npm test
    npm run lint
    npm run format:check
    npm run build
    ```

  - Build may need escalation in this environment because prior sessions hit Vite/esbuild `Access is denied`.

- [ ] **Mark task completion only after verification passes.**
  - In this file, tick T3.6 verification and task complete only after `npx playwright test` passes.
  - Append `.task/progress/PROGRESS.md` with a T3.6 session note summarizing:
    - spec file added,
    - fixture strategy,
    - any selector compromises,
    - exact verification commands/results,
    - any compose/model timing gotchas.

---

## Phase 3 exit criteria

- All EPIC-003 AC covered by tests.
- Conversations survive `docker compose down && up`.
- E2E golden path passes.
