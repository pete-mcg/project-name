from typing import Protocol

from local_rag.domain.chunk import Chunk
from local_rag.domain.document import LoadedDocument


class ChunkerPort(Protocol):
    def chunk(self, *, document: LoadedDocument) -> list[Chunk]: ...
