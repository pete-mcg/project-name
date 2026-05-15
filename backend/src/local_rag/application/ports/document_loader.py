from typing import Protocol

from local_rag.domain.document import LoadedDocument


class DocumentLoadError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class DocumentLoaderPort(Protocol):
    def load(self, *, path: str) -> LoadedDocument: ...
