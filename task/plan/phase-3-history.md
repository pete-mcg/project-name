# Phase 3 — Conversation History (EPIC-003)

**Goal:** Auto-persist conversations to SQLite, let the user browse, open, delete past chats, and start fresh ones. Handle the unhappy path where local storage is unavailable.

**Phase entry:** Phase 2 complete; chat works end-to-end in memory.

**Phase exit:** Conversations survive restarts, can be browsed/opened/deleted, with appropriate empty and error states. Phase ends with a Playwright golden-path test.

---

### T3.1 — Conversation persistence schema, repository, auto-save (US-003-001)
- **User stories covered:** US-003-001
- **Acceptance criteria covered:** AC-003-001-001, AC-003-001-002, AC-003-001-003
- **Depends on:** T0.5, T2.2
- **Inputs:** chat endpoint emits structured assistant messages + citations.
- **Outputs:**
  - SQLite migration creating `conversations`, `messages`, and `citations` tables. Conversation has id, created-at, last-message-at. Message has id, conversation_id, role (user/assistant), content (text accumulated as it streamed), created-at, status (complete/stopped/errored). Citation has message_id, source_filename, snippet, ordinal.
  - Application repository port + SQLite implementation.
  - Chat endpoint behaviour change: when a `conversation_id` is supplied, append; when absent, create a new conversation **lazily on first persisted message** so that an opened-but-empty chat session is NOT saved (AC-003-001-002).
  - Auto-save semantics: the user message is persisted at request-receive time; the assistant message is persisted on each terminal event (`done`, `stopped`, `error`) — progressive token-by-token persistence is **not** required and should not be implemented. Stopped or errored streams leave the partial assistant content saved with the appropriate status (cross-references AC-002-002-002/003, AC-003-003-003).
  - Write-failure handling: if SQLite cannot be written to, the chat still functions in-memory for the session and the API emits a single `warning` event with code `saving_unavailable` (per conventions §8) at the start of the stream. The stream then proceeds normally; no further save attempts are made for the rest of that stream. (AC-003-001-003)
- **TDD notes:**
  - Integration tests against a real temp SQLite:
    - Full Q+A round-trip persists user message, assistant message, and citations in order.
    - An opened conversation with zero messages persisted writes no row.
    - Stopped stream persists the partial assistant message with status=`stopped`.
    - Simulated write-failure (e.g. read-only DB file) produces the "saving unavailable" error event and the stream still completes from the model's side.
- **Verification:** Tests green; manual: chat, restart compose, see the row in SQLite.
- **Out of scope:** UI (T3.3 onward).

---

### T3.2 — Conversation list, open, delete API (US-003-002, US-003-004)
- **User stories covered:** US-003-002, US-003-004
- **Acceptance criteria covered:** AC-003-002-001, AC-003-002-002, AC-003-002-004 (unreadable conversation), AC-003-004-001, AC-003-004-003 (deletion failure)
- **Depends on:** T3.1
- **Inputs:** populated SQLite schema.
- **Outputs:**
  - `GET /conversations` returning a list sorted by `last_message_at desc`, each with `id`, a `title` field (the **text of the first user question**, truncated to a reasonable single-line length — implementer chooses the limit and documents it), and the **timestamp of the most recent message** (AC-003-002-001). A conversation whose first user message has not been persisted (write-failure case) is not returned by this endpoint, since per T3.1 it has no persisted row.
  - `GET /conversations/{id}` returning the full ordered list of messages including citations (AC-003-002-002). When the row exists in the index but its detail cannot be loaded (corrupt JSON in a column, missing referenced row, etc.) the endpoint returns a structured 4xx/5xx with a "conversation cannot be loaded" message; the list endpoint still works (AC-003-002-004).
  - `DELETE /conversations/{id}` removes the conversation and its messages/citations transactionally. If the deletion fails at the storage layer, returns an error so the UI can show a banner (AC-003-004-003).
- **TDD notes:**
  - Integration tests covering all five ACs above. For AC-003-002-004 and AC-003-004-003, simulate failures by either corrupting a row pre-test or by injecting a failing repository fake at the route level.
- **Verification:** Tests green.
- **Out of scope:** UI.

---

### T3.3 — History sidebar, open-conversation flow, empty state, save-unavailable banner (US-003-002, US-003-001 UI)
- **User stories covered:** US-003-002, US-003-001 (UI half)
- **Acceptance criteria covered:** AC-003-002-001 (UI), AC-003-002-002 (UI), AC-003-002-003 (empty state), AC-003-002-004 (UI error), AC-003-001-003 (UI banner)
- **Depends on:** T3.2
- **Inputs:** conversation list + detail endpoints.
- **Outputs:**
  - `widgets/history-sidebar/` listing conversations: title from the first user question, timestamp of latest message.
  - Click → opens that conversation in the chat panel (the chat-panel from Phase 2 now accepts a loaded conversation).
  - Empty-state component when the list is empty: "no saved conversations — start a new chat" (AC-003-002-003).
  - Inline error in the sidebar row when the detail fetch fails for a specific conversation; the rest of the list remains usable (AC-003-002-004).
  - A top-level banner when the backend emits a `warning` event with code `saving_unavailable` so the user knows the session won't persist (AC-003-001-003).
- **TDD notes:**
  - Vitest tests for: list renders, open-flow loads messages + citations into the chat panel, empty state renders, per-row load error renders without breaking the list, save-unavailable banner renders on receiving the error event.
- **Verification:** `npm test` green; manual against compose.
- **Out of scope:** new-chat action (T3.4), delete (T3.5).

---

### T3.4 — New-chat action (US-003-003)
- **User stories covered:** US-003-003
- **Acceptance criteria covered:** AC-003-003-001, AC-003-003-002, AC-003-003-003, AC-003-003-004
- **Depends on:** T3.1, T3.3, T2.3
- **Inputs:** chat panel, stop endpoint, save-unavailable signal.
- **Outputs:**
  - "New chat" affordance in the app shell.
  - Clicking it:
    - Opens a fresh empty conversation with no prior context (AC-003-003-001).
    - Preserves any prior conversation that already has at least one message in the history list (AC-003-003-002) — this is already covered by Phase 3's lazy-create rule; verify the UI doesn't accidentally erase.
    - If a stream is in flight, **calls the stop endpoint** for the active message, ensuring the partial answer is preserved on the prior conversation (AC-003-003-003).
    - If the save-unavailable banner is up, the new chat opens as in-memory only and the banner remains (AC-003-003-004).
- **TDD notes:**
  - Vitest tests covering each AC by driving the app with mocked API client + SSE source.
- **Verification:** `npm test` green.
- **Out of scope:** delete (T3.5).

---

### T3.5 — Delete conversation with confirm dialog & error banner (US-003-004)
- **User stories covered:** US-003-004
- **Acceptance criteria covered:** AC-003-004-001 (UI), AC-003-004-002 (cancel), AC-003-004-003 (failure)
- **Depends on:** T3.3, T3.2
- **Inputs:** delete endpoint.
- **Outputs:**
  - Per-row delete action in the sidebar opening a shadcn confirm dialog.
  - Confirm → calls `DELETE /conversations/{id}`, removes the row on success.
  - Cancel → row unchanged (AC-003-004-002).
  - On failure → row stays + error banner shows the failure reason (AC-003-004-003).
- **TDD notes:**
  - Vitest tests for confirm/cancel/failure paths driving the dialog.
- **Verification:** `npm test` green; manual against compose.
- **Out of scope:** none beyond this task.

---

### T3.6 — E2E golden-path for history (Playwright)
- **User stories covered:** EPIC-003 as a whole
- **Acceptance criteria covered:** integration of AC-003-001-001, AC-003-002-001/002, AC-003-003-001/002, AC-003-004-001
- **Depends on:** T3.1 – T3.5
- **Inputs:** complete history slice on top of Phase 2.
- **Outputs:**
  - Playwright spec that asks one question, starts a new chat, returns to the first conversation via the sidebar, confirms its messages render, deletes it, confirms it disappears.
- **TDD notes:** Spec-first.
- **Verification:** `npx playwright test` green.
- **Out of scope:** edge-case E2E.

---

## Phase 3 exit criteria

- All EPIC-003 acceptance criteria covered by tests.
- Conversations survive `docker compose down && up`.
- E2E golden path passes.
