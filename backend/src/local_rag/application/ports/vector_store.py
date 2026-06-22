"""Vector store infrastructure port."""

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class QueryResult:
    """Result of a vector database query."""

    ids: list[list[str]]
    documents: list[list[str]]
    distances: list[list[float]]
    metadatas: list[list[dict[str, str]]]


@dataclass(frozen=True)
class SourceSnapshot:
    """Snapshot of indexed embeddings for a document source."""

    ids: list[str]
    embeddings: list[list[float]]
    documents: list[str]
    metadatas: list[dict[str, str]]


class VectorStorePort(Protocol):
    """Vector store adapter port for document embeddings and retrieval."""

    def get_or_create_collection(self, name: str) -> Any:
        """Get or create a named vector collection."""
        ...

    def add(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        """Add embeddings and documents to a collection."""
        ...

    def upsert(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        """Add or update embeddings and documents in a collection."""
        ...

    def delete_by_source_path(self, collection: Any, *, source_path: str) -> None:
        """Delete all documents from a source file path."""
        ...

    def delete_by_run_id(self, collection: Any, *, run_id: str) -> None:
        """Delete all documents from an indexing run."""
        ...

    def snapshot_by_source_path(
        self, collection: Any, *, source_path: str
    ) -> SourceSnapshot:
        """Return embeddings for all documents from a source file."""
        ...

    def restore_snapshot(self, collection: Any, *, snapshot: SourceSnapshot) -> None:
        """Restore embeddings from a snapshot."""
        ...

    def count_distinct_source_paths(self, collection: Any) -> int:
        """Count distinct document source file paths in a collection."""
        ...

    def query(
        self,
        collection: Any,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> QueryResult:
        """Query the vector store for nearest-neighbor documents."""
        ...
