from local_rag.application.errors import FolderNotFoundError
from local_rag.application.ports.folder_repository import FolderRepositoryPort


class RemoveFolder:
    def __init__(self, *, repo: FolderRepositoryPort) -> None:
        self._repo = repo

    def __call__(self, *, folder_id: str) -> None:
        if not self._repo.delete(folder_id=folder_id):
            raise FolderNotFoundError(folder_id)
