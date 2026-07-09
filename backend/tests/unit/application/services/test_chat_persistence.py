from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TypedDict

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryError,
)
from local_rag.application.services.chat_persistence import open_session
from local_rag.domain.citation import Citation
from local_rag.domain.conversation import (
    ConversationDetail,
    ConversationSummary,
    MessageStatus,
)


class UserMessageCall(TypedDict):
    conversation_id: str
    message_id: str
    content: str
    created_at: datetime


class AssistantMessageCall(TypedDict):
    conversation_id: str
    message_id: str
    content: str
    status: MessageStatus
    created_at: datetime
    citations: list[Citation]


@dataclass
class FakeClock:
    moment: datetime = datetime(2026, 5, 15, 12, 0, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self.moment


@dataclass
class FakeRepo:
    create_calls: list[tuple[str, datetime]] = field(default_factory=list)
    user_calls: list[UserMessageCall] = field(default_factory=list)
    assistant_calls: list[AssistantMessageCall] = field(default_factory=list)
    fail_on_user: bool = False
    fail_on_assistant: bool = False
    fail_on_create: bool = False

    def create_conversation(self, *, conversation_id: str, now: datetime) -> None:
        if self.fail_on_create:
            raise ConversationRepositoryError("boom")
        self.create_calls.append((conversation_id, now))

    def append_user_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        created_at: datetime,
    ) -> None:
        if self.fail_on_user:
            raise ConversationRepositoryError("boom")
        self.user_calls.append(
            {
                "conversation_id": conversation_id,
                "message_id": message_id,
                "content": content,
                "created_at": created_at,
            }
        )

    def append_assistant_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        status: MessageStatus,
        created_at: datetime,
        citations: list[Citation],
    ) -> None:
        if self.fail_on_assistant:
            raise ConversationRepositoryError("boom")
        self.assistant_calls.append(
            {
                "conversation_id": conversation_id,
                "message_id": message_id,
                "content": content,
                "status": status,
                "created_at": created_at,
                "citations": citations,
            }
        )

    def conversation_exists(self, *, conversation_id: str) -> bool:
        return any(cid == conversation_id for cid, _ in self.create_calls)

    def list_conversations(self) -> list[ConversationSummary]:
        return []

    def get_conversation(self, *, conversation_id: str) -> ConversationDetail | None:
        return None

    def delete_conversation(self, *, conversation_id: str) -> bool:
        return False


def test_chat_persistence__open_session_without_id__generates_id_and_lazy_creates_on_first_save() -> (
    None
):
    repo = FakeRepo()
    clock = FakeClock()

    session = open_session(repository=repo, clock=clock, conversation_id=None)

    assert session.conversation_id  # generated
    assert repo.create_calls == []
    session.save_user_message(message_id="m1", content="Hi")
    assert len(repo.create_calls) == 1
    assert repo.create_calls[0][0] == session.conversation_id
    assert repo.user_calls[0]["message_id"] == "m1"


def test_chat_persistence__open_session_with_existing_id__skips_create_conversation() -> (
    None
):
    repo = FakeRepo()
    session = open_session(
        repository=repo, clock=FakeClock(), conversation_id="conv-existing"
    )

    session.save_user_message(message_id="m1", content="Hi")

    assert repo.create_calls == []
    assert repo.user_calls[0]["conversation_id"] == "conv-existing"


def test_chat_persistence__save_user_message_failure__disables_session_and_no_assistant_save() -> (
    None
):
    repo = FakeRepo(fail_on_create=True)
    session = open_session(repository=repo, clock=FakeClock(), conversation_id=None)

    session.save_user_message(message_id="m1", content="Hi")
    assert session.saving_unavailable

    session.save_assistant_message(
        message_id="m2", content="ok", status="complete", citations=[]
    )
    assert repo.assistant_calls == []
    assert repo.user_calls == []


def test_chat_persistence__assistant_failure__disables_subsequent_calls() -> None:
    repo = FakeRepo(fail_on_assistant=True)
    session = open_session(repository=repo, clock=FakeClock(), conversation_id=None)

    session.save_user_message(message_id="u1", content="Hi")
    assert not session.saving_unavailable
    session.save_assistant_message(
        message_id="a1", content="reply", status="complete", citations=[]
    )
    assert session.saving_unavailable
    session.save_assistant_message(
        message_id="a2", content="reply2", status="complete", citations=[]
    )
    assert len(repo.assistant_calls) == 0  # raised before recording


def test_chat_persistence__assistant_saved_with_status_and_citations__passes_values_through() -> (
    None
):
    repo = FakeRepo()
    session = open_session(repository=repo, clock=FakeClock(), conversation_id="c1")
    citations = [
        Citation(
            source_filename="a.txt",
            snippet="alpha",
            source_path="/d/a.txt",
            chunk_id="c1",
            ordinal=1,
        ),
        Citation(
            source_filename="b.txt",
            snippet="bravo",
            source_path="/d/b.txt",
            chunk_id="c2",
            ordinal=2,
        ),
    ]
    statuses_to_save: tuple[MessageStatus, ...] = ("complete", "stopped", "errored")
    for status in statuses_to_save:
        session.save_assistant_message(
            message_id=f"a-{status}", content=status, status=status, citations=citations
        )

    statuses = [call["status"] for call in repo.assistant_calls]
    assert statuses == ["complete", "stopped", "errored"]
    assert repo.assistant_calls[0]["citations"] == citations
