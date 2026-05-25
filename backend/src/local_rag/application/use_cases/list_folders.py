"""List all indexed folders."""

from local_rag.application.ports.folder_repository import (
    FolderListResult,
    FolderRepositoryPort,
)


class ListFolders:
    """Use case for listing all indexed folders."""

    def __init__(self, *, repo: FolderRepositoryPort) -> None:
        """Initialize the list folders use case."""
        self._repo = repo

    def __call__(self) -> FolderListResult:
        """Return all indexed folders."""
        return self._repo.list()
