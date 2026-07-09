from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Literal, TypedDict

import pytest

from local_rag.application.ports.filesystem_walker import SkippedFile, WalkResult
from local_rag.application.ports.folder_repository import FolderListResult
from local_rag.application.ports.vector_store import QueryResult, SourceSnapshot
from local_rag.application.use_cases.ingest_one import IngestResult, IngestStatus
from local_rag.application.use_cases.run_indexing import RunIndexing
from local_rag.domain.folder import Folder
from local_rag.domain.indexing_run import (
    IndexingRun,
    IndexingRunItem,
    ItemOutcome,
    RunStatus,
)

Collection = dict[str, str]


class CountsEvent(TypedDict):
    total: int
    processed: int
    skipped: int
    failed: int


RunRepoEvent = (
    tuple[Literal["create"], IndexingRun]
    | tuple[Literal["update_counts"], CountsEvent]
    | tuple[Literal["mark_succeeded"], str]
    | tuple[Literal["mark_failed"], str]
    | tuple[Literal["add_item"], IndexingRunItem]
)


class FakeClock:
    def __init__(self) -> None:
        self._now = datetime(2026, 5, 15, tzinfo=UTC)

    def now(self) -> datetime:
        value = self._now
        self._now += timedelta(seconds=1)
        return value


class FakeFolderRepo:
    def __init__(self, folders: list[Folder]) -> None:
        self._folders = folders

    def list(self) -> FolderListResult:
        return FolderListResult(folders=tuple(self._folders), recovery_failed=False)

    def add(self, *, folder: Folder) -> None:
        self._folders.append(folder)

    def get(self, *, folder_id: str) -> Folder | None:
        return next(
            (folder for folder in self._folders if folder.id == folder_id), None
        )

    def delete(self, *, folder_id: str) -> bool:
        before = len(self._folders)
        self._folders = [folder for folder in self._folders if folder.id != folder_id]
        return len(self._folders) < before


class FakeProbe:
    def __init__(self, readable: dict[str, bool]) -> None:
        self._readable = readable

    def is_readable_directory(self, *, path: str) -> bool:
        return self._readable.get(path, True)


class FakeWalker:
    def __init__(self, results: dict[str, WalkResult]) -> None:
        self.results = results
        self.walked: list[str] = []

    def walk(self, *, folder_path: str) -> WalkResult:
        self.walked.append(folder_path)
        return self.results[folder_path]


class FakeIngestOne:
    def __init__(
        self,
        results: dict[str, IngestResult],
        *,
        raise_on_call: int | None = None,
        error: Exception | None = None,
    ) -> None:
        self.results = results
        self.raise_on_call = raise_on_call
        self.error = error or RuntimeError("boom")
        self.calls: list[tuple[str, str | None]] = []

    def __call__(self, *, path: str, run_id: str | None = None) -> IngestResult:
        self.calls.append((path, run_id))
        if self.raise_on_call is not None and len(self.calls) == self.raise_on_call:
            raise self.error
        return self.results[path]


class FakeVectorStore:
    def __init__(self) -> None:
        self.deleted_run_ids: list[str] = []

    def get_or_create_collection(self, name: str) -> Collection:
        return {"name": name}

    def add(
        self,
        collection: Collection,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        pass

    def upsert(
        self,
        collection: Collection,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, str]],
    ) -> None:
        pass

    def delete_by_source_path(
        self, collection: Collection, *, source_path: str
    ) -> None:
        pass

    def delete_by_run_id(self, collection: Collection, *, run_id: str) -> None:
        self.deleted_run_ids.append(run_id)

    def snapshot_by_source_path(
        self, collection: Collection, *, source_path: str
    ) -> SourceSnapshot:
        return SourceSnapshot(ids=[], embeddings=[], documents=[], metadatas=[])

    def restore_snapshot(
        self, collection: Collection, *, snapshot: SourceSnapshot
    ) -> None:
        pass

    def count_distinct_source_paths(self, collection: Collection) -> int:
        return 0

    def query(
        self,
        collection: Collection,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> QueryResult:
        return QueryResult(ids=[], documents=[], distances=[], metadatas=[])


class FakeRunRepo:
    def __init__(self) -> None:
        self.runs: dict[str, IndexingRun] = {}
        self.items: list[IndexingRunItem] = []
        self.events: list[RunRepoEvent] = []

    def create(self, *, run: IndexingRun) -> None:
        self.runs[run.id] = run
        self.events.append(("create", run))

    def update_counts(
        self, *, run_id: str, total: int, processed: int, skipped: int, failed: int
    ) -> None:
        self.runs[run_id] = replace(
            self.runs[run_id],
            total=total,
            processed=processed,
            skipped=skipped,
            failed=failed,
        )
        self.events.append(
            (
                "update_counts",
                CountsEvent(
                    total=total,
                    processed=processed,
                    skipped=skipped,
                    failed=failed,
                ),
            )
        )

    def mark_succeeded(self, *, run_id: str, finished_at: datetime) -> None:
        self.runs[run_id] = replace(
            self.runs[run_id], status=RunStatus.SUCCEEDED, finished_at=finished_at
        )
        self.events.append(("mark_succeeded", run_id))

    def mark_failed(
        self, *, run_id: str, finished_at: datetime, error_reason: str
    ) -> None:
        self.runs[run_id] = replace(
            self.runs[run_id],
            status=RunStatus.FAILED,
            finished_at=finished_at,
            error_reason=error_reason,
        )
        self.events.append(("mark_failed", error_reason))

    def add_item(self, *, item: IndexingRunItem) -> None:
        self.items.append(item)
        self.events.append(("add_item", item))

    def get(self, *, run_id: str) -> IndexingRun | None:
        return self.runs.get(run_id)

    def latest(self) -> IndexingRun | None:
        if not self.runs:
            return None
        return next(reversed(self.runs.values()))


def _folder(path: str) -> Folder:
    return Folder(id=path, path=path, added_at=datetime(2026, 5, 15, tzinfo=UTC))


def _success(path: str) -> IngestResult:
    return IngestResult(path=path, status=IngestStatus.SUCCESS, chunks_written=1)


def _run(
    *,
    folders: list[Folder],
    walker_results: dict[str, WalkResult],
    readable: dict[str, bool] | None = None,
    ingest_results: dict[str, IngestResult] | None = None,
    ingest: FakeIngestOne | None = None,
) -> tuple[IndexingRun, FakeRunRepo, FakeVectorStore]:
    run_repo = FakeRunRepo()
    vector_store = FakeVectorStore()
    uc = RunIndexing(
        folder_repository=FakeFolderRepo(folders),
        filesystem_probe=FakeProbe(readable or {}),
        walker=FakeWalker(walker_results),
        ingest_one=ingest or FakeIngestOne(ingest_results or {}),
        run_repository=run_repo,
        vector_store=vector_store,
        collection_name="documents",
        clock=FakeClock(),
        id_factory=lambda: "run-1",
    )
    return uc(), run_repo, vector_store


def test_run_indexing__unsupported_files__are_skipped__ac_001_002_002() -> None:
    run, repo, _ = _run(
        folders=[_folder("/docs")],
        walker_results={
            "/docs": WalkResult(
                supported_files=("/docs/a.txt",),
                skipped=(
                    SkippedFile(path="/docs/image.png", reason="unsupported_type"),
                ),
            )
        },
        ingest_results={"/docs/a.txt": _success("/docs/a.txt")},
    )

    assert run.status == RunStatus.SUCCEEDED
    assert run.processed == 1
    assert run.skipped == 1
    assert run.total == 2
    assert any(
        item.path.endswith(".png") and item.outcome == ItemOutcome.SKIPPED
        for item in repo.items
    )


def test_run_indexing__corrupted_file__is_skipped_with_reason__ac_001_002_003() -> None:
    run, repo, _ = _run(
        folders=[_folder("/docs")],
        walker_results={
            "/docs": WalkResult(
                supported_files=(),
                skipped=(SkippedFile(path="/docs/bad.pdf", reason="parse_error: EOF"),),
            )
        },
    )

    assert run.status == RunStatus.SUCCEEDED
    assert run.failed == 1
    item = repo.items[0]
    assert item.outcome == ItemOutcome.FAILED
    assert item.reason is not None and item.reason.startswith("parse_error:")


def test_run_indexing__missing_folder_reported_and_run__continues__ac_001_003_004() -> (
    None
):
    run, repo, _ = _run(
        folders=[_folder("/missing"), _folder("/docs")],
        readable={"/missing": False, "/docs": True},
        walker_results={
            "/docs": WalkResult(supported_files=("/docs/a.txt",), skipped=())
        },
        ingest_results={"/docs/a.txt": _success("/docs/a.txt")},
    )

    assert run.status == RunStatus.SUCCEEDED
    assert run.processed == 1
    assert any(item.outcome == ItemOutcome.FOLDER_MISSING for item in repo.items)


def test_run_indexing__files_discovered__sets_progress_total__ac_001_004_001() -> None:
    _, repo, _ = _run(
        folders=[_folder("/docs")],
        walker_results={
            "/docs": WalkResult(supported_files=("/docs/a.txt",), skipped=())
        },
        ingest_results={"/docs/a.txt": _success("/docs/a.txt")},
    )

    first_indexed = next(
        i
        for i, event in enumerate(repo.events)
        if event[0] == "add_item" and event[1].outcome
    )
    discover_update = next(
        i
        for i, event in enumerate(repo.events)
        if event[0] == "update_counts" and event[1]["total"] == 1
    )
    assert discover_update < first_indexed


def test_run_indexing__successful_run_finishes__reports_summary_counts__ac_001_004_002() -> (
    None
):
    run, _, _ = _run(
        folders=[_folder("/docs")],
        walker_results={
            "/docs": WalkResult(
                supported_files=("/docs/a.txt", "/docs/b.txt", "/docs/c.txt"),
                skipped=(
                    SkippedFile(path="/docs/image.png", reason="unsupported_type"),
                    SkippedFile(path="/docs/bad.pdf", reason="parse_error: EOF"),
                ),
            )
        },
        ingest_results={
            "/docs/a.txt": _success("/docs/a.txt"),
            "/docs/b.txt": _success("/docs/b.txt"),
            "/docs/c.txt": _success("/docs/c.txt"),
        },
    )

    assert run.processed == 3
    assert run.skipped == 1
    assert run.failed == 1
    assert run.total == 5
    assert run.status == RunStatus.SUCCEEDED


def test_run_indexing__empty_folder__completes_without_error__ac_001_004_003() -> None:
    run, _, _ = _run(
        folders=[_folder("/docs")],
        walker_results={"/docs": WalkResult(supported_files=(), skipped=())},
    )

    assert run.total == 0
    assert run.processed == 0
    assert run.skipped == 0
    assert run.failed == 0
    assert run.status == RunStatus.SUCCEEDED
    assert run.error_reason is None


def test_run_indexing__catastrophic_failure__discards_partial_progress__ac_001_004_004() -> (
    None
):
    ingest = FakeIngestOne(
        {
            "/docs/a.txt": _success("/docs/a.txt"),
            "/docs/b.txt": _success("/docs/b.txt"),
        },
        raise_on_call=2,
        error=RuntimeError("disk full"),
    )

    run, repo, vector_store = _run(
        folders=[_folder("/docs")],
        walker_results={
            "/docs": WalkResult(
                supported_files=("/docs/a.txt", "/docs/b.txt"), skipped=()
            )
        },
        ingest=ingest,
    )

    assert vector_store.deleted_run_ids == ["run-1"]
    assert run.status == RunStatus.FAILED
    assert run.error_reason is not None and "disk full" in run.error_reason
    assert any(event == ("mark_failed", "disk full") for event in repo.events)


def test_run_indexing__run_id_kwarg__is_used_when_provided() -> None:
    run_repo = FakeRunRepo()
    uc = RunIndexing(
        folder_repository=FakeFolderRepo([_folder("/docs")]),
        filesystem_probe=FakeProbe({}),
        walker=FakeWalker({"/docs": WalkResult(supported_files=(), skipped=())}),
        ingest_one=FakeIngestOne({}),
        run_repository=run_repo,
        vector_store=FakeVectorStore(),
        collection_name="documents",
        clock=FakeClock(),
        id_factory=lambda: "factory-run",
    )

    run = uc(run_id="provided-run")

    assert run.id == "provided-run"
    assert "factory-run" not in run_repo.runs


@pytest.mark.parametrize(
    ("supported", "skipped_files", "ingest_results"),
    [
        ((), (), {}),
        (("/docs/a.txt",), (), {"/docs/a.txt": _success("/docs/a.txt")}),
        (
            ("/docs/a.txt",),
            (SkippedFile(path="/docs/image.png", reason="unsupported_type"),),
            {"/docs/a.txt": IngestResult("/docs/a.txt", IngestStatus.SKIP, 0, "empty")},
        ),
        (
            ("/docs/a.txt",),
            (SkippedFile(path="/docs/bad.pdf", reason="parse_error: EOF"),),
            {
                "/docs/a.txt": IngestResult(
                    "/docs/a.txt", IngestStatus.FAIL, 0, "embed_error"
                )
            },
        ),
    ],
)
def test_run_indexing__counts_recorded__keeps_processed_skipped_failed_equal_to_total(
    supported: tuple[str, ...],
    skipped_files: tuple[SkippedFile, ...],
    ingest_results: dict[str, IngestResult],
) -> None:
    run, _, _ = _run(
        folders=[_folder("/docs")],
        walker_results={
            "/docs": WalkResult(supported_files=supported, skipped=skipped_files)
        },
        ingest_results=ingest_results,
    )

    assert run.processed + run.skipped + run.failed == run.total
