import json
import threading
from collections.abc import AsyncGenerator, AsyncIterator, Iterator
from contextlib import asynccontextmanager
from pathlib import Path

from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from local_rag.api.chat import AnswerQuestionPort, _stream_chat
from local_rag.application.errors import QuestionTooLargeError
from local_rag.application.ports.chat_model import ChatModelError
from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
)
from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatus
from local_rag.application.services.chat_persistence import open_session
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.application.use_cases.answer_question import (
    AnswerQuestionResult,
    ChatMessage,
)
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import ConversationDetail, ConversationSummary
from local_rag.infrastructure.clock import SystemClock
from local_rag.infrastructure.config import Settings


class StubRuntimeStatusProbe:
    def __init__(self, results: list[LlmRuntimeStatus] | None = None) -> None:
        self._results = (
            list(results)
            if results
            else [
                LlmRuntimeStatus(
                    reachable=True,
                    start_command="ollama serve",
                    models=("phi3:mini",),
                )
            ]
        )
        self.calls = 0

    def check(self) -> LlmRuntimeStatus:
        self.calls += 1
        if len(self._results) == 1:
            return self._results[0]
        return self._results.pop(0)


class FakeAnswerQuestion:
    def __init__(
        self,
        *,
        tokens: list[str] | None = None,
        citations: list[Citation] | None = None,
        fail_after_first: bool = False,
    ) -> None:
        self.tokens = tokens or []
        self.citations = citations or []
        self.fail_after_first = fail_after_first
        self.calls: list[tuple[str, list[ChatMessage]]] = []
        self.model_names: list[str | None] = []

    def __call__(
        self,
        *,
        question: str,
        conversation_history: list[ChatMessage] | None = None,
        cancellation_event: threading.Event | None = None,
        model_name: str | None = None,
    ) -> AnswerQuestionResult:
        self.calls.append((question, conversation_history or []))
        self.model_names.append(model_name)
        return AnswerQuestionResult(
            answer_tokens_stream=self._stream_tokens(),
            citations=self.citations,
        )

    def _stream_tokens(self) -> Iterator[str]:
        for index, token in enumerate(self.tokens):
            yield token
            if self.fail_after_first and index == 0:
                raise ChatModelError("lost")


class StopAwareAnswerQuestion:
    def __init__(self) -> None:
        self.first_token_emitted = threading.Event()
        self.cancel_observed = threading.Event()

    def __call__(
        self,
        *,
        question: str,
        conversation_history: list[ChatMessage] | None = None,
        cancellation_event: threading.Event | None = None,
        model_name: str | None = None,
    ) -> AnswerQuestionResult:
        return AnswerQuestionResult(
            answer_tokens_stream=self._stream_tokens(cancellation_event),
            citations=[
                Citation(
                    source_filename="notes.txt",
                    snippet="should not emit after stop",
                    source_path="/docs/notes.txt",
                    chunk_id="chunk-1",
                    ordinal=1,
                )
            ],
        )

    def _stream_tokens(
        self,
        cancellation_event: threading.Event | None,
    ) -> Iterator[str]:
        yield "one"
        self.first_token_emitted.set()
        assert cancellation_event is not None
        cancellation_event.wait(timeout=2)
        self.cancel_observed.set()
        if not cancellation_event.is_set():
            yield "two"


class RunningScheduler:
    def is_running(self) -> bool:
        return True


class FailingConversationRepository:
    def create_conversation(self, **_kwargs):
        raise ConversationRepositoryError("ro")

    def append_user_message(self, **_kwargs):
        raise ConversationRepositoryError("ro")

    def append_assistant_message(self, **_kwargs):
        raise ConversationRepositoryError("ro")

    def conversation_exists(self, **_kwargs):
        return False

    def list_conversations(self) -> list[ConversationSummary]:
        return []

    def get_conversation(self, **_kwargs) -> ConversationDetail | None:
        return None

    def delete_conversation(self, **_kwargs):
        return False


def _settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


JsonPayload = dict[str, object]
SseEvent = tuple[str, JsonPayload]


@asynccontextmanager
async def _client_with_fake(
    tmp_path: Path,
    fake: AnswerQuestionPort,
    scheduler: IndexingScheduler | RunningScheduler | None = None,
    probe: StubRuntimeStatusProbe | None = None,
) -> AsyncGenerator[tuple[AsyncClient, FastAPI]]:
    from local_rag.main import create_app

    app = create_app(
        settings_override=_settings(tmp_path),
        embedder_override=object(),
        scheduler_override=scheduler,
        llm_runtime_status_probe_override=probe or StubRuntimeStatusProbe(),
    )
    async with LifespanManager(app):
        app.state.answer_question = fake
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client, app


def parse_sse_events(text: str) -> list[SseEvent]:
    events: list[SseEvent] = []
    for raw_event in text.strip().split("\n\n"):
        lines = raw_event.splitlines()
        event_name = lines[0].removeprefix("event: ")
        data = lines[1].removeprefix("data: ")
        events.append((event_name, json.loads(data)))
    return events


def parse_sse_event(text: str) -> SseEvent:
    return parse_sse_events(text)[0]


async def _iter_sse_events(response: Response) -> AsyncIterator[SseEvent]:
    buffer = ""
    async for chunk in response.aiter_text():
        buffer += chunk
        while "\n\n" in buffer:
            raw_event, buffer = buffer.split("\n\n", 1)
            lines = raw_event.splitlines()
            event_name = lines[0].removeprefix("event: ")
            data = lines[1].removeprefix("data: ")
            yield event_name, json.loads(data)


def _failing_persistence_factory_provider():
    repo = FailingConversationRepository()
    clock = SystemClock()

    def factory(conversation_id: str | None):
        return open_session(
            repository=repo, clock=clock, conversation_id=conversation_id
        )

    return factory


async def test_chat_api__empty_question__returns_400_empty_input_without_stream__ac_002_001_003(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["unused"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        empty = await client.post(
            "/chat/messages", json={"question": "", "history": []}
        )
        whitespace = await client.post(
            "/chat/messages", json={"question": "   ", "history": []}
        )

    assert empty.status_code == 400
    assert empty.json()["detail"]["code"] == "empty_input"
    assert whitespace.status_code == 400
    assert whitespace.json()["detail"]["code"] == "empty_input"
    assert fake.calls == []


async def test_chat_api__happy_path__streams_token_citation_done_in_order__ac_002_002_001(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(
        tokens=["Hel", "lo"],
        citations=[
            Citation(
                source_filename="notes.txt",
                snippet="hello source",
                source_path="/docs/notes.txt",
                chunk_id="chunk-1",
                ordinal=1,
            )
        ],
    )

    async with _client_with_fake(tmp_path, fake) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]
        registry = app.state.chat_cancellation_registry

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert message_id
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        ("token", {"messageId": message_id, "token": "Hel"}),
        ("token", {"messageId": message_id, "token": "lo"}),
        (
            "citation",
            {
                "messageId": message_id,
                "sourceFilename": "notes.txt",
                "snippet": "hello source",
                "sourcePath": "/docs/notes.txt",
                "chunkId": "chunk-1",
                "ordinal": 1,
            },
        ),
        ("done", {"messageId": message_id, "status": "complete"}),
    ]
    assert registry.get(message_id) is None
    assert conversation_id


async def test_chat_api__mid_stream_llm_failure__preserves_partial_tokens_then_error__ac_002_002_003(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["partial"], fail_after_first=True)

    async with _client_with_fake(tmp_path, fake) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]
        registry = app.state.chat_cancellation_registry

    assert response.status_code == 200
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        ("token", {"messageId": message_id, "token": "partial"}),
        (
            "error",
            {
                "code": "llm_stream_lost",
                "message": "Local model stream was interrupted.",
                "recoverable": True,
                "hint": None,
            },
        ),
    ]
    assert registry.get(message_id) is None
    assert conversation_id


async def test_chat_api__stop_active_generation__ends_stream_with_stopped_done__ac_002_002_002(
    tmp_path: Path,
) -> None:
    fake = StopAwareAnswerQuestion()

    async with _client_with_fake(tmp_path, fake) as (client, app):
        message_id = "message-stop"
        emitted: list[SseEvent] = []

        def consume_stream(
            *,
            stream_message_id: str = message_id,
            stream_app: FastAPI = app,
            stream_emitted: list[SseEvent] = emitted,
        ) -> None:
            for chunk in _stream_chat(
                message_id=stream_message_id,
                question="Hi?",
                conversation_history=[],
                answer_question=fake,
                registry=stream_app.state.chat_cancellation_registry,
            ):
                stream_emitted.append(parse_sse_event(chunk))

        thread = threading.Thread(target=consume_stream)
        thread.start()
        assert fake.first_token_emitted.wait(timeout=2) is True

        stop_response = await client.post(f"/chat/messages/{message_id}/stop")
        thread.join(timeout=2)

    assert thread.is_alive() is False
    first_event_name, first_payload = emitted[0]
    token_event_name, token_payload = emitted[1]
    remaining_events = emitted[2:]
    assert first_event_name == "token"
    assert first_payload == {"messageId": "message-stop", "token": ""}
    assert token_event_name == "token"
    assert token_payload == {"messageId": "message-stop", "token": "one"}
    assert stop_response.status_code == 204
    assert fake.cancel_observed.is_set() is True
    assert remaining_events == [
        ("done", {"messageId": "message-stop", "status": "stopped"})
    ]


async def test_chat_api__stop_unknown_message__returns_404(tmp_path: Path) -> None:
    fake = FakeAnswerQuestion(tokens=["unused"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        response = await client.post("/chat/messages/not-real/stop")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "message_not_found"


async def test_chat_api__stop_finished_message__is_idempotent_204(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        stream_response = await client.post(
            "/chat/messages",
            json={"question": "Hi?", "history": []},
        )
        message_id = parse_sse_events(stream_response.text)[0][1]["messageId"]
        stop_response = await client.post(f"/chat/messages/{message_id}/stop")

    assert stop_response.status_code == 204


async def test_chat_api__empty_history__passes_through_without_prior_context__ac_002_004_003(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        await client.post("/chat/messages", json={"question": "Hi?", "history": []})

    assert fake.calls == [("Hi?", [])]


async def test_chat_api__running_zero_docs__returns_indexing_error_no_tokens__ac_002_001_004(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["unused"])

    async with _client_with_fake(tmp_path, fake, scheduler=RunningScheduler()) as (
        client,
        _app,
    ):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert events == [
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
    assert fake.calls == []


async def test_chat_api__indexing_running_with_existing_documents__allows_normal_chat_stream(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake, scheduler=RunningScheduler()) as (
        client,
        app,
    ):
        collection = app.state.vector_store.get_or_create_collection(
            name=app.state.settings.chroma_collection
        )
        collection.add(
            ids=["chunk-1"],
            embeddings=[[1.0, 0.0]],
            documents=["indexed text"],
            metadatas=[{"source_path": "/docs/source.txt"}],
        )
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]

    assert response.status_code == 200
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        ("token", {"messageId": message_id, "token": "ok"}),
        ("done", {"messageId": message_id, "status": "complete"}),
    ]
    assert fake.calls == [("Hi?", [])]
    assert conversation_id


class QuestionTooLargeAnswerQuestion:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(
        self,
        *,
        question: str,
        conversation_history: list[ChatMessage] | None = None,
        cancellation_event: threading.Event | None = None,
        model_name: str | None = None,
    ) -> AnswerQuestionResult:
        self.calls.append(question)
        raise QuestionTooLargeError("Question alone exceeds input budget.")


async def test_chat_api__question_too_large__emits_terminal_error_event__ac_002_004_002(
    tmp_path: Path,
) -> None:
    fake = QuestionTooLargeAnswerQuestion()

    async with _client_with_fake(tmp_path, fake) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]
        registry = app.state.chat_cancellation_registry

    assert response.status_code == 200
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        (
            "error",
            {
                "code": "question_too_large",
                "message": "Question alone exceeds input budget.",
                "recoverable": False,
                "hint": None,
            },
        ),
    ]
    assert registry.get(message_id) is None
    assert conversation_id
    assert fake.calls == ["Hi?"]


async def test_chat_api__default_case__round_trip_persists_user_assistant_citations__ac_003_001_001(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(
        tokens=["Hel", "lo"],
        citations=[
            Citation(
                source_filename="notes.txt",
                snippet="hello source",
                source_path="/docs/notes.txt",
                chunk_id="chunk-1",
                ordinal=1,
            )
        ],
    )

    async with _client_with_fake(tmp_path, fake) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        conversation_id = events[0][1]["conversationId"]
        sqlite_path = app.state.settings.sqlite_path

    import sqlite3

    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        conversations = conn.execute("SELECT id FROM conversations").fetchall()
        messages = conn.execute(
            "SELECT role, content, status, ordinal FROM messages ORDER BY ordinal"
        ).fetchall()
        citations = conn.execute("SELECT source_filename FROM citations").fetchall()
    finally:
        conn.close()

    assert response.status_code == 200
    assert conversation_id
    assert events[-1][0] == "done"
    assert len(conversations) == 1
    assert [(r["role"], r["content"], r["status"], r["ordinal"]) for r in messages] == [
        ("user", "Hi?", "complete", 0),
        ("assistant", "Hello", "complete", 1),
    ]
    assert [r["source_filename"] for r in citations] == ["notes.txt"]


async def test_chat_api__empty_session__writes_no_row__ac_003_001_002(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["unused"])

    async with _client_with_fake(tmp_path, fake) as (client, app):
        await client.post("/chat/messages", json={"question": "", "history": []})
        sqlite_path = app.state.settings.sqlite_path

    import sqlite3

    conn = sqlite3.connect(sqlite_path)
    try:
        row = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()
    finally:
        conn.close()
    assert row[0] == 0


async def test_chat_api__existing_conversation_only__appends__ac_003_001_002(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, app):
        sqlite_path = app.state.settings.sqlite_path
        # First POST creates conversation.
        first = await client.post(
            "/chat/messages", json={"question": "Q1?", "history": []}
        )
        events1 = parse_sse_events(first.text)
        conv_id = events1[0][1]["conversationId"]
        import sqlite3

        conn = sqlite3.connect(sqlite_path)
        conn.row_factory = sqlite3.Row
        try:
            conv_row = conn.execute("SELECT id FROM conversations").fetchone()
        finally:
            conn.close()
        assert conv_row["id"] == conv_id

        # Second POST with existing conversation_id appends.
        second = await client.post(
            "/chat/messages",
            json={"question": "Q2?", "history": [], "conversationId": conv_id},
        )
        events2 = parse_sse_events(second.text)

    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        conversations = conn.execute("SELECT id FROM conversations").fetchall()
        messages = conn.execute(
            "SELECT role, ordinal, conversation_id FROM messages ORDER BY ordinal"
        ).fetchall()
    finally:
        conn.close()

    assert events1[-1][0] == "done"
    assert events2[-1][0] == "done"
    assert len(conversations) == 1
    assert [(r["role"], r["ordinal"]) for r in messages] == [
        ("user", 0),
        ("assistant", 1),
        ("user", 2),
        ("assistant", 3),
    ]
    assert all(r["conversation_id"] == conv_id for r in messages)


async def test_chat_api__write_failure__emits_warning_and_stream_completes__ac_003_001_003(
    tmp_path: Path,
) -> None:
    from local_rag.api.deps import get_chat_persistence_factory

    fake = FakeAnswerQuestion(
        tokens=["ok"],
        citations=[
            Citation(
                source_filename="x.txt",
                snippet="s",
                source_path="/d/x.txt",
                chunk_id="c1",
                ordinal=1,
            )
        ],
    )

    async with _client_with_fake(tmp_path, fake) as (client, app):
        app.dependency_overrides[get_chat_persistence_factory] = (
            _failing_persistence_factory_provider
        )
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)

    assert response.status_code == 200
    assert events[0] == (
        "warning",
        {
            "code": "saving_unavailable",
            "message": "Saving is unavailable for this session.",
        },
    )
    event_names = [name for name, _ in events]
    assert event_names.count("warning") == 1
    assert event_names[-1] == "done"
    assert ("token", events[1][1]) == events[1]  # second event is token
    assert any(name == "citation" for name, _ in events)


async def test_chat_api__pre_request_ollama_unreachable__emits_error_event__ac_004_002_001(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["unused"])
    probe = StubRuntimeStatusProbe(
        [
            LlmRuntimeStatus(
                reachable=False,
                start_command="ollama serve",
                error_detail="connect refused",
            )
        ]
    )

    async with _client_with_fake(tmp_path, fake, probe=probe) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        sqlite_path = app.state.settings.sqlite_path

    import sqlite3

    conn = sqlite3.connect(sqlite_path)
    try:
        conversation_count = conn.execute(
            "SELECT COUNT(*) FROM conversations"
        ).fetchone()[0]
        message_count = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    finally:
        conn.close()

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert events == [
        (
            "error",
            {
                "code": "ollama_unreachable",
                "message": "Ollama is not reachable.",
                "recoverable": True,
                "hint": "ollama serve",
            },
        )
    ]
    assert fake.calls == []
    assert conversation_count == 0
    assert message_count == 0


async def test_chat_api__mid_stream_loss_when_probe_unreachable__emits_ollama_unreachable__ac_004_002_003(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["partial"], fail_after_first=True)
    probe = StubRuntimeStatusProbe(
        [
            LlmRuntimeStatus(
                reachable=True,
                start_command="ollama serve",
                models=("phi3:mini",),
            ),
            LlmRuntimeStatus(
                reachable=False,
                start_command="ollama serve",
                error_detail="connect refused",
            ),
        ]
    )

    async with _client_with_fake(tmp_path, fake, probe=probe) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]
        sqlite_path = app.state.settings.sqlite_path

    import sqlite3

    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT role, content, status FROM messages ORDER BY ordinal"
        ).fetchall()
    finally:
        conn.close()

    assert response.status_code == 200
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        ("token", {"messageId": message_id, "token": "partial"}),
        (
            "error",
            {
                "code": "ollama_unreachable",
                "message": "Ollama is not reachable.",
                "recoverable": True,
                "hint": "ollama serve",
            },
        ),
    ]
    assert [(r["role"], r["content"], r["status"]) for r in rows] == [
        ("user", "Hi?", "complete"),
        ("assistant", "partial", "errored"),
    ]


async def test_chat_api__mid_stream_loss_when_probe_reachable__keeps_llm_stream_lost__ac_004_002_003(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["partial"], fail_after_first=True)
    probe = StubRuntimeStatusProbe(
        [
            LlmRuntimeStatus(
                reachable=True,
                start_command="ollama serve",
                models=("phi3:mini",),
            )
        ]
    )

    async with _client_with_fake(tmp_path, fake, probe=probe) as (client, _app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]

    assert response.status_code == 200
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        ("token", {"messageId": message_id, "token": "partial"}),
        (
            "error",
            {
                "code": "llm_stream_lost",
                "message": "Local model stream was interrupted.",
                "recoverable": True,
                "hint": None,
            },
        ),
    ]


class ModelFailingAnswerQuestion:
    def __init__(self, *, model_name: str) -> None:
        self._model_name = model_name
        self.calls: list[str] = []

    def __call__(
        self,
        *,
        question: str,
        conversation_history: list[ChatMessage] | None = None,
        cancellation_event: threading.Event | None = None,
        model_name: str | None = None,
    ) -> AnswerQuestionResult:
        self.calls.append(question)
        from local_rag.application.ports.chat_model import ModelNotAvailableError

        def _raise() -> Iterator[str]:
            raise ModelNotAvailableError(model_name=self._model_name)
            yield ""  # pragma: no cover

        return AnswerQuestionResult(answer_tokens_stream=_raise(), citations=[])


async def test_chat_api__chat__uses_selected_model_for_new_conversation__ac_004_001_001(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        put = await client.put("/settings/chat-model", json={"name": "llama3:8b"})
        assert put.status_code == 200
        await client.post("/chat/messages", json={"question": "Hi?", "history": []})

    assert fake.model_names == ["llama3:8b"]


async def test_chat_api__chat__uses_selected_model_for_existing_conversation__ac_004_001_001(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        await client.put("/settings/chat-model", json={"name": "llama3:8b"})
        first = await client.post(
            "/chat/messages", json={"question": "Q1?", "history": []}
        )
        conv_id = parse_sse_events(first.text)[0][1]["conversationId"]
        await client.post(
            "/chat/messages",
            json={"question": "Q2?", "history": [], "conversationId": conv_id},
        )

    assert fake.model_names == ["llama3:8b", "llama3:8b"]


async def test_chat_api__chat__falls_back_to_default_when_no_selection__ac_004_001_001(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, app):
        await client.post("/chat/messages", json={"question": "Hi?", "history": []})
        default_model = app.state.settings.ollama_chat_model

    assert fake.model_names == [default_model]


async def test_chat_api__model_not_available__emits_model_failed_event__ac_004_001_003(
    tmp_path: Path,
) -> None:
    fake = ModelFailingAnswerQuestion(model_name="phi3:mini")

    async with _client_with_fake(tmp_path, fake) as (client, app):
        response = await client.post(
            "/chat/messages", json={"question": "Hi?", "history": []}
        )
        events = parse_sse_events(response.text)
        message_id = events[0][1]["messageId"]
        conversation_id = events[0][1]["conversationId"]
        sqlite_path = app.state.settings.sqlite_path

    import sqlite3

    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT role, content, status FROM messages ORDER BY ordinal"
        ).fetchall()
    finally:
        conn.close()

    assert response.status_code == 200
    assert events == [
        (
            "token",
            {"messageId": message_id, "token": "", "conversationId": conversation_id},
        ),
        (
            "error",
            {
                "code": "model_failed",
                "message": "Model 'phi3:mini' failed to load or respond.",
                "recoverable": True,
                "hint": "phi3:mini",
            },
        ),
    ]
    assert [(r["role"], r["content"], r["status"]) for r in rows] == [
        ("user", "Hi?", "complete"),
        ("assistant", "", "errored"),
    ]


async def test_chat_api__non_empty_history__passes_roles_and_content_in_order(
    tmp_path: Path,
) -> None:
    fake = FakeAnswerQuestion(tokens=["ok"])

    async with _client_with_fake(tmp_path, fake) as (client, _app):
        await client.post(
            "/chat/messages",
            json={
                "question": "Follow up?",
                "history": [
                    {"role": "user", "content": "What is alpha?"},
                    {"role": "assistant", "content": "Alpha is first."},
                ],
            },
        )

    assert fake.calls == [
        (
            "Follow up?",
            [
                ChatMessage(role="user", content="What is alpha?"),
                ChatMessage(role="assistant", content="Alpha is first."),
            ],
        )
    ]
