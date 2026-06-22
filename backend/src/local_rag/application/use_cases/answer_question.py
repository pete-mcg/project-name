"""Answer questions using RAG with retrieved documents and conversation history."""

import threading
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from local_rag.application.errors import QuestionTooLargeError
from local_rag.application.ports.chat_model import ChatModelPort
from local_rag.application.ports.embedder import EmbedderPort
from local_rag.application.ports.vector_store import QueryResult, VectorStorePort
from local_rag.domain.citation import Citation


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """A single message in the conversation."""

    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True, slots=True)
class AnswerQuestionResult:
    """Result of answering a question with streamed tokens and citations."""

    answer_tokens_stream: Iterable[str]
    citations: list[Citation]


@dataclass(frozen=True, slots=True)
class RetrievedRow:
    """A document chunk retrieved from the vector store."""

    chunk_id: str
    document: str
    similarity: float
    metadata: dict[str, str]


class AnswerState(TypedDict):
    """State dictionary for the answer generation workflow."""

    question: str
    history: list[ChatMessage]
    query_embedding: list[float]
    raw_result: QueryResult | None
    rows: list[RetrievedRow]
    citations: list[Citation]
    prompt: str


class AnswerQuestion:
    """Use case for answering questions using retrieved documents and conversation history."""

    def __init__(
        self,
        *,
        embedder: EmbedderPort,
        vector_store: VectorStorePort,
        chat_model: ChatModelPort,
        collection_name: str,
        top_k: int,
        min_similarity: float,
        input_budget_tokens: int,
        context_reserve_tokens: int,
        refusal_message: str = "I cannot answer from the available documents.",
    ) -> None:
        """Initialize the answer question use case."""
        self._embedder = embedder
        self._vector_store = vector_store
        self._chat_model = chat_model
        self._collection_name = collection_name
        self._top_k = top_k
        self._min_similarity = min_similarity
        self._input_budget_tokens = input_budget_tokens
        self._context_reserve_tokens = context_reserve_tokens
        self._refusal_message = refusal_message
        self._graph = self._build_graph()

    def __call__(
        self,
        *,
        question: str,
        conversation_history: list[ChatMessage] | None = None,
        cancellation_event: threading.Event | None = None,
        model_name: str | None = None,
    ) -> AnswerQuestionResult:
        """Generate an answer to the question using retrieved documents."""
        from local_rag.application.services.prompt_window import estimate_tokens

        question_tokens = estimate_tokens(question)
        if question_tokens + self._context_reserve_tokens >= self._input_budget_tokens:
            raise QuestionTooLargeError(
                "Question alone exceeds input budget after reserve."
            )

        state: AnswerState = {
            "question": question,
            "history": conversation_history or [],
            "query_embedding": [],
            "raw_result": None,
            "rows": [],
            "citations": [],
            "prompt": "",
        }
        final = self._graph.invoke(state)
        citations = final["citations"]
        if not citations:
            return AnswerQuestionResult(
                answer_tokens_stream=iter([self._refusal_message]),
                citations=[],
            )
        return AnswerQuestionResult(
            answer_tokens_stream=self._chat_model.stream(
                prompt=final["prompt"],
                cancellation_event=cancellation_event,
                model=model_name,
            ),
            citations=citations,
        )

    def _build_graph(self) -> CompiledStateGraph[Any, None, Any, Any]:
        """Build the workflow graph for question answering."""
        graph = StateGraph(cast(Any, AnswerState))
        graph.add_node("embed_query", self._embed_query)
        graph.add_node("vector_search", self._vector_search)
        graph.add_node("assemble_context", self._assemble_context)
        graph.add_node("prompt_llm", self._prompt_llm)
        graph.add_edge(START, "embed_query")
        graph.add_edge("embed_query", "vector_search")
        graph.add_edge("vector_search", "assemble_context")
        graph.add_edge("assemble_context", "prompt_llm")
        graph.add_edge("prompt_llm", END)
        return graph.compile()

    def _embed_query(self, state: AnswerState) -> AnswerState:
        """Embed the question using the embedder."""
        state["query_embedding"] = self._embedder.embed(texts=[state["question"]])[0]
        return state

    def _vector_search(self, state: AnswerState) -> AnswerState:
        """Search the vector store for relevant documents."""
        collection = self._vector_store.get_or_create_collection(
            name=self._collection_name
        )
        state["raw_result"] = self._vector_store.query(
            collection,
            query_embeddings=[state["query_embedding"]],
            n_results=self._top_k,
        )
        return state

    def _assemble_context(self, state: AnswerState) -> AnswerState:
        """Filter and assemble retrieved documents into citations."""
        result = state["raw_result"]
        if result is None:
            return state

        rows: list[RetrievedRow] = []
        ids = _first(result.ids)
        documents = _first(result.documents)
        distances = _first(result.distances)
        metadatas = _first(result.metadatas)
        for chunk_id, document, distance, metadata in zip(
            ids, documents, distances, metadatas, strict=False
        ):
            similarity = 1.0 - distance
            if similarity >= self._min_similarity:
                rows.append(
                    RetrievedRow(
                        chunk_id=chunk_id,
                        document=document,
                        similarity=similarity,
                        metadata=metadata or {},
                    )
                )

        state["rows"] = rows
        state["citations"] = [
            Citation(
                source_filename=Path(row.metadata.get("source_path", "")).name,
                snippet=row.document,
                source_path=row.metadata.get("source_path", ""),
                chunk_id=row.chunk_id,
                ordinal=_parse_ordinal(row.metadata.get("ordinal")),
            )
            for row in rows
        ]
        return state

    def _prompt_llm(self, state: AnswerState) -> AnswerState:
        """Construct the prompt with context and conversation history."""
        if not state["citations"]:
            return state

        from local_rag.application.services.prompt_window import (
            estimate_tokens,
            trim_history,
        )

        context_blocks = []
        for index, row in enumerate(state["rows"], start=1):
            source = state["citations"][index - 1].source_filename
            context_blocks.append(
                f"Citation {index}\nSource: {source}\nSnippet:\n{row.document}"
            )

        context_tokens = sum(estimate_tokens(row.document) for row in state["rows"])
        history_budget = (
            self._input_budget_tokens
            - self._context_reserve_tokens
            - context_tokens
            - estimate_tokens(state["question"])
        )
        state["history"] = trim_history(
            state["history"], budget_tokens=max(history_budget, 0)
        )

        history_block = ""
        if state["history"]:
            lines = [
                f"{message.role}: {message.content}" for message in state["history"]
            ]
            history_block = "\n\nConversation history:\n" + "\n".join(lines)

        state["prompt"] = (
            "Answer the question using only the retrieved document snippets. "
            "If the snippets do not contain the answer, say you cannot answer from the "
            "available documents. Cite supporting snippets by citation number.\n\n"
            "Retrieved context:\n"
            + "\n\n".join(context_blocks)
            + history_block
            + f"\n\nQuestion: {state['question']}\nAnswer:"
        )
        return state


def _first(values: list[list[Any]]) -> list[Any]:
    """Extract the first inner list or return empty list if none exists."""
    if not values:
        return []
    return values[0]


def _parse_ordinal(value: str | None) -> int | None:
    """Parse a string value to an integer ordinal or return None."""
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None
