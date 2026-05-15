# Phase 4 — Local Model Setup & Empty States (EPIC-004)

**Goal:** Make Ollama failure modes legible, let the user choose which local model to use, ensure the first-run / no-folders experience is unambiguous.

**Phase entry:** Phases 0–3 complete. App uses a hardcoded `phi3:mini` / `all-minilm:22m` until this phase.

**Phase exit:** Users can pick from available local models, receive clear errors when Ollama is unreachable, and see the right empty state when no folders are configured. Phase ends with a Playwright golden-path test.

> You have access to the `shadcn` skill, which you should use for `shacn` tasks.
> You have access to the `playwright-cli` skill, which you should use for `playwright` tasks. You must spawn a subagent if using this `playwright` tool, to avoid context pollution.

---

### T4.1 — Ollama reachability & health endpoint (US-004-002)
- **User stories covered:**
  - US-004-002 — As a privacy-minded individual, I want the app to tell me clearly when my local model is not running, so that I can fix it without confusion.
- **Acceptance criteria covered:**
  - AC-004-002-001 (unhappy_path, backend half) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - AC-004-002-002 (happy_path) — Given the local model service was unreachable and I have now started it, when I retry from the error screen, then the connection is re-established and chatting works normally.
  - AC-004-002-003 (edge_case, backend half) — Given the local model becomes unreachable mid-conversation, when I send my next message, then I see the same clear error and my conversation history is preserved.
- **Depends on:** T0.5
- **Inputs:** Ollama service running in compose.
- **Outputs:**
  - Application port `LlmRuntimeStatus` + infra adapter that pings Ollama and returns a structured status: `reachable | unreachable`, optional error detail, and (when reachable) the list of installed models.
  - `GET /llm/status` exposes the status. Includes a `retry` semantic — each call re-checks; no stale cache that would prevent recovery.
  - Chat endpoint behaviour change: before starting generation, check reachability. If unreachable, emit an `error` event with code `ollama_unreachable` and the recommended start command. Mid-generation loss is already covered by Phase 2's mid-stream error path (AC-002-002-003) — verify the error payload here also carries enough info for the UI to show the same "Ollama not reachable" screen (AC-004-002-003).
- **TDD notes:**
  - Integration tests with a stub Ollama client: reachable → status ok; unreachable → status error with command hint; chat against unreachable backend yields the new error event.
- **Verification:**
  - [x] Tests green
  - [x] `docker compose stop ollama && curl /llm/status` shows unreachable
- **Out of scope:** UI (T4.3).
- **Task complete:** [x]

---

### T4.2 — Model selection: list, pick, persist (US-004-001)
- **User stories covered:**
  - US-004-001 — As a privacy-minded individual, I want to choose which local model the chatbot uses, so that I can match it to my hardware and preferences.
- **Acceptance criteria covered:**
  - AC-004-001-001 (happy_path) — Given I open the settings screen, when I select a model from the list of available local models, then that model is used for all subsequent answers in new and existing chats.
  - AC-004-001-002 (edge_case, backend half) — Given no local models are detected, when I open the settings screen, then I see clear instructions on how to install and start a model before continuing.
  - AC-004-001-003 (unhappy_path, backend half) — Given I select a model that fails to load or respond, when I send a question, then I see an error message identifying the failing model and a prompt to choose a different one.
- **Depends on:** T4.1, T0.4
- **Inputs:** Ollama status endpoint exposes installed models.
- **Outputs:**
  - SQLite migration: `app_settings` (key/value) — or equivalent — holding the selected chat model name. Embedding model stays the configured default (`all-minilm:22m`); changing the embedding model is out of scope.
  - Application use cases: `ListAvailableChatModels` (delegates to LLM status), `SelectChatModel(name)` (persists), `GetSelectedChatModel()` (reads, falls back to a default).
  - API endpoints: `GET /settings/chat-model`, `PUT /settings/chat-model`, `GET /settings/chat-model/available`.
  - Chat endpoint uses the persisted selection on **every** request — both new conversations and continuations of existing ones (AC-004-001-001 explicit "new and existing chats"). Selection is read at request time, not cached at process start.
  - "Fails to load or respond" detection: the Ollama client call is wrapped with a timeout (configurable, sensible default) and explicit handling for Ollama returning a model-not-available error code. Either condition produces a terminal `error` event with code `model_failed` and a payload `hint` containing the failing model name (AC-004-001-003).
  - Empty-list response when Ollama reports zero installed models supports the instructions empty state (AC-004-001-002 backend half).
- **TDD notes:**
  - Integration tests covering: list returns available models; PUT persists; restart preserves; chat uses the chosen model name in the request to the stub LLM client (test for both a new conversation and a continued conversation to cover the "new AND existing chats" wording in AC-004-001-001); stub LLM client raising on load produces the `model_failed` error event with the model name in `hint`.
- **Verification:**
  - [x] Tests green
- **Out of scope:** UI (T4.3, T4.5).
- **Task complete:** [x]

---

### T4.3 — Ollama-unreachable error screen + retry (US-004-002 UI)
- **User stories covered:**
  - US-004-002 — As a privacy-minded individual, I want the app to tell me clearly when my local model is not running, so that I can fix it without confusion.
- **Acceptance criteria covered:**
  - AC-004-002-001 (unhappy_path) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - AC-004-002-002 (happy_path) — Given the local model service was unreachable and I have now started it, when I retry from the error screen, then the connection is re-established and chatting works normally.
  - AC-004-002-003 (edge_case, UI) — Given the local model becomes unreachable mid-conversation, when I send my next message, then I see the same clear error and my conversation history is preserved.
- **Depends on:** T4.1
- **Inputs:** status endpoint, structured chat error events.
- **Outputs:**
  - Global error surface (component in `widgets/`) renders when:
    - The app loads and `/llm/status` reports unreachable.
    - The chat endpoint emits an `ollama_unreachable` error event mid-conversation. The existing conversation history must remain on screen (AC-004-002-003).
  - The surface shows: a clear "Ollama is not reachable" message, the exact command to start Ollama, and a "Retry" button.
  - Clicking Retry re-calls `/llm/status`; on success, dismiss the surface and allow chatting to resume (AC-004-002-002).
- **TDD notes:**
  - Vitest tests: unreachable status at load shows the screen; retry success dismisses it; mid-conversation unreachable event shows the surface without wiping the existing message list.
- **Verification:**
  - [x] `npm test` green
  - [x] Manual: `docker compose stop ollama`, reload UI, see the screen with the start command
  - [x] Manual: restart Ollama, click Retry, screen dismisses
- **Out of scope:** model picker (T4.5).
- **Task complete:** [x]

---

### T4.4 — No-folders empty state + corrupt-folder-config recovery (US-004-003)
- **User stories covered:**
  - US-004-003 — As a privacy-minded individual, I want a clear empty state when no documents folders are configured, so that I know exactly what to do before I can start chatting.
- **Acceptance criteria covered:**
  - AC-004-003-001 (happy_path) — Given I launch the app for the first time with no folders configured, when the chat screen loads, then I see an empty state with a single primary button that opens the "Add folder" dialog.
  - AC-004-003-002 (edge_case) — Given I have removed the last remaining configured folder, when I return to the chat screen, then the same empty state reappears prompting me to add a folder before chatting.
  - AC-004-003-003 (unhappy_path) — Given the stored folder configuration file is corrupted or unreadable, when the app loads, then I see the empty state along with a notice that previous folder settings could not be recovered.
- **Depends on:** T1.2 (folder UI), T1.1 (folder API + `recoveryFailed` signal)
- **Inputs:** working folder list endpoint.
- **Outputs:**
  - Chat page renders an empty-state component when `GET /folders` returns an empty list. The empty state has a single primary CTA that opens the existing add-folder dialog (AC-004-003-001, AC-004-003-002).
  - When `GET /folders` returns `recoveryFailed: true` (signal already wired up in T1.1), the empty state renders together with an additional notice that previous folder settings could not be recovered (AC-004-003-003).
- **TDD notes:**
  - Vitest tests for both empty-state variants.
  - Backend corruption-signal coverage already lives in T1.1's tests; do not duplicate.
- **Verification:**
- [x] Tests green
- [x] Manual: wipe folders → empty state appears
- [x] Manual: corrupt the DB row manually → notice appears
- **Out of scope:** none.
- **Task complete:** [x]

---

### T4.5 — Model picker in settings (US-004-001 UI)
- **User stories covered:**
  - US-004-001 — As a privacy-minded individual, I want to choose which local model the chatbot uses, so that I can match it to my hardware and preferences.
- **Acceptance criteria covered:**
  - AC-004-001-001 (happy_path, UI) — Given I open the settings screen, when I select a model from the list of available local models, then that model is used for all subsequent answers in new and existing chats.
  - AC-004-001-002 (edge_case, UI) — Given no local models are detected, when I open the settings screen, then I see clear instructions on how to install and start a model before continuing.
  - AC-004-001-003 (unhappy_path, UI) — Given I select a model that fails to load or respond, when I send a question, then I see an error message identifying the failing model and a prompt to choose a different one.
- **Depends on:** T4.2, T1.2
- **Inputs:** settings page from Phase 1, model endpoints from T4.2.
- **Outputs:**
  - Model-picker section in the settings page lists available models. Selecting one calls `PUT /settings/chat-model`. Selection is reflected in future chat responses (AC-004-001-001).
  - When the available list is empty, render instructions on how to install and start a model (AC-004-001-002). Exact wording is implementer's; it must reference the same command shown by the Ollama-unreachable screen for consistency.
  - When a chat returns an error identifying a failing model, the chat-side error surface includes a deep-link / CTA back to the model picker (AC-004-001-003).
- **TDD notes:**
  - Vitest tests for: list renders + selection persists (via mocked API); empty-list renders instructions; failing-model error event renders a link to the picker.
- **Verification:**
  - [x] `npm test` green
  - [x] Manual against compose with `phi3:mini` selected vs. a deliberately invalid model name
- **Out of scope:** none.
- **Task complete:** [x]

---

### T4.6 — E2E golden-path for setup & error states (Playwright)
- **User stories covered:** EPIC-004 as a whole — As a privacy-minded individual, I want to configure and verify the local model connection so that the chatbot can run entirely on my machine.
- **Acceptance criteria covered (integration of):**
  - AC-004-003-001 (happy_path) — Given I launch the app for the first time with no folders configured, when the chat screen loads, then I see an empty state with a single primary button that opens the "Add folder" dialog.
  - AC-004-001-001 (happy_path) — Given I open the settings screen, when I select a model from the list of available local models, then that model is used for all subsequent answers in new and existing chats.
  - AC-004-002-001 (unhappy_path) — Given the local model service is not reachable, when I open the app or send a question, then I see a message stating that Ollama is not reachable, the command needed to start it, and a Retry button.
  - AC-004-002-002 (happy_path) — Given the local model service was unreachable and I have now started it, when I retry from the error screen, then the connection is re-established and chatting works normally.
- **Depends on:** T4.1 – T4.5
- **Inputs:** complete EPIC-004 slice.
- **Outputs:**
  - Playwright spec that:
    - Fresh-launches with no folders → sees the empty state → opens the add-folder dialog from it.
    - Opens settings → picks the available model → returns to chat.
    - Simulates Ollama being unreachable. Supported mechanism: launch the backend with the Ollama base URL pointed at a closed local port (env override). For the "now reachable" half, restart the backend with the URL pointed at the real Ollama service, then click Retry. Avoids any docker-socket access from the test. → asserts the error screen with the start command → after the env switch, clicks Retry → confirms chat resumes.
- **TDD notes:** Spec-first.
- **Verification:**
  - [ ] `npx playwright test` green
- **Out of scope:** edge-case E2E.
- **Task complete:** [ ]

#### T4.6 — Detailed Plan

Spec-first Playwright E2E. Single test file orchestrating four AC across the EPIC-004 flow. Compose lifecycle owned by the existing `global-setup.ts` (project `local-rag-e2e`, volumes wiped). New file must run before sibling specs so the "no folders" precondition holds — prefix file name with `00-`.

**Backend env override mechanism.** Service `backend` reads `LOCAL_RAG_OLLAMA_BASE_URL` from compose `environment:` (hardcoded `http://ollama:11434`). To force unreachable: layer a committed override compose file that sets the env to a closed local port, then recreate the backend container only. To restore: recreate the backend with the base compose alone.

##### Step 1 — Add compose override fixture
- Create `frontend/tests/e2e/fixtures/ollama-unreachable.override.yml`:
  ```yaml
  services:
    backend:
      environment:
        LOCAL_RAG_OLLAMA_BASE_URL: http://127.0.0.1:1
  ```
- Path is loaded by helper relative to repo root via `docker compose -f`.

##### Step 2 — Add backend-restart helper
- Create `frontend/tests/e2e/utils/backend.ts` exporting:
  - `COMPOSE_PROJECT = "local-rag-e2e"` and `COMPOSE_FILE = "../docker/docker-compose.yml"` (match `global-setup.ts`).
  - `OVERRIDE_FILE = "./tests/e2e/fixtures/ollama-unreachable.override.yml"`.
  - `async function recreateBackendUnreachable()`:
    ```ts
    await execFileAsync("docker", [
      "compose", "-p", COMPOSE_PROJECT,
      "-f", COMPOSE_FILE, "-f", OVERRIDE_FILE,
      "up", "-d", "--force-recreate", "--no-deps", "backend",
    ], { timeout: 5 * 60_000 });
    await waitForBackend();
    ```
  - `async function recreateBackendReachable()`:
    ```ts
    await execFileAsync("docker", [
      "compose", "-p", COMPOSE_PROJECT,
      "-f", COMPOSE_FILE,
      "up", "-d", "--force-recreate", "--no-deps", "backend",
    ], { timeout: 5 * 60_000 });
    await waitForBackend();
    ```
  - `async function waitForBackend()` — polls `http://localhost:5173/api/health` until 200 (reuse the poll pattern in `global-setup.ts`; timeout 2 min).
- `--no-deps` skips re-triggering `ollama-bootstrap`. `--force-recreate` ensures env change applies.

##### Step 3 — Create spec file `frontend/tests/e2e/00-setup-and-errors.spec.ts`
- Imports: `@playwright/test`, `node:fs/promises`, `node:path`, `node:url`, the new backend helper.
- Single test `AC-004-003-001 AC-004-001-001 AC-004-002-001 AC-004-002-002 setup and error golden path`.
- Fixture id pattern: `e2e-setup-${Date.now()}-${testInfo.workerIndex}`. Host folder under `sampleDocsDir` (mirror `chat.spec.ts`). Container path `/docs/sample/<id>`. `try/finally` to `rm` host folder, and to call `recreateBackendReachable()` if the spec aborts mid-unreachable.

##### Step 4 — Spec body, sub-flow A: no-folders empty state (AC-004-003-001)
```ts
await page.goto("/");
const emptyTitle = page.getByText("No folders configured");
await expect(emptyTitle).toBeVisible();
const addBtn = page.getByRole("button", { name: "Add folder" });
await expect(addBtn).toBeVisible();
await addBtn.click();
await expect(page.getByLabel("Folder path")).toBeVisible();
// Add a real folder so subsequent flows have a queryable doc.
await page.getByLabel("Folder path").fill(containerFolder);
await page.getByRole("button", { name: "Add" }).click();
await expect(page.getByText(containerFolder)).toBeVisible();
```
- Before `goto`, write a small fixture file (e.g. `mira.txt` similar to `chat.spec.ts`) so re-index has something to index.

##### Step 5 — Sub-flow B: index + model picker (AC-004-001-001)
```ts
await page.goto("/settings");
await page.getByRole("button", { name: "Re-index" }).click();
await expect(page.getByText("Indexed files: 1")).toBeVisible({ timeout: 60_000 });
await expect(page.getByText("Queryable documents: 1")).toBeVisible();

const modelSelect = page.getByLabel("Chat model");
await expect(modelSelect).toBeVisible();
await modelSelect.selectOption("phi3:mini");
await expect(modelSelect).toHaveValue("phi3:mini");

await page.getByRole("button", { name: "Chat", exact: true }).click();
await expect(page.getByRole("heading", { name: "Chat", level: 1 })).toBeVisible();
```
- `phi3:mini` is the model pulled by `ollama-bootstrap`; safe to assume present.

##### Step 6 — Sub-flow C: simulate unreachable (AC-004-002-001)
```ts
await recreateBackendUnreachable();
await page.goto("/");
await expect(page.getByText("Ollama is not reachable")).toBeVisible({ timeout: 60_000 });
await expect(page.getByText("ollama serve")).toBeVisible();
await expect(page.getByRole("button", { name: "Retry connection" })).toBeVisible();
```
- `page.goto("/")` re-triggers `/api/llm/status` on mount.

##### Step 7 — Sub-flow D: restore + retry → chat resumes (AC-004-002-002)
```ts
await recreateBackendReachable();
await page.getByRole("button", { name: "Retry connection" }).click();
await expect(page.getByText("Ollama is not reachable")).toBeHidden({ timeout: 30_000 });

await page.getByLabel("Question").fill("Tell me about Zog the dragon.");
await page.getByRole("button", { name: "Send" }).click();
await expect(page.getByRole("button", { name: "Stop" })).toBeVisible({ timeout: 30_000 });
await expect(page.getByRole("button", { name: "Stop" })).toBeHidden({ timeout: 120_000 });
const messages = page.getByRole("region", { name: "Messages" }).locator("article");
await expect(messages).toHaveCount(2);
```

##### Step 8 — Cleanup
```ts
} finally {
  try { await recreateBackendReachable(); } catch {}
  await rm(hostFolder, { recursive: true, force: true });
}
```
- Outer `try` covers backend restore even if assertions fail mid-unreachable; idempotent if already reachable.

##### Step 9 — Spec ordering verification
- File must list first in `npx playwright test` discovery. Confirm via `npx playwright test --list`; order should be `00-setup-and-errors.spec.ts`, `chat.spec.ts`, `history.spec.ts`, `ingestion.spec.ts`.

##### Step 10 — Quality gates
- Run `npx playwright test 00-setup-and-errors.spec.ts` in isolation first to debug.
- Full sweep: `npx playwright test` from `frontend/`. All four specs must pass against a single global compose lifecycle.
- Lint/format: `npm run lint`, `npm run format:check` from `frontend/`.
- Tick the `[ ]` boxes in T4.6 Verification and `**Task complete:**` on success.
- Append PROGRESS note in `.task/progress/PROGRESS.md` (caveman, per convention) once user requests / per session policy.

##### Step 11 — Risks & mitigations
- **Backend recreate races health**: `waitForBackend()` polls until `/api/health` 200. Up to 2 min.
- **Override file path resolution**: `execFile` cwd is `frontend/` when run via Playwright. Override path `./tests/e2e/fixtures/ollama-unreachable.override.yml` resolves from there; verify with `process.cwd()` once during impl.
- **Frontend container caches `/api/llm/status` reachable result**: page reload re-issues request — `page.goto("/")` after recreate is sufficient.
- **`--no-deps` skips ollama-bootstrap**: intentional, ollama keeps running. Backend env-only change recreates only that container.
- **Stale containers**: `--force-recreate` mandatory; otherwise compose keeps old env.

---

## Phase 4 exit criteria

- All EPIC-004 AC covered by tests.
- First-run experience is unambiguous from a clean SQLite + zero folders.
- E2E golden path passes.

---

## Project-level exit criteria

- All four E2E specs (T1.8, T2.7, T3.6, T4.6) pass in sequence against a single `docker compose up`.
- All linters and formatters pass.
- A new user can: clone the repo, `docker compose up`, add a folder, see indexing complete, ask a question, see a streamed answer with citations, start a new chat, browse history, change the model, recover from Ollama being stopped — all without documentation beyond the root README.
