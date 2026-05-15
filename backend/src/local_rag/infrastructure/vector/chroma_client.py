import logging
from pathlib import Path
from typing import Any

import chromadb

from local_rag.application.ports.vector_store import QueryResult

log = logging.getLogger(__name__)


class ChromaVectorStore:
    def __init__(self, persist_dir: Path) -> None:
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        log.info("chroma initialised (path=%s)", persist_dir)

    def get_or_create_collection(self, name: str) -> Any:
        return self._client.get_or_create_collection(name=name)

    def add(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def upsert(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def delete_by_source_path(self, collection: Any, *, source_path: str) -> None:
        collection.delete(where={"source_path": source_path})

    def query(
        self,
        collection: Any,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> QueryResult:
        raw = collection.query(query_embeddings=query_embeddings, n_results=n_results)
        return QueryResult(
            ids=raw.get("ids", []),
            documents=raw.get("documents", []),
            distances=raw.get("distances", []),
        )
