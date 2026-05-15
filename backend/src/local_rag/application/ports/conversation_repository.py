from datetime import datetime
from typing import Protocol

from local_rag.domain.citation import Citation
from local_rag.domain.conversation import MessageStatus


class ConversationRepositoryError(Exception):
    """Raised by adapters when the underlying store cannot be written/read."""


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
