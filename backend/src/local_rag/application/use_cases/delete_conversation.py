from local_rag.application.ports.conversation_repository import ConversationRepositoryPort


class DeleteConversation:
    def __init__(self, *, repo: ConversationRepositoryPort) -> None:
        self._repo = repo

    def __call__(self, *, conversation_id: str) -> bool:
        return self._repo.delete_conversation(conversation_id=conversation_id)
