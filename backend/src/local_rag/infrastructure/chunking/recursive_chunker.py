"""Recursive character-level chunking strategy."""

import hashlib

from local_rag.domain.chunk import Chunk
from local_rag.domain.document import LoadedDocument

# Defaults: minilm has ~256-token window (~4 chars/token → ~1024 chars). 800 chars
# leaves headroom; 100 char overlap preserves cross-boundary context for retrieval.
_DEFAULT_CHUNK_SIZE = 800
_DEFAULT_CHUNK_OVERLAP = 100
_SEPARATORS = ("\n\n", "\n", ". ", " ", "")


class RecursiveCharacterChunker:
    """Splits documents into overlapping chunks using hierarchical delimiters."""

    def __init__(
        self,
        chunk_size: int = _DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = _DEFAULT_CHUNK_OVERLAP,
    ) -> None:
        """Initialize chunker with size and overlap constraints."""
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be < chunk_size")
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

    def chunk(self, *, document: LoadedDocument) -> list[Chunk]:
        """Split document into overlapping chunks."""
        text = document.text
        if not text or not text.strip():
            return []
        pieces = self._split(text, 0)
        merged = self._merge(pieces)
        chunks: list[Chunk] = []
        for ordinal, piece in enumerate(merged):
            if not piece.strip():
                continue
            chunks.append(
                Chunk(
                    id=_chunk_id(document.source_path, ordinal, piece),
                    source_path=document.source_path,
                    ordinal=ordinal,
                    text=piece,
                )
            )
        return chunks

    def _split(self, text: str, sep_idx: int) -> list[str]:
        if len(text) <= self._chunk_size:
            return [text]
        if sep_idx >= len(_SEPARATORS):
            return [text]
        sep = _SEPARATORS[sep_idx]
        parts = list(text) if sep == "" else text.split(sep)
        result: list[str] = []
        for i, part in enumerate(parts):
            piece = part if sep == "" or i == len(parts) - 1 else part + sep
            if len(piece) > self._chunk_size:
                result.extend(self._split(piece, sep_idx + 1))
            else:
                result.append(piece)
        return result

    def _merge(self, pieces: list[str]) -> list[str]:
        chunks: list[str] = []
        current = ""
        for piece in pieces:
            if len(current) + len(piece) <= self._chunk_size:
                current += piece
                continue
            if current:
                chunks.append(current)
                overlap = (
                    current[-self._chunk_overlap :] if self._chunk_overlap > 0 else ""
                )
                current = overlap + piece
            else:
                current = piece
        if current:
            chunks.append(current)
        return chunks


def _chunk_id(source_path: str, ordinal: int, text: str) -> str:
    normalised = " ".join(text.split())
    raw = f"{source_path}\x00{ordinal}\x00{normalised}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
