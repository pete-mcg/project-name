from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class QueryResult:
    ids: list[list[str]]
    documents: list[list[str]]
    distances: list[list[float]]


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

    def query(
        self,
        collection: Any,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> QueryResult: ...
