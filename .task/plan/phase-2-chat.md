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
  - [ ] Tests green
- **Out of scope:** UI handling of this error (T2.4 shows generic error inline).
- **Task complete:** [ ]

#### T2.2b — Detailed Plan
1. **Confirm existing T2.2 stream contract before edits.**
   - Read `backend/src/local_rag/api/chat.py` and keep the existing empty-input behavior unchanged: whitespace question still returns HTTP 400 with `detail.code == "empty_input"` before any stream is opened.
   - Keep existing first-event behavior for normal requests: first event remains `token` with `token: ""` and `message_id`.
   - Keep existing mid-stream `ChatModelError` mapping to terminal `error` with code `llm_stream_lost`.

2. **Add integration tests first in `backend/tests/integration/test_chat_api.py`.**
   - Extend or reuse the existing `_client_with_fake` helper so a test can override both:
     - `app.state.indexing_scheduler`
     - `app.state.vector_store` queryable document count state, preferably through real `ChromaVectorStore` seeded in the temp app rather than mocking Chroma.
   - Add a tiny scheduler fake with:
     ```python
     class RunningScheduler:
         def is_running(self) -> bool:
             return True
     ```
     Add an idle fake only if needed:
     ```python
     class IdleScheduler:
         def is_running(self) -> bool:
             return False
     ```
     These fakes only need `is_running()` for this task if the chat route dependency remains focused.
   - Add `test_AC_002_001_004_indexing_running_with_zero_documents_returns_indexing_in_progress_error_without_tokens`.
     - Arrange scheduler `is_running() == True`.
     - Ensure Chroma collection for `settings.chroma_collection` has zero source documents.
     - Use `FakeAnswerQuestion(tokens=["unused"])`.
     - POST `/chat/messages` with a non-empty question.
     - Assert status `200` and content type starts with `text/event-stream`.
     - Parse SSE and assert exactly one event:
       ```python
       [
           (
               "error",
               {
                   "code": "indexing_in_progress",
                   "message": "Indexing is still running. Retry once it completes.",
                   "recoverable": True,
                   "hint": None,
               },
           )
       ]
       ```
     - Assert `fake.calls == []` so no answer attempt occurred.
   - Add `test_indexing_running_with_existing_documents_allows_normal_chat_stream`.
     - Arrange scheduler `is_running() == True`.
     - Seed the app's real Chroma collection with at least one metadata row containing `source_path`, e.g. one document/chunk.
     - Use `FakeAnswerQuestion(tokens=["ok"])`.
     - POST `/chat/messages`.
     - Assert normal events still include initial empty `token`, `"ok"` token, then `done`.
     - Assert `fake.calls == [("Hi?", [])]`.
   - Optional but useful regression: add `test_indexing_idle_with_zero_documents_allows_normal_chat_stream` only if the implementation shape makes it easy; the required AC coverage is the two tests above.

3. **Add a small guard dependency/helper in backend API layer.**
   - In `backend/src/local_rag/api/deps.py`, add a dependency that exposes the current queryable document count for the chat route without duplicating the indexing endpoint logic in multiple places. Prefer a helper function if it is reusable by both routes:
     ```python
     def get_queryable_document_count(request: Request) -> int:
         settings = request.app.state.settings
         vector_store = request.app.state.vector_store
         collection = vector_store.get_or_create_collection(name=settings.chroma_collection)
         return vector_store.count_distinct_source_paths(collection)
     ```
   - Update `backend/src/local_rag/api/indexing.py` to use this helper for `/indexing/documents/count` so document-count logic has one source of truth.
   - Keep this in `api`/composition boundary. Do not add new application use case unless duplication grows beyond this one guard.

4. **Wire the guard into `backend/src/local_rag/api/chat.py` before creating `message_id`.**
   - Import `get_indexing_scheduler` and `get_queryable_document_count`.
   - Add dependency aliases:
     ```python
     IndexingSchedulerDep = Annotated[IndexingScheduler, Depends(get_indexing_scheduler)]
     QueryableDocumentCountDep = Annotated[int, Depends(get_queryable_document_count)]
     ```
   - Add parameters to `create_chat_message`:
     ```python
     scheduler: IndexingSchedulerDep,
     queryable_document_count: QueryableDocumentCountDep,
     ```
   - After the existing empty-input 400 check, but before `message_id = uuid.uuid4().hex`, add:
     ```python
     if scheduler.is_running() and queryable_document_count == 0:
         return StreamingResponse(
             iter([
                 format_sse(
                     "error",
                     ChatErrorEventPayload(
                         code="indexing_in_progress",
                         message="Indexing is still running. Retry once it completes.",
                         recoverable=True,
                     ),
                 )
             ]),
             media_type="text/event-stream",
             headers={"Cache-Control": "no-cache"},
         )
     ```
   - Do not register the message in `ChatCancellationRegistry` for this refusal path. There is no `message_id` and no in-flight generation.
   - Do not call `answer_question` in this refusal path.
   - If indexing is running and `queryable_document_count > 0`, fall through to the existing normal stream path unchanged.

5. **Preserve SSE protocol and error taxonomy.**
   - Use event type `error`.
   - Use code `indexing_in_progress`, matching `00-conventions.md` §8 exactly.
   - Keep payload shape from `ChatErrorEventPayload`: `{code, message, recoverable, hint}`.
   - Do not invent new event types or error codes.

6. **Run focused tests, then full backend checks.**
   - From `backend/`, first run:
     ```powershell
     uv run pytest tests/integration/test_chat_api.py
     ```
   - Then run:
     ```powershell
     uv run pytest
     uv run ruff check src tests
     uv run ruff format --check src tests
     ```
   - If a command fails from sandbox/network restrictions, rerun with required escalation per repo instructions.

7. **Update task/progress only after code and verification pass.**
   - In `.task/plan/phase-2-chat.md`, tick T2.2b verification and task completion:
     ```md
     - **Verification:**
       - [x] Tests green
     ...
     - **Task complete:** [x]
     ```
   - Append `.task/progress/PROGRESS.md` entry in caveman style with:
     - tests added for zero-doc running guard and running-with-existing-docs pass-through
     - shared queryable count helper decision
     - note that UI handling remains T2.4 out of scope
   - Do not modify T2.3 or later tasks.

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
  - [ ] Tests green
- **Out of scope:** UI stop button (T2.4).
- **Task complete:** [ ]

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
  - [ ] `npm test` green
  - [ ] Manual smoke shows streaming + stop behaviour
- **Out of scope:** citations UI (T2.5), persistence (Phase 3).
- **Task complete:** [ ]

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
