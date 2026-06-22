"""Delete a conversation by ID."""

from local_rag.application.ports.conversation_repository import (
    ConversationRepositoryPort,
)


class DeleteConversation:
    """Use case for deleting a conversation."""

    def __init__(self, *, repo: ConversationRepositoryPort) -> None:
        """Initialize the delete conversation use case."""
        self._repo = repo

    def __call__(self, *, conversation_id: str) -> bool:
        """Delete a conversation and return whether it existed."""
        return self._repo.delete_conversation(conversation_id=conversation_id)
