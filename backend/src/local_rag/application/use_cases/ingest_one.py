"""Ingest a single file by loading, chunking, embedding, and storing it."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from local_rag.application.ports.chunker import ChunkerPort
from local_rag.application.ports.document_loader import (
    DocumentLoaderPort,
    DocumentLoadError,
)
from local_rag.application.ports.embedder import EmbedderError, EmbedderPort
from local_rag.application.ports.vector_store import VectorStorePort


class IngestStatus(Enum):
    """Status of a file ingestion operation."""

    SUCCESS = "success"
    SKIP = "skip"
    FAIL = "fail"


@dataclass(frozen=True, slots=True)
class IngestResult:
    """Result of ingesting a single file."""

    path: str
    status: IngestStatus
    chunks_written: int
    reason: str | None = None


class IngestOne:
    """Use case for ingesting a single file into the vector store."""

    # Per-file ingestion façade: load → chunk → embed → upsert. Removed-source
    # cleanup is out of scope (T1.5+ orchestrator handles run-level semantics).
    def __init__(
        self,
        *,
        loaders: Mapping[str, DocumentLoaderPort],
        chunker: ChunkerPort,
        embedder: EmbedderPort,
        vector_store: VectorStorePort,
        collection_name: str,
    ) -> None:
        """Initialize the file ingestion pipeline."""
        self._loaders = {ext.lower(): loader for ext, loader in loaders.items()}
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store
        self._collection_name = collection_name

    def __call__(self, *, path: str, run_id: str | None = None) -> IngestResult:
        """Load, chunk, embed, and store a single file."""
        suffix = Path(path).suffix.lower()
        loader = self._loaders.get(suffix)
        if loader is None:
            return IngestResult(
                path=path,
                status=IngestStatus.SKIP,
                chunks_written=0,
                reason=f"unsupported_type: {suffix}",
            )
        try:
            document = loader.load(path=path)
        except DocumentLoadError as err:
            return IngestResult(
                path=path,
                status=IngestStatus.FAIL,
                chunks_written=0,
                reason=f"parse_error: {err.reason}",
            )
        chunks = self._chunker.chunk(document=document)
        if not chunks:
            return IngestResult(
                path=path, status=IngestStatus.SUCCESS, chunks_written=0
            )
        try:
            embeddings = self._embedder.embed(texts=[c.text for c in chunks])
        except EmbedderError as err:
            return IngestResult(
                path=path,
                status=IngestStatus.FAIL,
                chunks_written=0,
                reason=f"embed_error: {err.reason}",
            )
        collection = self._vector_store.get_or_create_collection(
            name=self._collection_name
        )
        # Purge prior vectors for this file so updated content replaces them.
        self._vector_store.delete_by_source_path(collection, source_path=path)
        self._vector_store.upsert(
            collection,
            ids=[c.id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[
                {
                    "source_path": c.source_path,
                    "ordinal": str(c.ordinal),
                    **({"run_id": run_id} if run_id else {}),
                }
                for c in chunks
            ],
        )
        return IngestResult(
            path=path, status=IngestStatus.SUCCESS, chunks_written=len(chunks)
        )
