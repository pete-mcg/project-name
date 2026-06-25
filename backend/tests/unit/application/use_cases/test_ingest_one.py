from dataclasses import dataclass, field
from typing import Any

from local_rag.application.ports.document_loader import DocumentLoadError
from local_rag.application.ports.embedder import EmbedderError
from local_rag.application.ports.vector_store import SourceSnapshot
from local_rag.application.use_cases.ingest_one import (
    IngestOne,
    IngestResult,
    IngestStatus,
)
from local_rag.domain.chunk import Chunk
from local_rag.domain.document import LoadedDocument


class FakeLoader:
    def __init__(self, text: str = "hello") -> None:
        self.text = text

    def load(self, *, path: str) -> LoadedDocument:
        return LoadedDocument(source_path=path, text=self.text)


class RaisingLoader:
    def load(self, *, path: str) -> LoadedDocument:
        raise DocumentLoadError(reason="bad bytes")


class FakeChunker:
    def __init__(self, chunks: list[Chunk] | None = None) -> None:
        self._chunks = chunks

    def chunk(self, *, document: LoadedDocument) -> list[Chunk]:
        if self._chunks is not None:
            return self._chunks
        return [
            Chunk(
                id="id0",
                source_path=document.source_path,
                ordinal=0,
                text=document.text,
            )
        ]


class FakeEmbedder:
    def __init__(self, raise_err: bool = False) -> None:
        self._raise = raise_err
        self.calls: list[list[str]] = []

    def embed(self, *, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        if self._raise:
            raise EmbedderError(reason="ollama down")
        return [[float(len(t))] for t in texts]


@dataclass
class FakeVectorStore:
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def get_or_create_collection(self, name: str) -> Any:
        self.calls.append(("get_or_create_collection", {"name": name}))
        return {"name": name}

    def upsert(self, collection: Any, **kw: Any) -> None:
        self.calls.append(("upsert", {"collection": collection, **kw}))

    def add(
        self,
        collection: Any,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        self.calls.append(
            (
                "add",
                {
                    "collection": collection,
                    "ids": ids,
                    "embeddings": embeddings,
                    "documents": documents,
                    "metadatas": metadatas,
                },
            )
        )

    def delete_by_source_path(self, collection: Any, *, source_path: str) -> None:
        self.calls.append(
            (
                "delete_by_source_path",
                {"collection": collection, "source_path": source_path},
            )
        )

    def query(self, *a: Any, **kw: Any) -> Any:  # pragma: no cover
        raise NotImplementedError

    def delete_by_run_id(self, collection: Any, *, run_id: str) -> None:
        raise NotImplementedError

    def snapshot_by_source_path(
        self, collection: Any, *, source_path: str
    ) -> SourceSnapshot:
        raise NotImplementedError

    def restore_snapshot(self, collection: Any, *, snapshot: SourceSnapshot) -> None:
        raise NotImplementedError

    def count_distinct_source_paths(self, collection: Any) -> int:
        raise NotImplementedError


def _make(
    *,
    loaders: dict[str, Any] | None = None,
    chunker: Any = None,
    embedder: Any = None,
    vector_store: Any = None,
) -> tuple[IngestOne, FakeVectorStore, FakeEmbedder]:
    vs = vector_store or FakeVectorStore()
    emb = embedder or FakeEmbedder()
    uc = IngestOne(
        loaders=loaders if loaders is not None else {".txt": FakeLoader()},
        chunker=chunker or FakeChunker(),
        embedder=emb,
        vector_store=vs,
        collection_name="documents",
    )
    return uc, vs, emb


def test_ingest_one__unsupported_extension__returns_skip() -> None:
    uc, vs, _ = _make()
    result = uc(path="/x/file.png")
    assert result == IngestResult(
        path="/x/file.png",
        status=IngestStatus.SKIP,
        chunks_written=0,
        reason="unsupported_type: .png",
    )
    assert vs.calls == []


def test_ingest_one__loader_error__returns_fail_with_parse_error_reason() -> None:
    uc, vs, _ = _make(loaders={".txt": RaisingLoader()})
    result = uc(path="/x/file.txt")
    assert result.status == IngestStatus.FAIL
    assert result.reason == "parse_error: bad bytes"
    assert vs.calls == []


def test_ingest_one__embedder_error__returns_fail_with_embed_error_reason() -> None:
    uc, vs, _ = _make(embedder=FakeEmbedder(raise_err=True))
    result = uc(path="/x/file.txt")
    assert result.status == IngestStatus.FAIL
    assert result.reason == "embed_error: ollama down"
    # collection / upsert never reached
    assert vs.calls == []


def test_ingest_one__empty_document__returns_success_zero_chunks_no_upsert() -> None:
    uc, vs, emb = _make(chunker=FakeChunker(chunks=[]))
    result = uc(path="/x/file.txt")
    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_written == 0
    assert emb.calls == []
    assert vs.calls == []


def test_ingest_one__happy_path__calls_delete_then_upsert_with_chunk_metadata() -> None:
    chunks = [
        Chunk(id="a", source_path="/x/file.txt", ordinal=0, text="t0"),
        Chunk(id="b", source_path="/x/file.txt", ordinal=1, text="t1"),
    ]
    uc, vs, emb = _make(chunker=FakeChunker(chunks=chunks))
    result = uc(path="/x/file.txt")
    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_written == 2
    names = [c[0] for c in vs.calls]
    assert names == ["get_or_create_collection", "delete_by_source_path", "upsert"]
    upsert_kw = vs.calls[2][1]
    assert upsert_kw["ids"] == ["a", "b"]
    assert upsert_kw["documents"] == ["t0", "t1"]
    assert upsert_kw["metadatas"] == [
        {"source_path": "/x/file.txt", "ordinal": "0"},
        {"source_path": "/x/file.txt", "ordinal": "1"},
    ]
    assert emb.calls == [["t0", "t1"]]
