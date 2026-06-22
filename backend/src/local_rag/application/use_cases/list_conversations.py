"""List all conversations."""

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryPort,
)
from local_rag.domain.conversation import ConversationSummary


class ListConversations:
    """Use case for listing all conversations."""

    def __init__(self, *, repo: ConversationRepositoryPort) -> None:
        """Initialize the list conversations use case."""
        self._repo = repo

    def __call__(self) -> list[ConversationSummary]:
        """Return summaries of all conversations."""
        return self._repo.list_conversations()
