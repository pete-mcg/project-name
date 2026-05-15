from collections.abc import Callable

from fastapi import Request

from local_rag.application.services.chat_cancellation_registry import ChatCancellationRegistry
from local_rag.application.services.chat_persistence import (
    ChatPersistenceSession,
    open_session,
)
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.application.use_cases.add_folder import AddFolder
from local_rag.application.use_cases.answer_question import AnswerQuestion
from local_rag.application.use_cases.list_folders import ListFolders
from local_rag.application.use_cases.remove_folder import RemoveFolder
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.fs.filesystem_probe import FilesystemProbe
from local_rag.infrastructure.repositories.sqlite_conversation_repository import (
    SqliteConversationRepository,
)
from local_rag.infrastructure.repositories.sqlite_folder_repository import (
    SqliteFolderRepository,
)


def _repo(request: Request) -> SqliteFolderRepository:
    settings = request.app.state.settings
    return SqliteFolderRepository(connect=lambda: connect(settings.sqlite_path))


def get_add_folder(request: Request) -> AddFolder:
    return AddFolder(repo=_repo(request), probe=FilesystemProbe())


def get_list_folders(request: Request) -> ListFolders:
    return ListFolders(repo=_repo(request))


def get_remove_folder(request: Request) -> RemoveFolder:
    return RemoveFolder(repo=_repo(request))


def get_indexing_scheduler(request: Request) -> IndexingScheduler:
    return request.app.state.indexing_scheduler


def get_queryable_document_count(request: Request) -> int:
    settings = request.app.state.settings
    vector_store = request.app.state.vector_store
    collection = vector_store.get_or_create_collection(name=settings.chroma_collection)
    return vector_store.count_distinct_source_paths(collection)


def get_answer_question(request: Request) -> AnswerQuestion:
    return request.app.state.answer_question


def get_chat_cancellation_registry(request: Request) -> ChatCancellationRegistry:
    return request.app.state.chat_cancellation_registry


def _conversation_repo(request: Request) -> SqliteConversationRepository:
    settings = request.app.state.settings
    return SqliteConversationRepository(connect=lambda: connect(settings.sqlite_path))


ChatPersistenceFactory = Callable[[str | None], ChatPersistenceSession]


def get_chat_persistence_factory(request: Request) -> ChatPersistenceFactory:
    clock = request.app.state.clock
    repo = _conversation_repo(request)

    def factory(conversation_id: str | None) -> ChatPersistenceSession:
        return open_session(repository=repo, clock=clock, conversation_id=conversation_id)

    return factory
