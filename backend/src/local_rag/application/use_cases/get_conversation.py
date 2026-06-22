"""Get a single conversation by ID."""

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryPort,
)
from local_rag.domain.conversation import ConversationDetail


class GetConversation:
    """Use case for retrieving a single conversation."""

    def __init__(self, *, repo: ConversationRepositoryPort) -> None:
        """Initialize the get conversation use case."""
        self._repo = repo

    def __call__(self, *, conversation_id: str) -> ConversationDetail | None:
        """Return a conversation by ID or None if not found."""
        return self._repo.get_conversation(conversation_id=conversation_id)
