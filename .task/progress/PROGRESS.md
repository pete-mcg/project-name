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

---

# 2026-05-15 - T4.3 - Agent Session 31

## What was done
- **`llmStatus` client** - `shared/api/llmStatus.ts` + Zod schema mirror `api/schemas/llm.py`. `LlmStatusApiError` on non-200. Barrel export.
- **Widget** - `widgets/ollama-unreachable/OllamaUnreachableScreen.tsx`. shadcn `Alert` destructive + `AlertTitle` "Ollama is not reachable" + `<code>{startCommand}` block + opt `errorDetail` line + `Button` `aria-label="Retry connection"`. `aria-live="assertive"`.
- **`useChatSession` opt callback** - `{ onOllamaUnreachable?(hint) }`. Fires in `onEvent` when `error.code === "ollama_unreachable"`, `hint ?? "ollama serve"`. Reducer untouched -> prior msgs survive (only streaming assistant flips to `error`).
- **`ChatPage` wire** - mount `useEffect` calls `fetchLlmStatus`; `reachable:false` -> set surface state. Retry handler re-probes; reachable -> dismiss. Screen rendered ABOVE grid so `ChatPanel`+`HistorySidebar` stay mounted -> history preserved.
- **Tests** - 3 client, 4 widget, 3 ChatPage AC (load/retry/mid-stream), 2 chatSession (cb + history preserve). 114/114 green.

## Key decisions
- **Callback over reducer field** - keeps `chatSession` UI-agnostic, page owns surface state. Matches detailed-plan option (A).
- **Screen as overlay, not replace** - `ChatPanel` MUST stay mounted for AC-004-002-003 (history preservation). Render screen in `m-4 mb-0` block above existing grid.
- **Test selector fix** - `findByText(/Ollama is not reachable/i)` collided w/ assistant inline error msg ("Ollama is not reachable."). Used `findByText("ollama serve")` + retry button role; unique to widget.
- **`hint` fallback** - backend should always send hint, but `?? "ollama serve"` keeps UI safe if missing.
- **Backend `/llm/status` failure left to silently swallow** - per detailed plan, network/backend-down opening app is out of scope for this AC.

## Handover notes
- Verify pass: `npm test` 114/114, `npm run lint`, `npm run format:check`, `npm run build`, `task up`, manual curl unreachable/reachable cycle, Playwright UI verify (subagent) both manual checks PASS.
- **Compose gotcha** - frontend container served pre-T4.3 bundle on first `task up`. Subagent had to `docker compose ... up -d --build frontend` to rebuild before UI checks worked. Future UI agents: `--build frontend` after FE changes OR add bind-mount/rebuild-on-up to compose.
- **Detailed plan Step 7 mid-stream manual** left unticked - covered by AC-004-002-003 vitest. Real-browser walk-through optional.
- T4.4 next - no-folders empty state + corrupt-folder-config recovery. UI only; backend recoveryFailed signal already wired in T1.1.
- T4.5 (model picker UI) will need Zod schemas for `/settings/chat-model*` endpoints (T4.2 left them unshipped per its handover).
- Compose left running w/ ollama up after manual checks. `task down` if next agent needs clean slate.

---

# 2026-05-15 - T4.4 - Agent Session 32

## What was done
- **No-folders empty widget** - shadcn `Empty` + `Alert` + `Button`. CTA opens existing `AddFolderDialog`.
- **Chat page folder gate** - `ChatPage` calls `listFolders()` on mount. Zero folders -> setup empty state replaces history + chat grid. Add success pushes folder into state -> chat returns.
- **Recovery notice** - `recoveryFailed:true` shows destructive status alert above empty state.
- **Tests** - widget tests + ChatPage AC tests for first-run empty, last-folder removed return, corrupt config notice. App test default mock now has one folder.
- **Plan boxes** - T4.4 verify + task complete ticked.

## Key decisions
- **Use `Empty` component** - shadcn rule says empty states use `Empty`, not custom card.
- **Hide whole chat grid** - sidebar + chat panel both gone when no folders. Matches "single primary button" AC.
- **Folder fetch null = loading** - render nothing briefly until `listFolders()` resolves. Tests now await chat controls.
- **No PROGRESS until user asked** - task-execute rule said wait. User then asked, so note appended.

## Handover notes
- Verify pass: `npm test` 120/120, `npm run lint`, `npm run format:check`, escalated `npm run build`.
- Manual pass: rebuilt frontend container, wiped folders -> empty state + Add folder dialog visible. Corrupt `folders.added_at` -> recovery notice + empty state visible.
- Backend checks skipped per user after abort. `uv run ruff check .` and `uv run ruff format --check .` already passed before skip; `uv run pytest` was aborted.
- Compose left up. DB folders table cleaned empty after manual corrupt check.
- T4.5 trap: ChatPage/App tests need default `listFolders` mock with >=1 folder when asserting chat panel.

---

# 2026-05-15 - T4.5 - Agent Session 33

## What was done
- **Chat model API client** - `shared/api/chatModel.ts` add. Zod schemas + GET/PUT/available fns. Structured `ChatModelApiError` pulls `detail.code`.
- **Picker feature** - `features/select-chat-model` add. Hook loads available+selected. UI handles loading/ready/no-models/unreachable/error.
- **Settings mount** - picker section add at `#chat-model-picker`. Select calls PUT, selected value updates. Hash scroll on ready.
- **Chat error metadata** - `ChatMessage` gains `errorCode`/`errorHint`. Reducer copies SSE `error.code` + `hint`.
- **Model-failed CTA** - assistant error bubble gets "Choose a different model" button for `model_failed`. Pushes `/settings#chat-model-picker` + dispatches `popstate`.
- **Tests** - API client, hook, picker UI, settings AC, reducer metadata, chat CTA.
- **Plan boxes** - T4.5 verify + task complete ticked.

## Key decisions
- **Native `<select>`** - kept plan/YAGNI. shadcn `Label`, `Alert`, `Button` only. No new component dep.
- **Deep-link nav** - no router lib. `pushState` + manual `popstate` matches app route listener.
- **Empty instructions source** - picker uses `/settings/chat-model/available.start_command`; no extra `/llm/status` call.
- **No upfront model validity check** - backend allows invalid name, chat stream emits `model_failed`; UI CTA handles recovery.

## Handover notes
- Verify pass: `npm test` 139/139, `npm run lint`, `npm run format:check`, escalated `npm run build`.
- Manual compose pass: `/api/settings/chat-model/available` shows `all-minilm:22m`,`phi3:mini`; PUT persists; seeded `/docs/sample`, indexed 2 docs; invalid `no-such-model` chat emits `model_failed` with `hint:"no-such-model"`; reset selected model to `phi3:mini`.
- Build sandbox fail expected: Vite/esbuild `Access is denied`; escalation passed.
- `oxfmt` touched line endings/status noise in unrelated FE files, but actual diff limited to T4.5 files plus `.gitignore` build-artifact ignore change.

---

# 2026-05-15 - T4.6 - Agent Session 34

## What was done
- **Setup/error E2E** - `00-setup-and-errors.spec.ts` add. Flow: no folders -> Add folder dialog -> index -> pick `phi3:mini` -> backend unreachable -> Retry -> chat resumes.
- **Ollama-down fixture** - compose override points backend `LOCAL_RAG_OLLAMA_BASE_URL` at `http://127.0.0.1:1`.
- **Backend restart helper** - recreate backend only, with/without override, then poll `/api/health`.
- **Suite-state fix** - `chat.spec.ts` queryable count now baseline+deltas. T4.6 runs first and leaves indexed doc, so old exact `1` broke full sweep.
- **Plan boxes** - T4.6 verify + task complete ticked.

## Key decisions
- **`00-` prefix** - spec runs before older E2E specs so first-run no-folder AC valid.
- **No docker socket in test** - env override + backend recreate only. Matches plan, avoids stopping Ollama container.
- **Unique T4.6 doc topic** - used Orin/brass compass, not Zog, to reduce retrieval collision with later chat spec.
- **Best-effort restore** - `finally` calls reachable backend recreate, then deletes host fixture folder.

## Handover notes
- Verify pass: `npx playwright test --list`, isolated `npx playwright test 00-setup-and-errors.spec.ts`, full `npx playwright test` 4/4, `npm test` 139/139, `npm run lint`, `npm run format:check`.
- First E2E run sandbox fail: Docker pipe access denied. Escalated run needed.
- First escalated run hit fixed container-name conflict with regular compose stack. Ran `task down`, then E2E worked.
- Full sweep initially failed in `chat.spec.ts`: expected `Queryable documents: 1`, saw `2` because T4.6 indexed prior doc. Fixed via baseline count.
- `PROGRESS.md` update done only after user request, per task-execute rule.
