"""Folder repository and filesystem probe infrastructure ports."""

from dataclasses import dataclass
from typing import Protocol

from local_rag.domain.folder import Folder


@dataclass(frozen=True, slots=True)
class FolderListResult:
    """Result of listing indexed folders."""

    folders: tuple[Folder, ...]
    recovery_failed: bool


class FolderRepositoryPort(Protocol):
    """Persistence adapter for document folder metadata."""

    def add(self, *, folder: Folder) -> None:
        """Add a new indexed folder."""
        ...

    def list(self) -> FolderListResult:
        """List all indexed folders."""
        ...

    def get(self, *, folder_id: str) -> Folder | None:
        """Retrieve a folder by ID."""
        ...

    def delete(self, *, folder_id: str) -> bool:
        """Delete a folder by ID; return success."""
        ...


class FilesystemProbePort(Protocol):
    """Filesystem access verification adapter."""

    def is_readable_directory(self, *, path: str) -> bool:
        """Check if a path is a readable directory."""
        ...
