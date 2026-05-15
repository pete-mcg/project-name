from local_rag.application.ports.conversation_repository import ConversationRepositoryPort
from local_rag.domain.conversation import ConversationSummary


class ListConversations:
    def __init__(self, *, repo: ConversationRepositoryPort) -> None:
        self._repo = repo

    def __call__(self) -> list[ConversationSummary]:
        return self._repo.list_conversations()
