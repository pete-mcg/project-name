import threading
from collections.abc import Iterable
from dataclasses import dataclass, field

from local_rag.application.errors import QuestionTooLargeError
from local_rag.application.ports.vector_store import QueryResult, SourceSnapshot
from local_rag.application.use_cases.answer_question import AnswerQuestion, ChatMessage

Collection = dict[str, str]


class FakeEmbedder:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed(self, *, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [[0.1, 0.2, 0.3]]


@dataclass
class FakeVectorStore:
    result: QueryResult
    calls: list[tuple[str, dict[str, object]]] = field(default_factory=list)

    def get_or_create_collection(self, name: str) -> Collection:
        self.calls.append(("get_or_create_collection", {"name": name}))
        return {"name": name}

    def query(
        self,
        collection: Collection,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> QueryResult:
        self.calls.append(
            (
                "query",
                {
                    "collection": collection,
                    "query_embeddings": query_embeddings,
                    "n_results": n_results,
                },
            )
        )
        return self.result

    def add(
        self,
        collection: Collection,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        raise NotImplementedError

    def upsert(
        self,
        collection: Collection,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        raise NotImplementedError

    def delete_by_source_path(
        self, collection: Collection, *, source_path: str
    ) -> None:
        raise NotImplementedError

    def delete_by_run_id(self, collection: Collection, *, run_id: str) -> None:
        raise NotImplementedError

    def snapshot_by_source_path(
        self, collection: Collection, *, source_path: str
    ) -> SourceSnapshot:
        raise NotImplementedError

    def restore_snapshot(
        self, collection: Collection, *, snapshot: SourceSnapshot
    ) -> None:
        raise NotImplementedError

    def count_distinct_source_paths(self, collection: Collection) -> int:
        raise NotImplementedError


class FakeChatModel:
    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.cancellation_events: list[threading.Event | None] = []

    def stream(
        self,
        *,
        prompt: str,
        cancellation_event: threading.Event | None = None,
        model: str | None = None,
    ) -> Iterable[str]:
        self.prompts.append(prompt)
        self.cancellation_events.append(cancellation_event)
        self.models: list[str | None] = getattr(self, "models", [])
        self.models.append(model)
        return iter(["grounded ", "answer"])


def _use_case(
    result: QueryResult,
    *,
    input_budget_tokens: int = 4096,
    context_reserve_tokens: int = 512,
) -> tuple[AnswerQuestion, FakeEmbedder, FakeVectorStore, FakeChatModel]:
    embedder = FakeEmbedder()
    vector_store = FakeVectorStore(result=result)
    chat_model = FakeChatModel()
    return (
        AnswerQuestion(
            embedder=embedder,
            vector_store=vector_store,
            chat_model=chat_model,
            collection_name="documents",
            top_k=3,
            min_similarity=0.7,
            input_budget_tokens=input_budget_tokens,
            context_reserve_tokens=context_reserve_tokens,
        ),
        embedder,
        vector_store,
        chat_model,
    )


def test_answer_question__relevant_result__returns_grounded_answer_and_citations__ac_002_001_001() -> (
    None
):
    uc, embedder, vector_store, chat_model = _use_case(
        QueryResult(
            ids=[["chunk-1"]],
            documents=[["Alice keeps the backup key in the blue binder."]],
            distances=[[0.2]],
            metadatas=[
                [
                    {
                        "source_path": "/docs/home-notes.txt",
                        "ordinal": "4",
                        "topic": "backup",
                    }
                ]
            ],
        )
    )

    result = uc(question="Where is the backup key?")

    assert list(result.answer_tokens_stream) == ["grounded ", "answer"]
    assert embedder.calls == [["Where is the backup key?"]]
    assert vector_store.calls[1][1]["n_results"] == 3
    assert vector_store.calls[1][1]["query_embeddings"] == [[0.1, 0.2, 0.3]]
    assert "Alice keeps the backup key in the blue binder." in chat_model.prompts[0]
    assert "Where is the backup key?" in chat_model.prompts[0]
    assert result.citations[0].source_filename == "home-notes.txt"
    assert (
        result.citations[0].snippet == "Alice keeps the backup key in the blue binder."
    )
    assert result.citations[0].source_path == "/docs/home-notes.txt"
    assert result.citations[0].chunk_id == "chunk-1"
    assert result.citations[0].ordinal == 4


def test_answer_question__no_result_above_threshold__returns_refusal_without_citations__ac_002_001_002() -> (
    None
):
    uc, _, _, chat_model = _use_case(
        QueryResult(
            ids=[["chunk-1"]],
            documents=[["Unrelated content."]],
            distances=[[0.5]],
            metadatas=[[{"source_path": "/docs/other.txt", "ordinal": "0"}]],
        )
    )

    result = uc(question="Where is the backup key?")

    assert list(result.answer_tokens_stream) == [
        "I cannot answer from the available documents."
    ]
    assert result.citations == []
    assert chat_model.prompts == []


def test_answer_question__same_source_distinct_snippets__keeps_distinct_citations__ac_002_003_003() -> (
    None
):
    uc, _, _, chat_model = _use_case(
        QueryResult(
            ids=[["chunk-1", "chunk-2"]],
            documents=[["Blue binder is in the office.", "Spare key is in page 12."]],
            distances=[[0.1, 0.2]],
            metadatas=[
                [
                    {"source_path": "/docs/home-notes.txt", "ordinal": "1"},
                    {"source_path": "/docs/home-notes.txt", "ordinal": "2"},
                ]
            ],
        )
    )

    result = uc(question="Where is the spare key?")

    assert [citation.source_filename for citation in result.citations] == [
        "home-notes.txt",
        "home-notes.txt",
    ]
    assert [citation.snippet for citation in result.citations] == [
        "Blue binder is in the office.",
        "Spare key is in page 12.",
    ]
    assert "Citation 1" in chat_model.prompts[0]
    assert "Citation 2" in chat_model.prompts[0]


def test_answer_question__cancellation_event_set__reaches_chat_model_stream() -> None:
    uc, _, _, chat_model = _use_case(
        QueryResult(
            ids=[["chunk-1"]],
            documents=[["Blue binder is in the office."]],
            distances=[[0.1]],
            metadatas=[[{"source_path": "/docs/home-notes.txt", "ordinal": "1"}]],
        )
    )
    cancellation_event = threading.Event()

    result = uc(
        question="Where is the binder?",
        cancellation_event=cancellation_event,
    )
    list(result.answer_tokens_stream)

    assert chat_model.cancellation_events == [cancellation_event]


def _single_row_result(document: str = "Alpha is first.") -> QueryResult:
    return QueryResult(
        ids=[["chunk-1"]],
        documents=[[document]],
        distances=[[0.1]],
        metadatas=[[{"source_path": "/docs/alpha.txt", "ordinal": "1"}]],
    )


def test_answer_question__long_history_exceeds_budget__drops_oldest_turns__ac_002_004_002() -> (
    None
):
    uc, _, _, chat_model = _use_case(
        _single_row_result(),
        input_budget_tokens=100,
        context_reserve_tokens=50,
    )
    history = [
        ChatMessage(role="user", content="OLDEST-" + "x" * 200),
        ChatMessage(role="assistant", content="MID-" + "y" * 200),
        ChatMessage(role="user", content="NEWEST"),
    ]

    uc(question="Q?", conversation_history=history)

    prompt = chat_model.prompts[0]
    assert "NEWEST" in prompt
    assert "OLDEST-" not in prompt


def test_answer_question__question_alone_exceeding_budget__raises_question_too_large() -> (
    None
):
    uc, _, _, _ = _use_case(
        _single_row_result(),
        input_budget_tokens=20,
        context_reserve_tokens=10,
    )
    try:
        uc(question="X" * 400)
    except QuestionTooLargeError:
        return
    raise AssertionError("expected QuestionTooLargeError")


def test_answer_question__followup_question_asked__includes_prior_topic_in_prompt__ac_002_004_001() -> (
    None
):
    uc, _, _, chat_model = _use_case(_single_row_result())
    history = [
        ChatMessage(role="user", content="Tell me about alpha"),
        ChatMessage(role="assistant", content="Alpha is first."),
    ]

    uc(question="tell me more about that", conversation_history=history)

    prompt = chat_model.prompts[0]
    assert "Alpha is first." in prompt
    assert "tell me more about that" in prompt
