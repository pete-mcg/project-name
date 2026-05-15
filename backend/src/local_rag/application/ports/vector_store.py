from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class QueryResult:
    ids: list[list[str]]
    documents: list[list[str]]
    distances: list[list[float]]
    metadatas: list[list[dict[str, str]]]


@dataclass(frozen=True)
class SourceSnapshot:
    ids: list[str]
    embeddings: list[list[float]]
    documents: list[str]
    metadatas: list[dict[str, str]]


class VectorStorePort(Protocol):
    def get_or_create_collection(self, name: str) -> Any: ...

    def add(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None: ...

    def upsert(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None: ...

    def delete_by_source_path(self, collection: Any, *, source_path: str) -> None: ...

    def delete_by_run_id(self, collection: Any, *, run_id: str) -> None: ...

    def snapshot_by_source_path(self, collection: Any, *, source_path: str) -> SourceSnapshot: ...

    def restore_snapshot(self, collection: Any, *, snapshot: SourceSnapshot) -> None: ...

    def count_distinct_source_paths(self, collection: Any) -> int: ...

    def query(
        self,
        collection: Any,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> QueryResult: ...
