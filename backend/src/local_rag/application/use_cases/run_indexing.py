"""Run the full indexing pipeline across all configured folders."""

import uuid
from collections.abc import Callable
from typing import Any, Protocol, TypedDict, cast

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from local_rag.application.ports.clock import ClockPort
from local_rag.application.ports.filesystem_walker import (
    FilesystemWalkerPort,
    SkippedFile,
)
from local_rag.application.ports.folder_repository import (
    FilesystemProbePort,
    FolderRepositoryPort,
)
from local_rag.application.ports.indexing_run_repository import (
    IndexingRunRepositoryPort,
)
from local_rag.application.ports.vector_store import SourceSnapshot, VectorStorePort
from local_rag.application.use_cases.ingest_one import IngestResult, IngestStatus
from local_rag.domain.indexing_run import (
    IndexingRun,
    IndexingRunItem,
    ItemOutcome,
    RunStatus,
)


class RunState(TypedDict):
    """State dictionary for the indexing workflow."""

    run_id: str
    folders: list[str]
    folder_errors: list[IndexingRunItem]
    files: list[str]
    file_skips: list[IndexingRunItem]
    processed: int
    skipped: int
    failed: int


class IngestOnePort(Protocol):
    """Protocol for ingesting a single file."""

    def __call__(self, *, path: str, run_id: str | None = None) -> IngestResult:
        """Ingest a single file."""
        ...


class RunIndexing:
    """Use case for running a complete indexing pass across all folders."""

    def __init__(
        self,
        *,
        folder_repository: FolderRepositoryPort,
        filesystem_probe: FilesystemProbePort,
        walker: FilesystemWalkerPort,
        ingest_one: IngestOnePort,
        run_repository: IndexingRunRepositoryPort,
        vector_store: VectorStorePort,
        collection_name: str,
        clock: ClockPort,
        id_factory: Callable[[], str] = lambda: str(uuid.uuid4()),
    ) -> None:
        """Initialize the indexing run orchestrator."""
        self._folder_repository = folder_repository
        self._filesystem_probe = filesystem_probe
        self._walker = walker
        self._ingest_one = ingest_one
        self._run_repository = run_repository
        self._vector_store = vector_store
        self._collection_name = collection_name
        self._clock = clock
        self._id_factory = id_factory
        self._snapshots: list[SourceSnapshot] = []

    def __call__(self, *, run_id: str | None = None) -> IndexingRun:
        """Execute the complete indexing pipeline and return the run result."""
        run_id = run_id or self._id_factory()
        self._snapshots = []
        self._run_repository.create(
            run=IndexingRun(
                id=run_id,
                started_at=self._clock.now(),
                finished_at=None,
                status=RunStatus.RUNNING,
                total=0,
                processed=0,
                skipped=0,
                failed=0,
            )
        )
        state: RunState = {
            "run_id": run_id,
            "folders": [
                folder.path for folder in self._folder_repository.list().folders
            ],
            "folder_errors": [],
            "files": [],
            "file_skips": [],
            "processed": 0,
            "skipped": 0,
            "failed": 0,
        }
        try:
            self._build_graph().invoke(state)
        except Exception as exc:
            collection = self._vector_store.get_or_create_collection(
                name=self._collection_name
            )
            self._vector_store.delete_by_run_id(collection, run_id=run_id)
            for snapshot in self._snapshots:
                self._vector_store.restore_snapshot(collection, snapshot=snapshot)
            self._run_repository.mark_failed(
                run_id=run_id,
                finished_at=self._clock.now(),
                error_reason=str(exc),
            )
            failed_run = self._run_repository.get(run_id=run_id)
            if failed_run is None:
                raise
            return failed_run

        self._run_repository.mark_succeeded(
            run_id=run_id, finished_at=self._clock.now()
        )
        succeeded_run = self._run_repository.get(run_id=run_id)
        if succeeded_run is None:
            raise RuntimeError(f"indexing run not found after completion: {run_id}")
        return succeeded_run

    def _build_graph(self) -> CompiledStateGraph[Any, None, Any, Any]:
        """Build the workflow graph for the indexing run."""
        graph = StateGraph(cast(Any, RunState))
        graph.add_node("discover", self._discover)
        graph.add_node("process", self._process)
        graph.add_node("finalize", self._finalize)
        graph.add_edge(START, "discover")
        graph.add_edge("discover", "process")
        graph.add_edge("process", "finalize")
        graph.add_edge("finalize", END)
        return graph.compile()

    def _discover(self, state: RunState) -> RunState:
        """Discover files in configured folders."""
        for folder_path in state["folders"]:
            if not self._filesystem_probe.is_readable_directory(path=folder_path):
                item = IndexingRunItem(
                    run_id=state["run_id"],
                    path=folder_path,
                    outcome=ItemOutcome.FOLDER_MISSING,
                    reason="folder_missing_or_unreadable",
                )
                state["folder_errors"].append(item)
                self._run_repository.add_item(item=item)
                continue

            result = self._walker.walk(folder_path=folder_path)
            state["files"].extend(result.supported_files)
            for skipped in result.skipped:
                item = self._map_skipped_file(state["run_id"], skipped)
                state["file_skips"].append(item)
                self._run_repository.add_item(item=item)

        state["skipped"] = sum(
            1 for item in state["file_skips"] if item.outcome == ItemOutcome.SKIPPED
        )
        state["failed"] = sum(
            1 for item in state["file_skips"] if item.outcome == ItemOutcome.FAILED
        )
        self._update_counts(state)
        return state

    def _process(self, state: RunState) -> RunState:
        """Ingest and index discovered files."""
        collection = self._vector_store.get_or_create_collection(
            name=self._collection_name
        )
        for path in state["files"]:
            self._snapshots.append(
                self._vector_store.snapshot_by_source_path(collection, source_path=path)
            )
            result = self._ingest_one(path=path, run_id=state["run_id"])
            if result.status == IngestStatus.SUCCESS:
                outcome = ItemOutcome.INDEXED
                reason = None
                state["processed"] += 1
            elif result.status == IngestStatus.SKIP:
                outcome = ItemOutcome.SKIPPED
                reason = result.reason
                state["skipped"] += 1
            else:
                outcome = ItemOutcome.FAILED
                reason = result.reason
                state["failed"] += 1
            self._run_repository.add_item(
                item=IndexingRunItem(
                    run_id=state["run_id"],
                    path=path,
                    outcome=outcome,
                    reason=reason,
                )
            )
            self._update_counts(state)
        return state

    def _finalize(self, state: RunState) -> RunState:
        """Finalize the indexing run."""
        return state

    def _update_counts(self, state: RunState) -> None:
        """Update progress counts in the run repository."""
        total = len(state["files"]) + len(state["file_skips"])
        self._run_repository.update_counts(
            run_id=state["run_id"],
            total=total,
            processed=state["processed"],
            skipped=state["skipped"],
            failed=state["failed"],
        )

    @staticmethod
    def _map_skipped_file(run_id: str, skipped: SkippedFile) -> IndexingRunItem:
        """Map a skipped file to an indexing run item with appropriate outcome."""
        if skipped.reason.startswith("parse_error:"):
            return IndexingRunItem(
                run_id=run_id,
                path=skipped.path,
                outcome=ItemOutcome.FAILED,
                reason=skipped.reason,
            )
        if skipped.reason.startswith("unsupported_type"):
            reason = "unsupported_type"
        else:
            reason = skipped.reason
        return IndexingRunItem(
            run_id=run_id,
            path=skipped.path,
            outcome=ItemOutcome.SKIPPED,
            reason=reason,
        )
