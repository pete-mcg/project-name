"""Conversation repository infrastructure port."""

from datetime import datetime
from typing import Protocol

from local_rag.domain.citation import Citation
from local_rag.domain.conversation import (
    ConversationDetail,
    ConversationSummary,
    MessageStatus,
)


class ConversationRepositoryError(Exception):
    """Raised by adapters when the underlying store cannot be written/read."""


class ConversationCorruptError(ConversationRepositoryError):
    """Raised when a persisted conversation detail cannot be reconstructed."""


class ConversationRepositoryPort(Protocol):
    """Persistence adapter for chat conversations."""

    def create_conversation(self, *, conversation_id: str, now: datetime) -> None:
        """Create a new conversation."""
        ...

    def append_user_message(
        self,
        *,
        conversation_id: str,
        message_id: str,
        content: str,
        created_at: datetime,
    ) -> None:
        """Append a user message to a conversation."""
        ...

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
        """Append an assistant message with citations to a conversation."""
        ...

    def conversation_exists(self, *, conversation_id: str) -> bool:
        """Check if a conversation exists."""
        ...

    def list_conversations(self) -> list[ConversationSummary]:
        """List all conversations with summary metadata."""
        ...

    def get_conversation(self, *, conversation_id: str) -> ConversationDetail | None:
        """Retrieve a conversation with full message history."""
        ...

    def delete_conversation(self, *, conversation_id: str) -> bool:
        """Delete a conversation by ID; return success."""
        ...
