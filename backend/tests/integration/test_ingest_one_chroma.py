import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from local_rag.application.use_cases.ingest_one import IngestOne, IngestStatus
from local_rag.infrastructure.chunking.recursive_chunker import (
    RecursiveCharacterChunker,
)
from local_rag.infrastructure.loaders.docx_loader import DocxLoader
from local_rag.infrastructure.loaders.markdown_loader import MarkdownLoader
from local_rag.infrastructure.loaders.pdf_loader import PdfLoader
from local_rag.infrastructure.loaders.txt_loader import TxtLoader
from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "loaders"
COLLECTION = "test_documents"


class StubEmbedder:
    # Deterministic 3-dim vectors keyed on text length — unique enough for tests.
    def embed(self, *, texts: list[str]) -> list[list[float]]:
        return [[float(len(t)), 0.0, 0.0] for t in texts]


@pytest.fixture
def ingest_one(tmp_path: Path) -> Iterator[tuple[IngestOne, ChromaVectorStore]]:
    vector_store = ChromaVectorStore(tmp_path / "chroma")
    try:
        yield (
            IngestOne(
                loaders={
                    ".txt": TxtLoader(),
                    ".md": MarkdownLoader(),
                    ".pdf": PdfLoader(),
                    ".docx": DocxLoader(),
                },
                chunker=RecursiveCharacterChunker(),
                embedder=StubEmbedder(),
                vector_store=vector_store,
                collection_name=COLLECTION,
            ),
            vector_store,
        )
    finally:
        vector_store.close()


def _collection_rows(
    vector_store: ChromaVectorStore, source_path: str
) -> dict[str, Any]:
    coll = vector_store.get_or_create_collection(name=COLLECTION)
    return coll.get(where={"source_path": source_path})


def test_ingest_one__default_case__writes_vectors_queryable_in_collection(
    ingest_one: tuple[IngestOne, ChromaVectorStore],
) -> None:
    uc, vs = ingest_one
    path = str(FIXTURES / "sample.txt")
    result = uc(path=path)
    assert result.status == IngestStatus.SUCCESS
    assert result.chunks_written >= 1
    rows = _collection_rows(vs, path)
    assert len(rows["ids"]) >= 1
    assert rows["documents"][0].startswith(
        (FIXTURES / "sample.txt").read_text().split()[0]
    )


def test_ingest_one__same_file_reingested__keeps_vectors_deduplicated(
    ingest_one: tuple[IngestOne, ChromaVectorStore],
) -> None:
    uc, vs = ingest_one
    path = str(FIXTURES / "sample.txt")
    first = uc(path=path)
    second = uc(path=path)
    assert second.status == IngestStatus.SUCCESS
    rows = _collection_rows(vs, path)
    assert len(rows["ids"]) == first.chunks_written


def test_ingest_one__modified_file__replaces_vectors(
    ingest_one: tuple[IngestOne, ChromaVectorStore], tmp_path: Path
) -> None:
    uc, vs = ingest_one
    work = tmp_path / "doc.txt"
    shutil.copy(FIXTURES / "sample.txt", work)
    uc(path=str(work))
    work.write_text("brand new content lives here", encoding="utf-8")
    result = uc(path=str(work))
    assert result.status == IngestStatus.SUCCESS
    rows = _collection_rows(vs, str(work))
    assert len(rows["ids"]) >= 1
    assert all("brand new content" in doc for doc in rows["documents"])


def test_ingest_one__unsupported_extension__returns_skip_no_writes(
    ingest_one: tuple[IngestOne, ChromaVectorStore],
) -> None:
    uc, vs = ingest_one
    path = str(FIXTURES / "unsupported.png")
    result = uc(path=path)
    assert result.status == IngestStatus.SKIP
    assert result.reason is not None and "unsupported_type" in result.reason
    coll = vs.get_or_create_collection(name=COLLECTION)
    assert coll.count() == 0


def test_ingest_one__corrupted_pdf__returns_fail_no_writes(
    ingest_one: tuple[IngestOne, ChromaVectorStore],
) -> None:
    uc, vs = ingest_one
    path = str(FIXTURES / "corrupted.pdf")
    result = uc(path=path)
    assert result.status == IngestStatus.FAIL
    assert result.reason is not None and result.reason.startswith("parse_error:")
    coll = vs.get_or_create_collection(name=COLLECTION)
    assert coll.count() == 0
