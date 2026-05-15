from datetime import datetime
from typing import Protocol

from local_rag.domain.citation import Citation
from local_rag.domain.conversation import ConversationDetail, ConversationSummary, MessageStatus


class ConversationRepositoryError(Exception):
    """Raised by adapters when the underlying store cannot be written/read."""


class ConversationCorruptError(ConversationRepositoryError):
    """Raised when a persisted conversation detail cannot be reconstructed."""


class ConversationRepositoryPort(Protocol):
    def create_conversation(self, *, conversation_id: str, now: datetime) -> None: ...

    def append_user_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        created_at: datetime,
    ) -> None: ...

    def append_assistant_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        status: MessageStatus,
        created_at: datetime,
        citations: list[Citation],
    ) -> None: ...

    def conversation_exists(self, *, conversation_id: str) -> bool: ...

    def list_conversations(self) -> list[ConversationSummary]: ...

    def get_conversation(self, *, conversation_id: str) -> ConversationDetail | None: ...

    def delete_conversation(self, *, conversation_id: str) -> bool: ...
