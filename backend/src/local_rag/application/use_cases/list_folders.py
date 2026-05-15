from local_rag.application.ports.folder_repository import (
    FolderListResult,
    FolderRepositoryPort,
)


class ListFolders:
    def __init__(self, *, repo: FolderRepositoryPort) -> None:
        self._repo = repo

    def __call__(self) -> FolderListResult:
        return self._repo.list()
