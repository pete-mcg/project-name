"""Remove a folder from the indexed collection."""

from local_rag.application.errors import FolderNotFoundError
from local_rag.application.ports.folder_repository import FolderRepositoryPort


class RemoveFolder:
    """Use case for removing a folder from the system."""

    def __init__(self, *, repo: FolderRepositoryPort) -> None:
        """Initialize the remove folder use case."""
        self._repo = repo

    def __call__(self, *, folder_id: str) -> None:
        """Remove a folder by its ID."""
        if not self._repo.delete(folder_id=folder_id):
            raise FolderNotFoundError(folder_id)
