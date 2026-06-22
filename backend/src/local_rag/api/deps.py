"""Dependency injection functions for FastAPI endpoints."""

from collections.abc import Callable

from fastapi import Request

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatusPort
from local_rag.application.services.chat_cancellation_registry import (
    ChatCancellationRegistry,
)
from local_rag.application.services.chat_persistence import (
    ChatPersistenceSession,
    open_session,
)
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.application.use_cases.add_folder import AddFolder
from local_rag.application.use_cases.answer_question import AnswerQuestion
from local_rag.application.use_cases.delete_conversation import DeleteConversation
from local_rag.application.use_cases.get_conversation import GetConversation
from local_rag.application.use_cases.get_selected_chat_model import (
    GetSelectedChatModel,
)
from local_rag.application.use_cases.list_available_chat_models import (
    ListAvailableChatModels,
)
from local_rag.application.use_cases.list_conversations import ListConversations
from local_rag.application.use_cases.list_folders import ListFolders
from local_rag.application.use_cases.remove_folder import RemoveFolder
from local_rag.application.use_cases.select_chat_model import SelectChatModel
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.fs.filesystem_probe import FilesystemProbe
from local_rag.infrastructure.repositories.sqlite_app_settings_repository import (
    SqliteAppSettingsRepository,
)
from local_rag.infrastructure.repositories.sqlite_conversation_repository import (
    SqliteConversationRepository,
)
from local_rag.infrastructure.repositories.sqlite_folder_repository import (
    SqliteFolderRepository,
)


def _repo(request: Request) -> SqliteFolderRepository:
    """Get the folder repository from app state."""
    settings = request.app.state.settings
    return SqliteFolderRepository(connect=lambda: connect(settings.sqlite_path))


def get_add_folder(request: Request) -> AddFolder:
    """Get the AddFolder use case."""
    return AddFolder(repo=_repo(request), probe=FilesystemProbe())


def get_list_folders(request: Request) -> ListFolders:
    """Get the ListFolders use case."""
    return ListFolders(repo=_repo(request))


def get_remove_folder(request: Request) -> RemoveFolder:
    """Get the RemoveFolder use case."""
    return RemoveFolder(repo=_repo(request))


def get_indexing_scheduler(request: Request) -> IndexingScheduler:
    """Get the indexing scheduler from app state."""
    return request.app.state.indexing_scheduler


def get_queryable_document_count(request: Request) -> int:
    """Get the count of documents in the vector store."""
    settings = request.app.state.settings
    vector_store = request.app.state.vector_store
    collection = vector_store.get_or_create_collection(name=settings.chroma_collection)
    return vector_store.count_distinct_source_paths(collection)


def get_answer_question(request: Request) -> AnswerQuestion:
    """Get the AnswerQuestion use case."""
    return request.app.state.answer_question


def get_chat_cancellation_registry(request: Request) -> ChatCancellationRegistry:
    """Get the chat cancellation registry from app state."""
    return request.app.state.chat_cancellation_registry


def get_llm_runtime_status_probe(request: Request) -> LlmRuntimeStatusPort:
    """Get the LLM runtime status probe from app state."""
    return request.app.state.llm_runtime_status_probe


def _conversation_repo(request: Request) -> SqliteConversationRepository:
    """Get the conversation repository from app state."""
    settings = request.app.state.settings
    return SqliteConversationRepository(connect=lambda: connect(settings.sqlite_path))


def get_conversation_repository(request: Request) -> SqliteConversationRepository:
    """Get the conversation repository."""
    return _conversation_repo(request)


def get_list_conversations(request: Request) -> ListConversations:
    """Get the ListConversations use case."""
    return ListConversations(repo=get_conversation_repository(request))


def get_get_conversation(request: Request) -> GetConversation:
    """Get the GetConversation use case."""
    return GetConversation(repo=get_conversation_repository(request))


def get_delete_conversation(request: Request) -> DeleteConversation:
    """Get the DeleteConversation use case."""
    return DeleteConversation(repo=get_conversation_repository(request))


ChatPersistenceFactory = Callable[[str | None], ChatPersistenceSession]


def _app_settings_repo(request: Request) -> SqliteAppSettingsRepository:
    """Get the app settings repository from app state."""
    settings = request.app.state.settings
    return SqliteAppSettingsRepository(connect=lambda: connect(settings.sqlite_path))


def get_get_selected_chat_model(request: Request) -> GetSelectedChatModel:
    """Get the GetSelectedChatModel use case."""
    settings = request.app.state.settings
    return GetSelectedChatModel(
        repo=_app_settings_repo(request), default=settings.ollama_chat_model
    )


def get_select_chat_model(request: Request) -> SelectChatModel:
    """Get the SelectChatModel use case."""
    return SelectChatModel(repo=_app_settings_repo(request))


def get_list_available_chat_models(request: Request) -> ListAvailableChatModels:
    """Get the ListAvailableChatModels use case."""
    return ListAvailableChatModels(probe=request.app.state.llm_runtime_status_probe)


def get_chat_persistence_factory(request: Request) -> ChatPersistenceFactory:
    """Get a factory function to create chat persistence sessions."""
    clock = request.app.state.clock
    repo = _conversation_repo(request)

    def factory(conversation_id: str | None) -> ChatPersistenceSession:
        return open_session(
            repository=repo, clock=clock, conversation_id=conversation_id
        )

    return factory
