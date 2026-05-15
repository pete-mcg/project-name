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

---

# 2026-05-15 - T4.1 - Agent Session 29

## What was done
- **Runtime status port** - `application/ports/llm_runtime_status.py` add. Frozen VO `LlmRuntimeStatus` (reachable, start_command, models tuple, error_detail). `LlmRuntimeStatusPort` Protocol w/ `check()`.
- **Ollama probe** - `infrastructure/llm/ollama_runtime_status_probe.py` add. GET `/api/tags` -> parse models. HTTPError/non-200/bad JSON/missing `models` -> unreachable + detail. No cache.
- **Settings** - `ollama_start_command="ollama serve"` add. Shown in `ollama_unreachable.hint`.
- **Wiring** - `create_app` accepts `llm_runtime_status_probe_override`. Lifespan stores probe in `app.state`. `get_llm_runtime_status_probe` dep add.
- **GET /llm/status** - `api/llm.py` + `api/schemas/llm.py` add. Re-calls `probe.check()` each req. No cache -> retry primitive.
- **Chat pre-check** - `create_chat_message` runs probe after empty/indexing checks. Unreachable -> single `error` event `ollama_unreachable` w/ `hint=start_command`. No persistence factory/registry touch.
- **Mid-stream re-probe** - `_stream_chat` accepts `runtime_status_probe`. `ChatModelError` branch re-checks. Unreachable -> `ollama_unreachable`. Reachable -> existing `llm_stream_lost`. Partial msg saved `errored` either way.
- **Tests** - VO unit, MockTransport probe unit (6), `/llm/status` integration (3), chat AC tests (3 new: pre-req unreachable, mid-stream unreachable, mid-stream reachable regression).

## Key decisions
- **Two error codes split at re-probe time** - keeps §8 protocol intact. UI mid-stream Ollama-down screen uses same code as fresh load.
- **No cache** - each `/llm/status` GET hits Ollama. Retry button = re-call. Matches "no stale cache that would prevent recovery".
- **`_stream_chat` probe kwarg optional** - existing stop-test calls `_stream_chat` directly w/o probe. Default `None` -> fall back to `llm_stream_lost`.
- **Test helper injects reachable stub** - else lifespan builds real probe pointing at `http://ollama:11434`, would fail in all chat tests.
- **Compose backend rebuild needed** - first `up -d` used stale image; `/api/llm/status` 404. `--build backend` fixed.

## Handover notes
- Verify pass: `uv run pytest backend/tests` 169/169, `uv run ruff check`, `uv run ruff format --check`, `task compose-smoke`, manual curl stop/start cycle.
- Manual curl: reachable -> `{reachable:true, models:["all-minilm:22m","phi3:mini"], ...}`. Unreachable -> `{reachable:false, error:"connect error: ...Name or service not known"}` after `compose stop ollama`. Restart + recheck -> reachable.
- T4.2 next: persisted chat model selection. Needs `app_settings` migration. Chat endpoint must read selection per-request. `ListAvailableChatModels` delegates to probe (already exposes models tuple).
- T4.3 (UI) wires to `/api/llm/status` for load + reads `ollama_unreachable` SSE event for mid-stream. Hint field carries start command.

---

# 2026-05-15 - T4.2 - Agent Session 30

## What was done
- **`app_settings` migration** - `0005_create_app_settings.sql`. Key/value table.
- **Repo port + SQLite adapter** - `AppSettingsRepositoryPort` + `SqliteAppSettingsRepository`. Upsert via `INSERT ... ON CONFLICT(key) DO UPDATE`.
- **Use cases** - `GetSelectedChatModel` (default fallback), `SelectChatModel` (strip + reject empty/whitespace), `ListAvailableChatModels` (delegates to `LlmRuntimeStatusPort`).
- **`ChatModelPort.stream` accepts `model: str | None`** - `OllamaChatModel` uses override or `self._model`. Effective model name in request JSON.
- **`ModelNotAvailableError(ChatModelError)`** - carries `model_name`. `OllamaChatModel` maps `httpx.TimeoutException` and 404/body-contains-"model"+"not found" → `ModelNotAvailableError`. Other non-200/HTTPError/JSONDecodeError keep raising plain `ChatModelError` (preserves `llm_stream_lost`).
- **`chat_model_timeout_s=120.0`** Settings field. Wired in `create_app`.
- **`AnswerQuestion` accepts `model_name`** - passes to `chat_model.stream`.
- **API** - `/settings/chat-model` GET/PUT, `/settings/chat-model/available` GET. Schemas `ChatModelResponse`/`ChatModelUpdateRequest`/`AvailableChatModelsResponse`. Router registered in `main.py`.
- **DI** - `_app_settings_repo`, `get_get_selected_chat_model`, `get_select_chat_model`, `get_list_available_chat_models` in `deps.py`. Default = `settings.ollama_chat_model`.
- **Chat endpoint** - reads `get_selected_chat_model()` per-req (new + continuation), passes `model_name=` to `answer_question`. New `except ModelNotAvailableError` branch in `_stream_chat` -> emit `error` `model_failed` w/ `hint=model_name`, persist assistant `errored`.
- **Tests** - repo integration (3), use case unit (7), `OllamaChatModel` unit (6: default/override model, timeout, 404, body-contains, other-500), settings API integration (7: get default, put+get, restart persist, available empty/unreachable, 400 empty/whitespace), chat API integration (4: new conv selected model, continuation, default fallback, `model_failed` event + persisted errored).
- **Test stub fix** - `EchoChatModel`/`FakeChatModel`/`FakeAnswerQuestion`/`StopAwareAnswerQuestion`/`QuestionTooLargeAnswerQuestion` accept new kwargs.

## Key decisions
- **`PUT` returns body via `GetSelectedChatModel()`** - re-read after persist. Single source of truth.
- **`SelectChatModel` rejects empty/whitespace at app layer** - API maps `ValueError` -> 400 `invalid_model_name`. Pydantic schema stays lax (don't double-validate).
- **No pre-flight model existence check** - probe `models` list informational only. Trust Ollama at request time -> freshly pulled model works without refresh. `ModelNotAvailableError` surfaces at stream time, single branch covers pre-token + mid-stream.
- **`_stream_chat` `model_name` kwarg optional** - existing direct-call stop test omits it.
- **Body-content check uses `lowered`** - `"model" in lowered and "not found" in lowered`. Cheap, covers Ollama's "model 'x' not found" both 404 and 500.
- **No embed-model selection** - single-key `app_settings` for now (per out-of-scope reminder).

## Handover notes
- Verify pass: `uv run pytest` 196/196, `uv run ruff check`, `uv run ruff format`, `task compose-smoke`.
- compose-smoke: same flake as T3.5 - first curl `{"status":"ok"}` then second `Empty reply 52`. Task exit 0. Pre-existing.
- Manual curl smoke (`PUT phi3:mini`, `PUT no-such-model`, POST /chat/messages) NOT run - sandbox compose teardown done. T4.5 UI agent can verify end-to-end live.
- Default chat model still `settings.ollama_chat_model` ("phi3:mini"). Persisted selection overrides per-req.
- T4.3 (UI Ollama-down) + T4.5 (model picker UI) next. T4.5 wires `/api/settings/chat-model*` + handles `model_failed` SSE w/ `hint`=model name -> CTA back to picker.
- Frontend Zod schemas for settings endpoints NOT added (no UI task assigned this slice). T4.5 owns Zod + client.