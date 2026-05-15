# Progress Notes

Progress ALWAYS written in full caveman.

Session notes are appended here after each agent session.
  - If you failed to implement the task, you should leave clues to your next agent to give them a head start.
  - If you completed the task successfully, you should make clear any key decisions you made that the next agent should be aware of, or if anything might be useful for their next task.

```markdown
# YYYY-MM-DD — Step [id] - Agent Session [id]

## What was done
<!-- Bullet list. What changed and why — not a file list. -->
- **{What changed}** — {Why}

## Key decisions
<!-- Decisions that a future agent needs to understand to avoid undoing this work. -->
- **{Decision}** — {Rationale}

## Handover notes
<!-- What the next agent needs to know. -->
- {Lessons learned, rabbit holes that the next agent should avoid or useful information for the next task to be complete}

---
```

# 2026-05-15 - T3.1 - Agent Session 23

## What was done
- **Migration 0004** - `conversations`, `messages`, `citations` tables. Messages `status` CHECK (`complete`/`stopped`/`errored`), `ordinal` for stable order. FK cascade for T3.2 delete.
- **Domain** - `domain/conversation.py` with `Conversation` + `PersistedMessage` (frozen, slots).
- **Port** - `application/ports/conversation_repository.py` defines `ConversationRepositoryPort` + `ConversationRepositoryError`.
- **Adapter** - `infrastructure/repositories/sqlite_conversation_repository.py`. Per-call `connect()`, `with conn:` tx, wrap all `sqlite3.Error` as `ConversationRepositoryError` (incl. connect failure).
- **Service** - `application/services/chat_persistence.py`. `ChatPersistenceSession` lazy-creates conv on first user save, `_disabled` flag flips on first failure (single warning contract).
- **Wiring** - `app.state.clock = SystemClock()` in lifespan. `deps.get_chat_persistence_factory` returns `(conversation_id|None) -> ChatPersistenceSession`.
- **Route** - `create_chat_message` opens session + saves user msg before stream. `_stream_chat` emits `warning saving_unavailable` first if disabled, accumulates `partial_answer`, persists assistant on each terminal branch (`complete` / `stopped` / `errored`).
- **Schema** - `ChatWarningEventPayload` added.
- **Tests** - 5 unit (`test_chat_persistence`), 5 integration (`test_sqlite_conversation_repository`), 4 new in `test_chat_api` (AC-003-001-001/002/002-existing/003), 1 contract (warning SSE).

## Key decisions
- **`session` kwarg optional on `_stream_chat`** - default `None`. Preserves existing stop test which calls `_stream_chat` directly without going through DI. Route always passes a real session.
- **Wrap connect-level errors too** - adapter try wraps both `_connect()` and the body so a broken connect surfaces as `ConversationRepositoryError`, not raw `sqlite3.Error`.
- **`UPDATE conversations rowcount == 0` raises IntegrityError** - protects against append-to-missing-conversation when FK enforcement timing varies; FK violation usually fires first anyway.
- **`citation_index` 1-based** - matches existing SSE order from T2.5.
- **No `conversation_id` returned to client yet** - T3.2/T3.3 will surface it. T3.1 test discovers id via SQL.
- **Schema diverged from plan slightly** - added `source_path`, `chunk_id` columns on citations (mirror `Citation` entity). Plan only listed `source_filename`, `snippet`, `ordinal`. Extra columns needed so T3.3 UI can render same citation shape as live stream.

## Handover notes
- Verify: `uv run pytest` 141/141 green, `uv run ruff check src tests` clean, `uv run ruff format --check src tests` clean. No frontend changes.
- **Manual smoke passed** - Rebuilt stale backend image first with `docker compose -f docker/docker-compose.yml up -d --build` because plain `task up` reused old image without T3.1 tables. Existing `/docs/sample` folder + 2 indexed docs used. POST `/api/chat/messages` via frontend proxy with `"What does alpha mean in finance?"` streamed tokens, citation for `alpha.txt`, and `done complete`. Then `task down` -> `task up` -> DB query showed persisted rows: `(0, user, complete, question)` + `(1, assistant, complete, answer)` and citation row `(1, alpha.txt, snippet)`.
- **DB query gotcha** - backend image has no `sqlite3` CLI. Use Python stdlib inside container instead: `docker compose -f docker/docker-compose.yml exec backend python -c "... sqlite3.connect('/data/app.db') ..."`.
- **Frontend contract** - `frontend/src/shared/api/chat.ts` already parses `warning` events from T2.4. No code change in T3.1. T3.3 owns the banner UI.
- **T3.2 next** - extend port with `list` / `get_detail` / `delete`. New tables already FK-cascade. `citation_index` provides stable ordering for the detail endpoint.
- **Existing-conversation append test gotcha** - route does not return `conversation_id` yet; test had to read it from SQLite. T3.2 should add it to the response shape so frontend can chain turns.

---

# 2026-05-15 - T3.2 - Agent Session 24

## What was done
- **History API** - added `GET /conversations`, `GET /conversations/{id}`, `DELETE /conversations/{id}`. List sort by latest msg desc. Detail returns ordered msgs + citations. Delete cascades via FK.
- **Repo read/delete** - SQLite repo list/detail/delete added. Title = first user msg, whitespace normalized, 80-char cap with `...`. No-user conv excluded.
- **Domain/use cases** - `ConversationSummary`, `ConversationDetail`, `ListConversations`, `GetConversation`, `DeleteConversation` added. API still depend on app layer.
- **Error paths** - missing conv => 404 `conversation_not_found`. unreadable detail => 500 `conversation_cannot_be_loaded`. delete fail => 500 `conversation_delete_failed`.
- **Chat contract** - first empty `token` event emits `conversation_id` when save ok. Omit when save unavailable. Later token events omit it.
- **Frontend contract** - `shared/api/conversations.ts` added with Zod schemas + list/get/delete client. `ChatTokenEventPayloadSchema` accepts optional/null `conversation_id`.
- **Tests** - repo/API/frontend contract tests added. T3.2 plan boxes ticked.

## Key decisions
- **Title limit = 80** - if normalized title >80 chars, use first 77 + `...`. Empty normalized title => `"(untitled)"`.
- **Delete missing = 404 at API** - repo returns `False`; route maps to missing resource.
- **One repo conn per method** - keep T3.1 pattern. Wrap SQLite/parse errors in repo errors.
- **Citation order** - detail uses `citation_index ASC`, preserving persisted stream order.
- **No UI** - only frontend shared API contract changed. T3.3 owns widgets/banner.

## Handover notes
- Verify passed: `uv run pytest backend/tests` 153/153, `uv run ruff check backend/src backend/tests`, `uv run ruff format --check backend/src backend/tests`, `npm test` 75/75, `npm run lint`, `npm run format:check`.
- `task compose-smoke` passed after escalation. First curl got transient `Empty reply from server`, retry returned `{"status":"ok"}`, then stack tore down clean.
- `git status` needs `-c safe.directory=C:/Users/petemcg/Downloads/repos/local-rag` or global safe.directory due dubious ownership.
- T3.3 can use `conversation_id` from first token to keep sending follow-up turns into same saved conv.

---

# 2026-05-15 - T3.3 - Agent Session 25

## What was done
- **Conversation mapper** - `entities/conversation` add. Detail API msgs map to `ChatMessage[]`, with `errored` -> `error` and citations kept.
- **Chat session history load** - `useChatSession` now tracks `conversationId`, loads saved conv detail, sends follow-up `conversation_id`, captures first token id, and sets `savingUnavailable` on `warning saving_unavailable`.
- **History sidebar** - `widgets/history-sidebar` add. Lists saved conv titles + latest timestamps, uses shadcn `Empty`, keeps per-row load errors inline.
- **Chat page composition** - `ChatPage` owns session + history state, lists convs on mount, opens detail into chat panel, shows save-unavailable banner.
- **Chat panel control** - `ChatPanel` accepts optional session from page while keeping self-owned session for existing tests.

## Key decisions
- **Token payload optional `conversation_id`** - Zod schema keeps field optional. Backend only sends it on first empty token when save works; older tests/events can omit it.
- **No new-chat/delete controls** - T3.4/T3.5 own those. Sidebar only opens convs.
- **Row error fixed copy** - UI always includes `Conversation cannot be loaded` so AC text stable, even if backend detail differs.
- **shadcn Empty added** - Empty state uses registry component; `Alert`/`Button` already existed.

## Handover notes
- Verify passed: `npm test` 90/90, `npm run lint`, `npm run format:check`, `npm run build` (build needed escalation due esbuild sandbox access denied).
- Manual compose passed after rebuild: initial `task up` used stale image and `/conversations` 404; `docker compose -f docker/docker-compose.yml up -d --build` fixed. `/api/health` ok, `/api/conversations` showed saved alpha conv, detail endpoint returned user/assistant/citation, `/chat` returned 200. `task down` passed with escalation.
- T3.4 next can use `chatSession.conversationId`, `loadConversation`, and save-unavailable flag. It must add reset/new-chat semantics itself.

---

# 2026-05-15 - T3.4 - Agent Session 26

## What was done
- **New chat hook** - `startNewChat` add. Clears msgs/input/conv id/active id. Next req history = `[]`.
- **Active stream reset** - `activeMessageId` exists -> call `stopChatMessage(activeMessageId)` before reset. Prior partial stays backend-owned.
- **Save warning carry** - `savingUnavailable` survives reset. In-memory new chat keeps banner.
- **Header action** - shadcn `Button` `New chat` add beside Stop. Always visible. No delete UI.
- **Tests** - hook + page AC tests for reset, history preserve, stream stop, save-unavailable banner.
- **Plan boxes** - T3.4 verification + task complete ticked.

## Key decisions
- **Reset local only** - no history list mutation. Saved prior conv remains sidebar/server-owned.
- **Stop before clear** - preserves T2.3/T3.1 partial-save path; UI triggers stop then blank view.
- **Banner sticky** - storage outage = app/session state, not per-chat state.
- **No T3.5 bleed** - no delete controls/dialog.

## Handover notes
- Verify passed: `npm test` 97/97, `npm run lint`, `npm run format:check`, `npm run build`.
- Build first failed in sandbox: Vite/esbuild `Access is denied` resolving `vite.config.ts`; escalated run passed.
- Page tests use `getByRole("textbox", { name: /^Question$/ })`; sidebar rows contain "question", so broad label regex can collide.

---

# 2026-05-15 - T3.5 - Agent Session 27

## What was done
- **Sidebar delete UI** - row `Trash2Icon` -> shadcn `AlertDialog`. Cancel -> row stays. Confirm -> page delete handler.
- **Page delete flow** - `ChatPage` calls `deleteConversation(id)`. Success -> drop summary, clear row err, reset chat if selected row deleted.
- **Delete fail banner** - API fail -> row stays + destructive `Alert` with backend reason.
- **Tests** - `HistorySidebar` cancel/confirm. `ChatPage` success/fail API mutation.
- **Plan boxes** - T3.5 verify + complete + detailed-plan boxes ticked.

## Key decisions
- **Manual `AlertDialog` add** - CLI prompt wanted overwrite `button.tsx`; used CLI `--view` output for `alert-dialog.tsx`, no local button overwrite.
- **Page owns mutation** - `HistorySidebar` emits `onDeleteConversation(id)` only. API stays in `pages/chat`.
- **Selected delete resets chat** - use existing `chatSession.startNewChat()`. Deleted conv gone from view; active stream stop follows T3.4.

## Handover notes
- Verify pass: `npm test -- history-sidebar`, `npm test -- ChatPage`, `npm test` 101/101, `npm run lint`, `npm run format:check`, `npm run build`, `task compose-smoke`.
- Build needs escalation in sandbox. Same Vite/esbuild `Access is denied` as T3.4.
- `task compose-smoke`: first curl `Empty reply from server`; retry -> `{"status":"ok"}`; task exit 0.

---

# 2026-05-15 - T3.6 - Agent Session 28

## What was done
- **History E2E spec** - `frontend/tests/e2e/history.spec.ts` add. Full UI path: seed doc -> index -> ask -> history row -> new chat empty -> reopen -> reload persists -> delete -> reload absent.
- **History refresh fix** - `ChatPage` reloads conv list after saved chat completes. E2E red found stale sidebar after first Q+A.
- **Regression test** - `ChatPage` test covers refresh after new saved conv completes.
- **Plan boxes** - T3.6 verification + task complete ticked.

## Key decisions
- **Fixture via real UI** - no DB/API seed. Unique `sample-docs/e2e-history-*` folder, mapped to `/docs/sample/<id>`, deleted in `finally`.
- **Accessible selectors only** - roles/labels: `Conversation history`, `Open conversation: <title>`, `Delete conversation: <title>`, `Messages`, `Citation 1: <file>`.
- **Reload persistence check** - use `page.reload()`, not Compose restart. Harness owns Compose lifecycle.
- **PROGRESS update timing** - task-execute said no progress write; user later asked, so note appended.

## Handover notes
- Verify pass: `npx playwright test tests/e2e/history.spec.ts` 1/1, `npx playwright test` 3/3, `npm test` 102/102, `npm run lint`, `npm run format:check`, `npm run build`.
- Build first sandbox fail: Vite/esbuild `Access is denied`; escalated build passed.
- First E2E run failed as intended: sidebar stale after save. Fixed with post-stream history refresh.
- E2E startup slow: Ollama model pull took ~10-15 min. After pull, specs ran fast.
- Backend checks skipped per user.
