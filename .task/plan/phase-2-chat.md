# Phase 2 — Chat with Documents (EPIC-002)

**Goal:** User asks questions, receives streamed answers from `phi3:mini` via Ollama grounded in indexed documents, with inline citations and multi-turn context.

**Phase entry:** Phase 1 complete; documents are indexable and queryable from Chroma.

**Phase exit:** User can have a multi-turn conversation, see tokens stream in, click a citation to expand its snippet, and stop generation mid-stream. Phase ends with a Playwright golden-path test.

> You have access to the `shadcn` skill, which you should use for `shacn` tasks.
> You have access to the `playwright-cli` skill, which you should use for `playwright` tasks. You must spawn a subagent if using this `playwright` tool, to avoid context pollution.

---

### T2.1 — Retrieval & answer-generation graph (LangGraph) (US-002-001, US-002-003 backend)
- **User stories covered:**
  - US-002-001 — As a privacy-minded individual, I want to type a question and receive an answer drawn from my indexed documents, so that I can quickly find information without searching files manually.
  - US-002-003 (citation construction) — As a privacy-minded individual, I want each answer to show inline citations with the source filename and the supporting text snippet, so that I can verify the answer against my own documents.
- **Acceptance criteria covered:**
  - AC-002-001-001 (happy_path) — Given my documents have been indexed, when I submit a question whose answer is contained in at least one document, then the chatbot returns an answer that reflects the content of those documents.
  - AC-002-001-002 (unhappy_path) — Given I submit a question, when no indexed document is relevant to it, then the chatbot tells me it cannot answer from the available documents instead of inventing an answer.
  - AC-002-003-001 (happy_path) — Given the chatbot has produced an answer grounded in my documents, when the answer is displayed, then it shows one or more citations, each containing the source filename and the snippet of text used.
  - AC-002-003-003 (edge_case) — Given multiple citations come from the same source file, when the answer is displayed, then each distinct snippet is shown as its own citation rather than being merged into one.
  - AC-002-003-004 (unhappy_path) — Given the chatbot has told me it cannot answer from the available documents, when the response is displayed, then no citations are shown.
- **Depends on:** T1.4
- **Inputs:** populated Chroma collection; Ollama reachable with `phi3:mini`.
- **Outputs:**
  - **LangGraph** RAG graph: `embed-query → vector-search → assemble-context → prompt-llm → emit-answer-with-citations`.
  - Application use case `AnswerQuestion(question, conversation_history)` returns a structured result: `{ answer_tokens_stream, citations: [{ source_filename, snippet, ...attribution }] }`.
  - Guardrail: if top-K retrieval scores fall below a configurable threshold, the use case produces a "cannot answer from available documents" response with zero citations (AC-002-001-002, AC-002-003-004). Threshold guidance: pick one canonical similarity metric (recommended: cosine similarity over L2-normalised embeddings), document it in code, expose threshold + top-K as env vars with sensible defaults. Tests MUST stub the vector port so the threshold is deterministically crossed (no flaky tests on real embeddings).
  - Citation construction preserves **one citation per distinct snippet** even when multiple snippets share a source file (AC-002-003-003).
- **TDD notes:**
  - Unit tests with fakes for embedding, vector-search, and LLM ports. Cover: relevant result produces grounded answer + citations; no-result-above-threshold produces refusal + no citations; same-file multiple snippets produce multiple citations.
  - Integration test against real Chroma (temp) with seeded vectors and a stub LLM port that echoes the assembled prompt — assert the prompt contains the expected snippets and citations are correctly attributed.
- **Verification:**
  - [x] `uv run pytest` green
  - [x] Three ACs covered by named tests
- **Out of scope:** HTTP streaming transport (T2.2), conversation persistence (Phase 3), context windowing (T2.6 — keep history handling minimal here).
- **Task complete:** [x]

---

### T2.2 — Chat endpoint with SSE streaming, history pass-through, basic guardrails
- **User stories covered:**
  - US-002-001 — As a privacy-minded individual, I want to type a question and receive an answer drawn from my indexed documents, so that I can quickly find information without searching files manually.
  - US-002-002 — As a privacy-minded individual, I want answers to stream in token by token, so that I see progress immediately on my local machine.
- **Acceptance criteria covered:**
  - AC-002-001-003 (edge_case, empty input) — Given the input field is empty, when I try to submit, then no question is sent and I am prompted to enter text first.
  - AC-002-002-001 (happy_path) — Given I have submitted a question, when the model begins generating, then text appears progressively in the chat window before generation is complete.
  - AC-002-002-003 (unhappy_path, lost mid-stream) — Given an answer is streaming, when the connection to the local model is lost mid-stream, then I see an error message and the partial answer is preserved in the conversation.
  - AC-002-004-003 (unhappy_path, no history → no prior context) — Given I start a new chat session, when I ask my first question, then earlier conversations do not influence the answer.
- **Depends on:** T2.1, T1.6
- **Inputs:** answer use case, indexing scheduler.
- **Outputs:**
  - `POST /chat/messages` accepts `{ conversation_id?, question, history: Message[] }` (history MAY be empty) and responds with an **SSE stream** following the event protocol in `00-conventions.md` §8 (`token`, `citation`, `warning`, `error`, `done`).
  - Server-assigned `message_id` emitted in the first event so a stop call (T2.3) can target it. Endpoint registers the in-flight message in an in-process cancellation registry keyed by `message_id` (concurrent chats supported; collisions impossible by construction).
  - Validation: empty/whitespace `question` → HTTP 400 with code `empty_input` (no stream opened) (AC-002-001-003).
  - Mid-stream LLM failure → terminal `error` event with code `llm_stream_lost`; partial tokens already emitted remain valid client-side (AC-002-002-003).
  - History pass-through: when `history` is empty, no prior conversation context is included in the prompt (AC-002-004-003). Trimming policy for non-empty history is added in T2.6; this task passes history through to the use case verbatim.
- **TDD notes:**
  - Integration tests covering: empty question → 400; happy path → ordered token + citation events then `done`; mid-stream LLM failure → token events then `error` with code `llm_stream_lost`; history=[] does not affect the prompt seen by the stub LLM.
- **Verification:**
  - [x] `uv run pytest` green
  - [x] Manual `curl -N` streams tokens
- **Out of scope:** indexing-in-progress guardrail (T2.2b), stop endpoint (T2.3), persistence (Phase 3), context trimming (T2.6).
- **Task complete:** [x]

---

### T2.2b — Chat guardrail: indexing-in-progress refusal
- **User stories covered:**
  - US-002-001 — As a privacy-minded individual, I want to type a question and receive an answer drawn from my indexed documents, so that I can quickly find information without searching files manually.
- **Acceptance criteria covered:**
  - AC-002-001-004 (edge_case) — Given indexing is still in progress and no documents are queryable yet, when I submit a question, then the chatbot tells me indexing is still running and asks me to retry once it completes, without attempting to answer.
- **Depends on:** T2.2, T1.6
- **Inputs:** chat endpoint, indexing scheduler, document-count endpoint.
- **Outputs:**
  - Before opening the SSE stream, the chat endpoint checks: is indexing running AND are there zero queryable documents in the vector store? If yes, emit a single terminal `error` event with code `indexing_in_progress` and close the stream (AC-002-001-004). If indexing is running but prior queryable vectors exist, the request proceeds normally.
- **TDD notes:**
  - Integration test: scheduler reports running + zero documents → `error` event, no tokens.
  - Integration test: scheduler reports running + non-zero documents → normal stream proceeds.
- **Verification:**
  - [x] Tests green
- **Out of scope:** UI handling of this error (T2.4 shows generic error inline).
- **Task complete:** [x]

---

### T2.3 — Stop-generation endpoint & cancellation plumbing (US-002-002)
- **User stories covered:**
  - US-002-002 — As a privacy-minded individual, I want answers to stream in token by token, so that I see progress immediately on my local machine.
- **Acceptance criteria covered:**
  - AC-002-002-002 (edge_case) — Given an answer is streaming, when I press a stop button, then generation halts and the partial answer remains visible in the conversation.
- **Depends on:** T2.2
- **Inputs:** working chat endpoint with `message_id`.
- **Outputs:**
  - `POST /chat/messages/{message_id}/stop` signals the in-flight generation to cancel.
  - Cancellation mechanism plumbed from the API down to the LLM call (cooperative cancellation token / async cancellation). On cancel, the SSE stream closes cleanly with a final `done` event marked stopped; tokens already emitted remain valid.
- **TDD notes:**
  - Integration test: start a generation against a stub LLM that yields tokens slowly, call stop after N tokens, assert the stream ends and no further tokens are produced.
  - Concurrency: stop for an unknown id returns 404; stop for an already-finished message returns 204/200 idempotently (implementer's choice — documented and tested).
- **Verification:**
  - [x] Tests green
- **Out of scope:** UI stop button (T2.4).
- **Task complete:** [x]

---

### T2.4 — Chat UI: input, message list, streaming display, stop button (US-002-001, US-002-002)
- **User stories covered:**
  - US-002-001 — As a privacy-minded individual, I want to type a question and receive an answer drawn from my indexed documents, so that I can quickly find information without searching files manually.
  - US-002-002 — As a privacy-minded individual, I want answers to stream in token by token, so that I see progress immediately on my local machine.
- **Acceptance criteria covered:**
  - AC-002-001-001 (happy_path, UI) — Given my documents have been indexed, when I submit a question whose answer is contained in at least one document, then the chatbot returns an answer that reflects the content of those documents.
  - AC-002-001-003 (edge_case, input disabled when empty) — Given the input field is empty, when I try to submit, then no question is sent and I am prompted to enter text first.
  - AC-002-002-001 (happy_path) — Given I have submitted a question, when the model begins generating, then text appears progressively in the chat window before generation is complete.
  - AC-002-002-002 (edge_case) — Given an answer is streaming, when I press a stop button, then generation halts and the partial answer remains visible in the conversation.
  - AC-002-002-003 (unhappy_path) — Given an answer is streaming, when the connection to the local model is lost mid-stream, then I see an error message and the partial answer is preserved in the conversation.
- **Depends on:** T2.3, T1.2
- **Inputs:** chat endpoint, stop endpoint.
- **Outputs:**
  - `pages/chat/` as the default route.
  - `widgets/chat-panel/` composes a message list and the input bar.
  - `features/send-message/` opens an SSE connection, accumulates tokens into the in-flight assistant message, finalises it on `done`.
  - `features/stop-generation/` — stop button visible only while a message is streaming; click → call stop endpoint and freeze the partial message visibly preserved (AC-002-002-002).
  - On a mid-stream `error` event, the partial message stays in the conversation and an inline error notice shows (AC-002-002-003).
  - Send button disabled / submission blocked when input is empty or whitespace (AC-002-001-003).
- **TDD notes:**
  - Vitest tests using a mock SSE source covering: tokens stream into the bubble; stop button appears mid-stream; clicking stop calls the stop endpoint and freezes the bubble; mid-stream error retains partial bubble and shows error.
  - Test empty-input submission prevention.
- **Verification:**
  - [x] `npm test` green
  - [x] Manual smoke shows streaming + stop behaviour
- **Out of scope:** citations UI (T2.5), persistence (Phase 3).
- **Task complete:** [x]

#### T2.4 — Detailed Plan
1. Re-read the dependencies before editing:
   - T2.2 and T2.3 outputs in this file.
   - `00-conventions.md` sections 3b, 5, 6, and 8.
   - Existing frontend API/client patterns in `frontend/src/shared/api/`.
   - Existing route composition in `frontend/src/app/App.tsx`.

2. Add chat stream API helpers in `frontend/src/shared/api/chat.ts`:
   - Keep the existing Zod request and SSE payload schemas.
   - Add an exported discriminated union for parsed stream events:
     ```ts
     type ChatStreamEvent =
       | { type: "token"; payload: ChatTokenEventPayload }
       | { type: "citation"; payload: ChatCitationEventPayload }
       | { type: "warning"; payload: ChatWarningEventPayload }
       | { type: "error"; payload: ChatErrorEventPayload }
       | { type: "done"; payload: ChatDoneEventPayload };
     ```
   - Add `ChatWarningEventPayloadSchema` if missing, matching conventions section 8: `{ code, message }`.
   - Add `ChatApiError extends Error` for non-stream HTTP failures, carrying `status`, `code?`, and `detail`.
   - Add `sendChatMessage(request, handlers, options?)`, implemented with `fetch("/api/chat/messages", { method: "POST", headers, body })`.
   - Do not use `EventSource`; the endpoint requires POST JSON. Parse `Response.body` with `ReadableStreamDefaultReader`, `TextDecoder`, and an SSE frame parser that handles frames split across chunks.
   - Parse only protocol events from `event:` and `data:` lines. Ignore comment/blank lines. For each complete frame, validate `data` through the matching Zod schema, then call `handlers.onEvent(event)`.
   - For HTTP 400 empty input, parse the FastAPI body when possible and throw `ChatApiError(400, "empty_input", detail)`.
   - Add `stopChatMessage(messageId)` that calls `POST /api/chat/messages/{message_id}/stop`; treat 204 as success and throw `ChatApiError` for non-OK statuses.

3. Write tests first for the shared chat API parser/client:
   - Add/extend `frontend/src/shared/api/__tests__/chatContract.test.ts`.
   - Mock `globalThis.fetch`.
   - Test AC-002-002-001 support: split SSE chunks containing two `token` events are parsed in order.
   - Test `citation`, `error`, and `done` payload validation with current schemas, but do not build citation UI in this task.
   - Test empty input HTTP 400 becomes `ChatApiError` with `code === "empty_input"`.
   - Test `stopChatMessage("m1")` calls `/api/chat/messages/m1/stop` with POST.

4. Add message domain types under `frontend/src/entities/message/`:
   - Create `model/message.ts` with:
     ```ts
     export type ChatRole = "user" | "assistant";
     export type ChatMessageStatus = "complete" | "streaming" | "stopped" | "error";
     export type ChatMessage = {
       id: string;
       role: ChatRole;
       content: string;
       status: ChatMessageStatus;
       error?: string;
     };
     ```
   - Export through `frontend/src/entities/message/index.ts` and `frontend/src/entities/index.ts`.
   - Keep citations out of this entity until T2.5, except preserving ignored `citation` events in the stream parser.

5. Add the send-message feature in `frontend/src/features/send-message/`:
   - Create a pure reducer or small state machine (for testability) that handles:
     - user submitted question -> append user message + empty assistant message with `streaming`.
     - first empty token -> set assistant `id` to backend `message_id`.
     - token event -> append token to assistant content.
     - done complete -> set assistant status `complete`.
     - done stopped -> set assistant status `stopped`.
     - error event -> keep existing assistant content, set status `error`, and store inline error text.
   - Create `useChatSession()` hook that owns:
     - `messages: ChatMessage[]`.
     - `input`, `setInput`.
     - `isStreaming`.
     - `activeMessageId`.
     - `submit(question)` using `sendChatMessage`.
     - `stop()` using `stopChatMessage(activeMessageId)`.
   - Build `history` from completed/stopped/error user and assistant messages already in memory, excluding the assistant placeholder currently streaming.
   - Guard against concurrent sends while streaming.
   - If `sendChatMessage` throws before any stream starts, keep the user message visible and append an assistant error message.

6. Add tests first for the send-message feature:
   - Use Vitest + React Testing Library hook/component style as fits the codebase.
   - Mock `@shared/api` chat helpers at the API boundary.
   - Cover AC-002-002-001: token events update the assistant bubble progressively.
   - Cover AC-002-002-003: mid-stream `error` retains partial content and exposes inline error text.
   - Cover history pass-through from in-memory messages on a second submit, without testing T2.6 trimming.
   - Cover no second submit while `isStreaming === true`.

7. Add the stop-generation feature in `frontend/src/features/stop-generation/`:
   - Create `StopGenerationButton.tsx` using shadcn `Button` and lucide `Square` or `CircleStop`.
   - Props: `{ visible: boolean; disabled?: boolean; onStop: () => void }`.
   - Render nothing when not streaming.
   - On click, call `onStop`; do not clear or mutate the partial assistant text in the button component.
   - Export from `frontend/src/features/stop-generation/index.ts`.

8. Add tests first for stop-generation:
   - Button absent when `visible=false`.
   - Button visible while streaming.
   - Click calls `onStop`.
   - Integrated with `useChatSession` or chat panel: clicking stop calls `stopChatMessage(activeMessageId)` and final `done: stopped` leaves partial text visible.

9. Add chat panel widget in `frontend/src/widgets/chat-panel/`:
   - Create `ui/ChatPanel.tsx` composed from:
     - `MessageList` local component.
     - `ChatInputBar` local component.
     - `StopGenerationButton`.
     - `useChatSession`.
   - Message list requirements:
     - User and assistant messages visually distinct.
     - Assistant streaming message updates in place.
     - Error status shows an inline error notice adjacent to the partial assistant answer.
     - No citation markers or citation panels yet; T2.5 owns that.
   - Input bar requirements:
     - `textarea` or single-line input with accessible label.
     - Send button disabled when `input.trim().length === 0` or streaming.
     - Press Enter submits if using single-line input; if using textarea, submit via button only unless existing project pattern supports keyboard shortcuts.
     - Show a small validation prompt only after a blocked empty submit attempt, e.g. "Enter a question first."
   - Keep styling minimalist and work-focused: full-width layout, readable message column, compact controls, no marketing hero.
   - Export through `frontend/src/widgets/chat-panel/index.ts` and `frontend/src/widgets/index.ts`.

10. Add widget/page tests first:
    - `frontend/src/widgets/chat-panel/ui/ChatPanel.test.tsx`:
      - AC-002-001-003: empty/whitespace input cannot send; user sees enter-text prompt.
      - AC-002-002-001: streamed tokens appear progressively in the assistant message.
      - AC-002-002-002: stop button appears only while streaming; click calls stop endpoint; partial text remains.
      - AC-002-002-003: stream error keeps partial answer and renders inline error.
    - Use controllable promises/callbacks for mocked `sendChatMessage` so assertions can happen mid-stream.

11. Add `pages/chat/` and make it the default route:
    - Create `frontend/src/pages/chat/ui/ChatPage.tsx` rendering `ChatPanel`.
    - Export through `frontend/src/pages/chat/index.ts` and `frontend/src/pages/index.ts`.
    - Update `frontend/src/app/App.tsx`:
      - Route `/` and `/chat` to ChatPage.
      - Keep `/settings` route working.
      - Update nav button text to `Chat` and `Settings`.
      - Preserve `popstate` support.
    - Existing `pages/home/` can remain unused unless deleting it is necessary for lint; avoid broad cleanup.

12. Add/adjust page/app tests:
    - Update `frontend/src/pages/home/__tests__/HomePage.test.tsx` only if imports break; otherwise leave old tests alone.
    - Add `frontend/src/pages/chat/__tests__/ChatPage.test.tsx` asserting the chat input and message list render.
    - Update App tests or add one if absent: default `/` renders Chat, `/settings` renders Settings.

13. Run verification locally:
    - `npm test`
    - `npm run lint`
    - `npm run format:check`
    - `npm run build`
    - Start the app with backend available, then manual smoke:
      - open default route.
      - empty input does not send and shows prompt.
      - valid question streams tokens into one assistant bubble.
      - stop button appears during streaming and freezes partial text after click.
      - simulated/real stream failure leaves partial text plus inline error.

14. Update task/progress metadata after implementation:
    - Tick T2.4 verification boxes only after successful checks.
    - Tick `Task complete` only when all AC tests and manual smoke pass.
    - Append `.task/progress/PROGRESS.md` with concise notes: files changed by feature slice, key stream parser decisions, verification results, and any caveats.

---

### T2.5 — Citations UI: inline markers, expandable snippets, no-citation case (US-002-003)
- **User stories covered:**
  - US-002-003 — As a privacy-minded individual, I want each answer to show inline citations with the source filename and the supporting text snippet, so that I can verify the answer against my own documents.
- **Acceptance criteria covered:**
  - AC-002-003-001 (happy_path) — Given the chatbot has produced an answer grounded in my documents, when the answer is displayed, then it shows one or more citations, each containing the source filename and the snippet of text used.
  - AC-002-003-002 (happy_path) — Given a displayed answer has citations, when I click a citation, then the corresponding source snippet is expanded so I can read it in full.
  - AC-002-003-003 (edge_case) — Given multiple citations come from the same source file, when the answer is displayed, then each distinct snippet is shown as its own citation rather than being merged into one.
  - AC-002-003-004 (unhappy_path) — Given the chatbot has told me it cannot answer from the available documents, when the response is displayed, then no citations are shown.
- **Depends on:** T2.4
- **Inputs:** chat endpoint emits citation events.
- **Outputs:**
  - `entities/citation/` with Zod schema + type.
  - Inline citation markers rendered alongside the assistant message (numbered or similar — visual choice left to implementer using shadcn primitives).
  - Click a marker → expands an inline panel showing the source filename and the full snippet (AC-002-003-002).
  - Multiple snippets from the same file render as separate citations (AC-002-003-003).
  - Refusal responses ("cannot answer from available documents") render with no citations area at all (AC-002-003-004).
- **TDD notes:**
  - Vitest tests for: rendering N citations; click-to-expand; same-source multiple-snippets stays as N items; refusal payload renders no citation block.
- **Verification:**
  - [ ] `npm test` green
  - [ ] Visual check against compose
- **Out of scope:** persistence (Phase 3).
- **Task complete:** [ ]

---

### T2.6 — Multi-turn context handling with window-trimming
- **User stories covered:**
  - US-002-004 — As a privacy-minded individual, I want follow-up questions to take previous turns into account, so that I can have a natural multi-turn conversation about my documents.
- **Acceptance criteria covered:**
  - AC-002-004-001 (happy_path) — Given I have asked a question and received an answer, when I ask a follow-up that refers to the prior answer (for example, "tell me more about that"), then the next answer addresses the prior topic.
  - AC-002-004-002 (edge_case) — Given a long ongoing conversation that would otherwise exceed the model's input limit, when I ask a new question, then the chatbot drops the oldest turns until the request fits and still returns an answer to my latest question.
- **Depends on:** T2.2, T2.4
- **Inputs:** chat endpoint already accepts history (from T2.2); UI already sends in-memory history (from T2.4).
- **Outputs:**
  - Trimming policy that, when assembling the prompt, drops the **oldest turns** until the request fits within a configurable input budget (AC-002-004-002). Two configurable parameters: (a) model's input-budget in tokens — defaulted from the selected chat model's known context length where derivable, otherwise from a conservative env-var default; (b) margin reserved for retrieved context and system prompt. Token counting must be deterministic and unit-testable (simple tokeniser or model-specific one — implementer's choice).
  - Most recent user turn always retained; if it alone exceeds the budget, the endpoint emits a terminal `error` event with a descriptive message (extend conventions §8 error code taxonomy if needed).
- **TDD notes:**
  - Unit tests: short history fits unchanged; long history drops oldest first; most recent user turn always retained; over-large lone turn produces a structured error.
  - Integration test for AC-002-004-001: follow-up referring to a previous turn produces an answer that addresses the prior topic (stub LLM echoes its assembled prompt; assertion checks prior content is present).
  - AC-002-004-003 already covered by T2.2's tests; do not duplicate.
- **Verification:**
  - [ ] Tests green
  - [ ] Manual: ask "tell me more about that" after a first answer → reply addresses prior topic
- **Out of scope:** persistence of conversations (Phase 3).
- **Task complete:** [ ]

---

### T2.7 — E2E golden-path for chat (Playwright)
- **User stories covered:** EPIC-002 as a whole — As a privacy-minded individual, I want to chat with my indexed documents and see where each answer came from, so that I can get trustworthy answers grounded in my own files.
- **Acceptance criteria covered (integration of):**
  - AC-002-001-001 (happy_path) — Given my documents have been indexed, when I submit a question whose answer is contained in at least one document, then the chatbot returns an answer that reflects the content of those documents.
  - AC-002-002-001 (happy_path) — Given I have submitted a question, when the model begins generating, then text appears progressively in the chat window before generation is complete.
  - AC-002-003-001 (happy_path) — Given the chatbot has produced an answer grounded in my documents, when the answer is displayed, then it shows one or more citations, each containing the source filename and the snippet of text used.
- **Depends on:** T2.1 – T2.6, T1.8
- **Inputs:** complete chat slice + ingestion slice running.
- **Outputs:**
  - Playwright spec seeds a tiny known document, runs indexing, asks a question whose answer is in the document, asserts tokens stream in, the final answer matches expectations (loose match), and at least one citation referencing the seeded file is visible and expandable.
- **TDD notes:** Write the spec first.
- **Verification:**
  - [ ] `npx playwright test` green
- **Out of scope:** edge-case E2E.
- **Task complete:** [ ]

---

## Phase 2 exit criteria

- All EPIC-002 AC covered by tests.
- Stop button works against a real stream.
- E2E golden path passes.
