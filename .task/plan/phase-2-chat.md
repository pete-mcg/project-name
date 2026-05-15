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

#### T2.1 — Detailed Plan
1. **Confirm existing retrieval shape before editing.**
   - Read `backend/src/local_rag/application/ports/vector_store.py`, `backend/src/local_rag/infrastructure/vector/chroma_client.py`, `backend/src/local_rag/application/ports/embedder.py`, `backend/src/local_rag/infrastructure/config.py`, and `backend/src/local_rag/main.py`.
   - Keep this task backend-only. Do not add HTTP routes, SSE events, frontend code, persistence, or conversation trimming.

2. **Write unit tests first for the application use case.**
   - Add `backend/tests/unit/application/use_cases/test_answer_question.py`.
   - Use fakes for embedder, vector store, and LLM; do not call Chroma or Ollama in unit tests.
   - Cover these named tests:
     - `test_AC_002_001_001_relevant_result_returns_grounded_answer_and_citations`
     - `test_AC_002_001_002_no_result_above_threshold_returns_refusal_without_citations`
     - `test_AC_002_003_003_same_source_distinct_snippets_remain_distinct_citations`
   - Fake vector results must deterministically cross/fail threshold. Use cosine-distance semantics where lower distance is better, similarity is `1.0 - distance`, and threshold comparison is `similarity >= min_similarity`.
   - Assert query embedding text equals the user question, vector search uses configured `top_k`, the LLM prompt contains retrieved snippets, refusal path does not call the LLM, and citations preserve source filename/snippet/metadata.

3. **Add answer-domain/application models.**
   - Create `backend/src/local_rag/domain/citation.py` with frozen, slotted dataclass:
     ```python
     @dataclass(frozen=True, slots=True)
     class Citation:
         source_filename: str
         snippet: str
         source_path: str
         chunk_id: str
         ordinal: int | None
     ```
   - Create `backend/src/local_rag/application/use_cases/answer_question.py` with:
     ```python
     @dataclass(frozen=True, slots=True)
     class ChatMessage:
         role: Literal["user", "assistant"]
         content: str

     @dataclass(frozen=True, slots=True)
     class AnswerQuestionResult:
         answer_tokens_stream: Iterable[str]
         citations: list[Citation]
     ```
   - Keep history handling minimal: accept `conversation_history: list[ChatMessage] | None = None`, include it verbatim in the prompt only when non-empty, and do not trim or persist it.

4. **Define the LLM port in the application layer.**
   - Add `backend/src/local_rag/application/ports/chat_model.py`.
   - Define:
     ```python
     class ChatModelError(Exception):
         ...

     class ChatModelPort(Protocol):
         def stream(self, *, prompt: str) -> Iterable[str]: ...
     ```
   - Do not implement the Ollama chat adapter yet unless needed by tests; this task can be completed with the port and use case. If adding the adapter, put it in `infrastructure/llm/ollama_chat_model.py` and cover it with `httpx.MockTransport` unit tests only.

5. **Extend vector query data to include metadata.**
   - Update `QueryResult` in `application/ports/vector_store.py` to include:
     ```python
     metadatas: list[list[dict[str, str]]]
     ```
   - Update `ChromaVectorStore.query(...)` to call:
     ```python
     collection.query(
         query_embeddings=query_embeddings,
         n_results=n_results,
         include=["documents", "distances", "metadatas"],
     )
     ```
   - Return `metadatas=raw.get("metadatas", [])`.
   - Check all existing fake vector stores/tests still construct `QueryResult` correctly or never instantiate it.

6. **Implement `AnswerQuestion` minimum behavior.**
   - Constructor dependencies:
     - `embedder: EmbedderPort`
     - `vector_store: VectorStorePort`
     - `chat_model: ChatModelPort`
     - `collection_name: str`
     - `top_k: int`
     - `min_similarity: float`
     - `refusal_message: str = "I cannot answer from the available documents."`
   - Call flow:
     1. Embed `[question]`.
     2. Get Chroma collection by configured name.
     3. Query vector store with one query embedding and `top_k`.
     4. Flatten only the first query result set (`ids[0]`, `documents[0]`, `distances[0]`, `metadatas[0]`).
     5. Convert each distance to similarity as `1.0 - distance`.
     6. Keep rows where `similarity >= min_similarity`.
     7. If none remain, return `AnswerQuestionResult(answer_tokens_stream=iter([refusal_message]), citations=[])`.
     8. Build one citation per retained row, not one per source file. Use `Path(source_path).name` for `source_filename`; snippet is the document text; `ordinal` parses metadata `"ordinal"` to `int` when possible, otherwise `None`.
     9. Build a prompt containing: grounding instruction, retrieved context blocks with citation numbers/source filenames/snippets, optional conversation history, and the question.
     10. Return the chat model token iterable and the citations list.
   - Keep the use case synchronous to match existing ports. T2.2 owns async/SSE adaptation.

7. **Add settings for retrieval config.**
   - In `infrastructure/config.py`, add:
     ```python
     retrieval_top_k: int = 4
     retrieval_min_similarity: float = 0.3
     ollama_chat_model: str = "phi3:mini"
     ```
   - Environment variable names become `LOCAL_RAG_RETRIEVAL_TOP_K`, `LOCAL_RAG_RETRIEVAL_MIN_SIMILARITY`, and `LOCAL_RAG_OLLAMA_CHAT_MODEL`.
   - Add matching entries to `.env.example` if that file exists.

8. **Write integration test against real Chroma.**
   - Add `backend/tests/integration/test_answer_question_chroma.py`.
   - Use `ChromaVectorStore(tmp_path / "chroma")` and seed a temp collection directly with known embeddings/documents/metadata. Do not use real Ollama.
   - Use a stub embedder returning the exact query vector and a stub chat model that yields the assembled prompt as one token.
   - Cover prompt assembly and citation attribution in a named test:
     - `test_AC_002_001_001_real_chroma_retrieval_builds_prompt_and_citations`
   - Seed at least two rows from the same file with different snippets and assert citations remain distinct if both pass threshold.

9. **Wire use case into app state for T2.2 without exposing an endpoint.**
   - In `main.py`, build `AnswerQuestion` during lifespan using existing `embedder`, `vector_store`, and settings.
   - If an Ollama chat adapter was not added in this task, create a tiny private placeholder only if required by typing/tests is not acceptable; otherwise leave wiring until T2.2. Prefer not to add unreachable runtime paths.
   - If wiring is added, store as `app.state.answer_question` and do not include any router.

10. **Run verification.**
    - Run:
      ```powershell
      uv run pytest
      uv run ruff check src tests
      uv run ruff format --check src tests
      ```
    - Do not run frontend tests unless frontend files were touched.
    - Tick T2.1 verification boxes and task complete only after the implementation agent has passing verification.

11. **Append progress notes after implementation.**
    - Add a new section to `.task/progress/PROGRESS.md` for T2.1.
    - Record threshold metric decision: cosine-distance style over L2-normalised embeddings, `similarity = 1.0 - distance`, lower Chroma distance means more relevant.
    - Record any adapter/wiring choice so T2.2 can reuse it.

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
  - [ ] `uv run pytest` green
  - [ ] Manual `curl -N` streams tokens
- **Out of scope:** indexing-in-progress guardrail (T2.2b), stop endpoint (T2.3), persistence (Phase 3), context trimming (T2.6).
- **Task complete:** [ ]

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
