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
  - [x] `npm test` green
  - [x] Visual check against compose
- **Out of scope:** persistence (Phase 3).
- **Task complete:** [x]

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
  - [x] Tests green
  - [x] Manual: ask "tell me more about that" after a first answer → reply addresses prior topic
- **Out of scope:** persistence of conversations (Phase 3).
- **Task complete:** [x]

#### T2.6 — Detailed Plan

Strategy: trimming = pure application service. Token-count = char-based deterministic heuristic (`ceil(len(text) / chars_per_token)`, `chars_per_token=4`). No external tokeniser dep, fully unit-testable, model-agnostic. Document choice inline. Two env-vars added; default budget sized for `phi3:mini` (4096 ctx). New SSE error code `question_too_large` added to conventions §8. Trimming runs **after** retrieval (so it can subtract retrieved-context cost from the budget). New domain error `QuestionTooLargeError` raised from `AnswerQuestion`; chat route catches → emits terminal `error` SSE event.

1. **TDD — write failing tests first**
   - [x] `backend/tests/unit/application/services/test_prompt_window.py`
     - [x] `test_estimate_tokens_is_deterministic_for_known_strings` — exact int outputs for fixed strings (e.g. `""→0`, `"abcd"→1`, `"abcde"→2`).
     - [x] `test_trim_history_short_history_unchanged` — history below budget passes through verbatim, same order.
     - [x] `test_trim_history_drops_oldest_first_until_fits` — long history, assert returned list = tail of original; never reorders.
     - [x] `test_trim_history_can_drop_all_when_budget_zero` — returns `[]` without raising (history is optional context).
     - [x] `test_trim_history_preserves_pair_alignment_is_not_required` — drop happens 1 message at a time (oldest single message), regardless of role.
   - [x] `backend/tests/unit/application/use_cases/test_answer_question.py` (extend)
     - [x] `test_AC_002_004_002_long_history_oldest_turns_dropped_to_fit_budget` — supply small budget + long history + stub embed/vector/chat; assert echoed prompt contains the newest history items and excludes the oldest.
     - [x] `test_question_alone_exceeding_budget_raises_question_too_large` — budget tiny vs question; expect `QuestionTooLargeError`.
     - [x] `test_AC_002_004_001_followup_prompt_includes_prior_topic` — feed history `[user:"Tell me about alpha", assistant:"Alpha is first."]` + question `"tell me more about that"`; assert assembled prompt contains `"Alpha is first."` and `"tell me more about that"`.
   - [x] `backend/tests/integration/test_chat_api.py` (extend)
     - [x] `test_AC_002_004_002_question_too_large_emits_terminal_error_event` — patch `app.state.answer_question` with fake that raises `QuestionTooLargeError`; POST /chat/messages → SSE sequence: empty `token` (with `message_id`) then terminal `error` with `code: "question_too_large"`; no further events; registry cleaned up.
   - [x] `backend/tests/integration/contracts/test_sse_events.py` (extend) — add contract assertion that `question_too_large` is a valid `ChatErrorEventPayload.code` round-trippable through formatter.
   - [x] Run `uv run pytest` — confirm new tests fail with expected reasons (red).

2. **Config — add settings**
   - [x] `backend/src/local_rag/infrastructure/config.py`:
     - [x] Add `chat_input_budget_tokens: int = 4096` (phi3:mini default context).
     - [x] Add `chat_context_reserve_tokens: int = 1500` (retrieved-context + system prompt + generation headroom).
   - [x] One inline `# why` comment near each: rationale = phi3:mini ctx vs reserve for retrieved snippets + answer headroom.

3. **Domain/application — token estimator + trimmer**
   - [x] Create `backend/src/local_rag/application/services/prompt_window.py` with:
     ```python
     CHARS_PER_TOKEN = 4  # heuristic; deterministic + model-agnostic. Real phi3 BPE not exposed offline.

     def estimate_tokens(text: str) -> int:
         if not text:
             return 0
         return (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN

     def trim_history(
         history: list[ChatMessage],
         *,
         budget_tokens: int,
     ) -> list[ChatMessage]:
         """Drop oldest turns until summed estimate <= budget_tokens. Order preserved."""
         remaining = list(history)
         while remaining and _history_tokens(remaining) > budget_tokens:
             remaining.pop(0)
         return remaining
     ```
   - [x] Helper `_history_tokens(list[ChatMessage]) -> int` sums per-message `estimate_tokens(f"{role}: {content}")`.
   - [x] Add `QuestionTooLargeError` to `backend/src/local_rag/application/errors.py` (subclass of `Exception`, descriptive message).

4. **Use case — apply trimming inside `AnswerQuestion`**
   - [x] `application/use_cases/answer_question.py`:
     - [x] Constructor: accept `input_budget_tokens: int`, `context_reserve_tokens: int` (no defaults — wiring supplies). Store on self.
     - [x] At top of `__call__`, compute `question_tokens = estimate_tokens(question)`; if `question_tokens + self._context_reserve_tokens >= self._input_budget_tokens`, raise `QuestionTooLargeError(...)`.
     - [x] In `_prompt_llm` node (after `_assemble_context` populates `rows`/`citations`):
       - [x] Compute `context_tokens = sum(estimate_tokens(row.document) for row in state["rows"])`.
       - [x] `history_budget = self._input_budget_tokens - self._context_reserve_tokens - context_tokens - estimate_tokens(state["question"])`.
       - [x] `state["history"] = trim_history(state["history"], budget_tokens=max(history_budget, 0))`.
     - [x] Existing history rendering uses trimmed list unchanged.
   - [x] Imports updated; no other behaviour shifted.

5. **API — surface `question_too_large` as terminal SSE error**
   - [x] `api/chat.py` `_stream_chat`: extend `try/except` to catch `QuestionTooLargeError` (after the empty `token` event is already emitted, before invoking `answer_question`). Move the `answer_question(...)` call inside an inner try; on `QuestionTooLargeError` yield terminal `error` SSE with `code="question_too_large"`, descriptive message, `recoverable=False`; flow falls into `finally` for registry cleanup.
   - [x] Keep existing `ChatModelError` branch intact.

6. **Wiring — pass new settings into use case**
   - [x] `main.py` `create_app` lifespan: pass `input_budget_tokens=settings.chat_input_budget_tokens`, `context_reserve_tokens=settings.chat_context_reserve_tokens` to `AnswerQuestion(...)`.
   - [x] Update `test_answer_question_chroma.py` constructor call (and any other call sites) to supply the two ints (use generous values, e.g. `input_budget_tokens=4096`, `context_reserve_tokens=512`, so existing behaviour unchanged).

7. **Conventions — extend §8 error table**
   - [x] `.task/plan/00-conventions.md` §8: add row `| question_too_large | error | Latest user question alone exceeds input budget after reserve. Stream ends after empty token + error event. |`.

8. **Frontend** — no code change required (already sends full history). Optional: surface new error code in `chatSession` error path is **out of scope** — generic `error` handler already shows `event.payload.message` (T2.4).

9. **Green + verify**
   - [x] `uv run pytest` — all green (new + existing).
   - [x] `uv run ruff check src tests` + `uv run ruff format --check src tests` — clean.
   - [x] `npm test` + `npm run lint` + `npm run format:check` — clean (no FE change, but run to ensure no regression from accidental shared edits).
   - [x] Tick verification boxes in task header.

10. **Manual smoke**
    - [x] `docker compose up`, navigate to chat UI.
    - [x] Index a small folder; ask `"What is alpha?"`; receive answer.
    - [x] Follow-up `"tell me more about that"`; assert answer addresses prior topic.
    - [x] Tick manual-smoke verification box.

11. **Progress note** — append caveman session note to `.task/progress/PROGRESS.md` per template (what, key decisions, handover).

12. **Task complete** — tick `[x]` after all above pass.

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
