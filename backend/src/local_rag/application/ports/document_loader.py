"""Document loader infrastructure port."""

from typing import Protocol

from local_rag.domain.document import LoadedDocument


class DocumentLoadError(Exception):
    """Raised when document loading fails."""

    def __init__(self, reason: str) -> None:
        """Initialize with failure reason."""
        super().__init__(reason)
        self.reason = reason


class DocumentLoaderPort(Protocol):
    """Document file reading adapter port."""

    def load(self, *, path: str) -> LoadedDocument:
        """Load text content from a document file."""
        ...
