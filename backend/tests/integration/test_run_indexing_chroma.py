import shutil
import sqlite3
from collections.abc import Generator
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import override

import pytest

from local_rag.application.use_cases.ingest_one import IngestOne
from local_rag.application.use_cases.run_indexing import RunIndexing
from local_rag.domain.folder import Folder
from local_rag.domain.indexing_run import ItemOutcome, RunStatus
from local_rag.infrastructure.chunking.recursive_chunker import (
    RecursiveCharacterChunker,
)
from local_rag.infrastructure.clock import SystemClock
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.fs.filesystem_probe import FilesystemProbe
from local_rag.infrastructure.fs.filesystem_walker import default_walker
from local_rag.infrastructure.loaders.docx_loader import DocxLoader
from local_rag.infrastructure.loaders.markdown_loader import MarkdownLoader
from local_rag.infrastructure.loaders.pdf_loader import PdfLoader
from local_rag.infrastructure.loaders.txt_loader import TxtLoader
from local_rag.infrastructure.repositories.sqlite_folder_repository import (
    SqliteFolderRepository,
)
from local_rag.infrastructure.repositories.sqlite_indexing_run_repository import (
    SqliteIndexingRunRepository,
)
from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "loaders"
COLLECTION = "test_documents"
IndexingStack = tuple[
    Path,
    ChromaVectorStore,
    SqliteFolderRepository,
    SqliteIndexingRunRepository,
]


class StubEmbedder:
    def embed(self, *, texts: list[str]) -> list[list[float]]:
        return [[float(len(text)), 1.0, 0.0] for text in texts]


class FixedClock(SystemClock):
    @override
    def now(self) -> datetime:
        return datetime(2026, 5, 15, tzinfo=UTC)


class FailingIngestOneWrapper:
    def __init__(self, wrapped: IngestOne, *, fail_on_call: int) -> None:
        self._wrapped = wrapped
        self._fail_on_call = fail_on_call
        self._calls = 0

    def __call__(self, *, path: str, run_id: str | None = None):
        self._calls += 1
        if self._calls == self._fail_on_call:
            raise RuntimeError("disk full")
        return self._wrapped(path=path, run_id=run_id)


@pytest.fixture
def stack(tmp_path: Path) -> Generator[IndexingStack]:
    db_path = tmp_path / "data" / "app.sqlite3"
    run_migrations(db_path)
    vector_store = ChromaVectorStore(tmp_path / "chroma")
    folder_repo = SqliteFolderRepository(connect=lambda: connect(db_path))
    run_repo = SqliteIndexingRunRepository(connect=lambda: connect(db_path))
    try:
        yield db_path, vector_store, folder_repo, run_repo
    finally:
        vector_store.close()


def _ingest_one(vector_store: ChromaVectorStore) -> IngestOne:
    return IngestOne(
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
    )


def _run_indexing(
    *,
    folder_repo: SqliteFolderRepository,
    run_repo: SqliteIndexingRunRepository,
    vector_store: ChromaVectorStore,
    run_id: str,
    ingest_one: IngestOne | FailingIngestOneWrapper,
):
    return RunIndexing(
        folder_repository=folder_repo,
        filesystem_probe=FilesystemProbe(),
        walker=default_walker(),
        ingest_one=ingest_one,
        run_repository=run_repo,
        vector_store=vector_store,
        collection_name=COLLECTION,
        clock=FixedClock(),
        id_factory=lambda: run_id,
    )()


def _add_folder(folder_repo: SqliteFolderRepository, path: Path) -> None:
    folder_repo.add(
        folder=Folder(
            id=f"folder-{path.name}",
            path=str(path),
            added_at=datetime(2026, 5, 15, tzinfo=UTC),
        )
    )


def test_run_indexing__failed_run__leaves_no_queryable_vectors_from_that_run__ac_001_004_004(
    stack: IndexingStack, tmp_path: Path
) -> None:
    _, vector_store, folder_repo, run_repo = stack
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.txt").write_text("alpha document", encoding="utf-8")
    (docs / "b.txt").write_text("beta document", encoding="utf-8")
    _add_folder(folder_repo, docs)

    first = _run_indexing(
        folder_repo=folder_repo,
        run_repo=run_repo,
        vector_store=vector_store,
        run_id="run-1",
        ingest_one=_ingest_one(vector_store),
    )
    assert first.status == RunStatus.SUCCEEDED
    collection = vector_store.get_or_create_collection(name=COLLECTION)
    first_rows = collection.get(where={"run_id": "run-1"})
    assert len(first_rows["ids"]) == 2

    failing = FailingIngestOneWrapper(_ingest_one(vector_store), fail_on_call=2)
    second = _run_indexing(
        folder_repo=folder_repo,
        run_repo=run_repo,
        vector_store=vector_store,
        run_id="run-2",
        ingest_one=failing,
    )

    assert second.status == RunStatus.FAILED
    assert second.error_reason is not None and "disk full" in second.error_reason
    assert collection.get(where={"run_id": "run-2"})["ids"] == []
    assert len(collection.get(where={"run_id": "run-1"})["ids"]) == 2


def test_run_indexing__full_happy_path__persists_run_and_items(
    stack: IndexingStack, tmp_path: Path
) -> None:
    db_path, vector_store, folder_repo, run_repo = stack
    docs = tmp_path / "fixture_docs"
    docs.mkdir()
    for name in [
        "sample.txt",
        "sample.md",
        "sample.pdf",
        "sample.docx",
        "unsupported.png",
        "corrupted.pdf",
    ]:
        shutil.copy(FIXTURES / name, docs / name)
    _add_folder(folder_repo, docs)

    run = _run_indexing(
        folder_repo=folder_repo,
        run_repo=run_repo,
        vector_store=vector_store,
        run_id="run-happy",
        ingest_one=_ingest_one(vector_store),
    )

    assert run.status == RunStatus.SUCCEEDED
    assert run.total == 6
    assert run.processed == 4
    assert run.skipped == 1
    assert run.failed == 1
    assert run_repo.get(run_id="run-happy") == run

    with closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT path, outcome, reason FROM indexing_run_items WHERE run_id = ?",
            ("run-happy",),
        ).fetchall()

    outcomes = [ItemOutcome(row[1]) for row in rows]
    assert outcomes.count(ItemOutcome.INDEXED) == 4
    assert outcomes.count(ItemOutcome.SKIPPED) == 1
    assert outcomes.count(ItemOutcome.FAILED) == 1
    assert any(row[2] == "unsupported_type" for row in rows)
    assert any(str(row[2]).startswith("parse_error:") for row in rows)
