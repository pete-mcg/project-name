from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from local_rag.application.errors import FolderNotUsableError
from local_rag.application.ports.folder_repository import (
    FilesystemProbePort,
    FolderRepositoryPort,
)
from local_rag.domain.folder import Folder


class AddFolder:
    def __init__(self, *, repo: FolderRepositoryPort, probe: FilesystemProbePort) -> None:
        self._repo = repo
        self._probe = probe

    def __call__(self, *, path: str) -> Folder:
        trimmed = path.strip()
        if not trimmed:
            raise FolderNotUsableError(path, "empty path")
        absolute = str(Path(trimmed).expanduser().resolve(strict=False))
        if not self._probe.is_readable_directory(path=absolute):
            raise FolderNotUsableError(
                absolute, "path does not exist or is not a readable directory"
            )
        folder = Folder(id=uuid4().hex, path=absolute, added_at=datetime.now(tz=UTC))
        self._repo.add(folder=folder)
        return folder
