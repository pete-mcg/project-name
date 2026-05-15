from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SkippedFile:
    path: str
    reason: str


@dataclass(frozen=True, slots=True)
class WalkResult:
    supported_files: tuple[str, ...]
    skipped: tuple[SkippedFile, ...]


class FilesystemWalkerPort(Protocol):
    def walk(self, *, folder_path: str) -> WalkResult: ...
