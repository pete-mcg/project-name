# Phase 2 — Chat with Documents (EPIC-002)

**Goal:** Let the user ask questions, receive streamed answers from `phi3:mini` via Ollama grounded in their indexed documents, with inline citations and multi-turn context.

**Phase entry:** Phase 1 complete; documents are indexable and queryable from Chroma.

**Phase exit:** A user can have a multi-turn conversation, see tokens stream in, click a citation to expand its snippet, and stop generation mid-stream. Phase ends with a Playwright golden-path test.

---

### T2.1 — Retrieval & answer-generation graph (LangGraph) (US-002-001, US-002-003 backend)
- **User stories covered:** US-002-001, US-002-003 (citation construction)
- **Acceptance criteria covered:** AC-002-001-001, AC-002-001-002, AC-002-003-001, AC-002-003-003, AC-002-003-004
- **Depends on:** T1.4
- **Inputs:** populated Chroma collection; Ollama reachable with `phi3:mini`.
- **Outputs:**
  - A **LangGraph** RAG graph: `embed-query → vector-search → assemble-context → prompt-llm → emit-answer-with-citations`.
  - Application use case `AnswerQuestion(question, conversation_history)` returning a structured result: `{ answer_tokens_stream, citations: [{ source_filename, snippet, ...attribution }] }`.
  - Guardrail: if the top-K retrieval scores fall below a configurable threshold, the use case produces a "cannot answer from available documents" response with zero citations (AC-002-001-002, AC-002-003-004). Threshold guidance: choose a single canonical similarity metric (recommended: cosine similarity over L2-normalised embeddings), document it in code, expose threshold + top-K as env vars with sensible defaults. Tests MUST stub the vector port so the threshold can be deterministically crossed (no flaky tests on real embeddings).
  - Citation construction must preserve **one citation per distinct snippet** even when multiple snippets share a source file (AC-002-003-003).
- **TDD notes:**
  - Unit tests with fakes for the embedding, vector-search, and LLM ports. Cover: relevant result produces grounded answer + citations; no-result-above-threshold produces refusal + no citations; same-file multiple snippets produce multiple citations.
  - Integration test against real Chroma (temp) with seeded vectors and a stub LLM port that echoes the assembled prompt — assert the prompt contains the expected snippets and the citations are correctly attributed.
- **Verification:** `uv run pytest` green; the three ACs covered by named tests.
- **Out of scope:** HTTP streaming transport (T2.2), conversation persistence (Phase 3), context windowing (T2.6 — keep history handling minimal here).

---

### T2.2 — Chat endpoint with SSE streaming, history pass-through, basic guardrails
- **User stories covered:** US-002-001, US-002-002
- **Acceptance criteria covered:** AC-002-001-003 (empty input), AC-002-002-001, AC-002-002-003 (lost mid-stream), AC-002-004-003 (no history → no prior context)
- **Depends on:** T2.1, T1.6
- **Inputs:** answer use case, indexing scheduler.
- **Outputs:**
  - `POST /chat/messages` endpoint accepting `{ conversation_id?, question, history: Message[] }` (history MAY be empty) and responding with an **SSE stream** following the event protocol fixed in `00-conventions.md` §8 (`token`, `citation`, `warning`, `error`, `done`).
  - Server-assigned `message_id` emitted in the first event of the stream so a stop call (T2.3) can target it. The endpoint must register the in-flight message in an in-process cancellation registry keyed by `message_id` (concurrent chats supported; collisions impossible by construction).
  - Validation: empty/whitespace `question` → HTTP 400 with code `empty_input` (no stream opened) (AC-002-001-003).
  - Mid-stream LLM failure → terminal `error` event with code `llm_stream_lost`; partial tokens already emitted remain valid client-side (AC-002-002-003).
  - History pass-through: when `history` is empty, no prior conversation context is included in the prompt (AC-002-004-003). The trimming policy for non-empty history is added in T2.6; this task simply passes history through to the use case verbatim.
- **TDD notes:**
  - Integration tests covering: empty question → 400; happy path → ordered token + citation events then `done`; mid-stream LLM failure → token events then `error` with code `llm_stream_lost`; history=[] does not affect the prompt seen by the stub LLM.
- **Verification:** `uv run pytest` green; manual `curl -N` against the endpoint streams tokens.
- **Out of scope:** indexing-in-progress guardrail (T2.2b), stop endpoint (T2.3), persistence (Phase 3), context trimming (T2.6).

---

### T2.2b — Chat guardrail: indexing-in-progress refusal
- **User stories covered:** US-002-001
- **Acceptance criteria covered:** AC-002-001-004
- **Depends on:** T2.2, T1.6
- **Inputs:** chat endpoint, indexing scheduler, document-count endpoint.
- **Outputs:**
  - Before opening the SSE stream, the chat endpoint checks: is indexing running AND are there zero queryable documents in the vector store? If yes, the endpoint immediately emits a single terminal `error` event with code `indexing_in_progress` and closes the stream (AC-002-001-004). If indexing is running but prior queryable vectors exist, the request proceeds normally.
- **TDD notes:**
  - Integration test: scheduler reports running + zero documents → `error` event, no tokens.
  - Integration test: scheduler reports running + non-zero documents → normal stream proceeds.
- **Verification:** Tests green.
- **Out of scope:** UI handling of this error (T2.4 already shows generic error inline).

---

### T2.3 — Stop-generation endpoint & cancellation plumbing (US-002-002)
- **User stories covered:** US-002-002
- **Acceptance criteria covered:** AC-002-002-002
- **Depends on:** T2.2
- **Inputs:** working chat endpoint with `message_id`.
- **Outputs:**
  - `POST /chat/messages/{message_id}/stop` endpoint that signals the in-flight generation to cancel.
  - Cancellation mechanism plumbed from the API down to the LLM call (e.g. cooperative cancellation token / async cancellation). On cancel, the SSE stream closes cleanly with a final `done` event marked as stopped; tokens already emitted remain valid.
- **TDD notes:**
  - Integration test that starts a generation against a stub LLM that yields tokens slowly, calls stop after N tokens, asserts the stream ends and the next test can verify no further tokens were produced.
  - Concurrency: stop for an unknown id returns 404; stop for an already-finished message returns 204/200 idempotently (implementer's choice as long as it's documented and tested).
- **Verification:** Tests green.
- **Out of scope:** UI stop button (T2.4).

---

### T2.4 — Chat UI: input, message list, streaming display, stop button (US-002-001, US-002-002)
- **User stories covered:** US-002-001, US-002-002
- **Acceptance criteria covered:** AC-002-001-001 (UI), AC-002-001-003 (input disabled when empty), AC-002-002-001, AC-002-002-002, AC-002-002-003
- **Depends on:** T2.3, T1.2
- **Inputs:** chat endpoint, stop endpoint.
- **Outputs:**
  - `pages/chat/` as the default route.
  - `widgets/chat-panel/` composing a message list and the input bar.
  - `features/send-message/` opening an SSE connection, accumulating tokens into the in-flight assistant message, and finalising it on `done`.
  - `features/stop-generation/` exposing a stop button that is visible only while a message is streaming; clicking it calls the stop endpoint and freezes the partial message visibly preserved (AC-002-002-002).
  - On a mid-stream `error` event, the partial message stays in the conversation and an inline error notice is shown (AC-002-002-003).
  - The send button is disabled / submission blocked when the input is empty or whitespace (AC-002-001-003).
- **TDD notes:**
  - Vitest tests using a mock SSE source covering: tokens stream into the bubble; stop button appears mid-stream; clicking stop calls the stop endpoint and freezes the bubble; mid-stream error retains partial bubble and shows error.
  - Test empty-input submission prevention.
- **Verification:** `npm test` green; manual smoke shows streaming + stop behaviour.
- **Out of scope:** citations UI (T2.5), persistence (Phase 3).

---

### T2.5 — Citations UI: inline markers, expandable snippets, no-citation case (US-002-003)
- **User stories covered:** US-002-003
- **Acceptance criteria covered:** AC-002-003-001, AC-002-003-002, AC-002-003-003, AC-002-003-004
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
- **Verification:** `npm test` green; visual check against compose.
- **Out of scope:** persistence (Phase 3).

---

### T2.6 — Multi-turn context handling with window-trimming
- **User stories covered:** US-002-004
- **Acceptance criteria covered:** AC-002-004-001, AC-002-004-002
- **Depends on:** T2.2, T2.4
- **Inputs:** chat endpoint already accepts history (from T2.2); UI already sends in-memory history (from T2.4).
- **Outputs:**
  - Trimming policy that, when assembling the prompt, drops the **oldest turns** until the request fits within a configurable input budget (AC-002-004-002). Two parameters must be configurable: (a) the model's input-budget in tokens — defaulted from the selected chat model's known context length where derivable, otherwise falling back to a conservative env-var default; (b) a margin reserved for the retrieved context and the system prompt. Token counting must be deterministic and unit-testable (a simple tokeniser or a model-specific one — implementer's choice).
  - The most recent user turn is always retained; if it alone exceeds the budget the endpoint emits a terminal `error` event with a descriptive message (extending the error code taxonomy in conventions §8 if needed).
- **TDD notes:**
  - Unit tests: short history fits unchanged; long history drops oldest first; most recent user turn always retained; over-large lone turn produces a structured error.
  - Integration test for AC-002-004-001: follow-up referring to a previous turn produces an answer that addresses the prior topic (stub LLM echoes its assembled prompt; assertion checks prior content is present).
  - AC-002-004-003 is already covered by T2.2's tests; do not duplicate.
- **Verification:** Tests green; manual: ask "tell me more about that" after a first answer → reply addresses prior topic.
- **Out of scope:** persistence of conversations (Phase 3).

---

### T2.7 — E2E golden-path for chat (Playwright)
- **User stories covered:** EPIC-002 as a whole
- **Acceptance criteria covered:** integration of AC-002-001-001, AC-002-002-001, AC-002-003-001
- **Depends on:** T2.1 – T2.6, T1.7
- **Inputs:** complete chat slice + ingestion slice running.
- **Outputs:**
  - Playwright spec that seeds a tiny known document, runs indexing, asks a question whose answer is in the document, asserts tokens stream in, the final answer matches expectations (loose match), and at least one citation referencing the seeded file is visible and expandable.
- **TDD notes:** Write the spec first.
- **Verification:** `npx playwright test` green.
- **Out of scope:** edge-case E2E.

---

## Phase 2 exit criteria

- All EPIC-002 acceptance criteria covered by tests.
- Stop button works against a real stream.
- E2E golden path passes.
