"""Filesystem walker infrastructure port."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SkippedFile:
    """Record of a file skipped during directory traversal."""

    path: str
    reason: str


@dataclass(frozen=True, slots=True)
class WalkResult:
    """Result of traversing a directory for supported files."""

    supported_files: tuple[str, ...]
    skipped: tuple[SkippedFile, ...]


class FilesystemWalkerPort(Protocol):
    """Filesystem traversal adapter for discovering indexable files."""

    def walk(self, *, folder_path: str) -> WalkResult:
        """Recursively find supported document files in a folder."""
        ...
