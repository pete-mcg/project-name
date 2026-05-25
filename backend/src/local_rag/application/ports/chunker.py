"""Document chunker infrastructure port."""

from typing import Protocol

from local_rag.domain.chunk import Chunk
from local_rag.domain.document import LoadedDocument


class ChunkerPort(Protocol):
    """Text chunking adapter port for splitting documents."""

    def chunk(self, *, document: LoadedDocument) -> list[Chunk]:
        """Split a document into semantic chunks."""
        ...
