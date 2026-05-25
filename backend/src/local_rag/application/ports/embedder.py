"""Embedder infrastructure port."""

from typing import Protocol


class EmbedderError(Exception):
    """Raised when text embedding fails."""

    def __init__(self, reason: str) -> None:
        """Initialize with failure reason."""
        super().__init__(reason)
        self.reason = reason


class EmbedderPort(Protocol):
    """Text embedding adapter port."""

    def embed(self, *, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts into dense vectors."""
        ...
