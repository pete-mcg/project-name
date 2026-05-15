from local_rag.application.ports.conversation_repository import ConversationRepositoryPort
from local_rag.domain.conversation import ConversationDetail


class GetConversation:
    def __init__(self, *, repo: ConversationRepositoryPort) -> None:
        self._repo = repo

    def __call__(self, *, conversation_id: str) -> ConversationDetail | None:
        return self._repo.get_conversation(conversation_id=conversation_id)
