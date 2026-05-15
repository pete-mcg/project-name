from dataclasses import dataclass
from typing import Protocol

from local_rag.domain.folder import Folder


@dataclass(frozen=True, slots=True)
class FolderListResult:
    folders: tuple[Folder, ...]
    recovery_failed: bool


class FolderRepositoryPort(Protocol):
    def add(self, *, folder: Folder) -> None: ...

    def list(self) -> FolderListResult: ...

    def get(self, *, folder_id: str) -> Folder | None: ...

    def delete(self, *, folder_id: str) -> bool: ...


class FilesystemProbePort(Protocol):
    def is_readable_directory(self, *, path: str) -> bool: ...
