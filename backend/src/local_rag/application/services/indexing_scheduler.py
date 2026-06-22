"""Indexing scheduler service."""

import logging
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from local_rag.application.ports.indexing_run_repository import (
    IndexingRunRepositoryPort,
)
from local_rag.domain.indexing_run import IndexingRun

log = logging.getLogger(__name__)

RunIndexingFn = Callable[..., IndexingRun]
Executor = Callable[[Callable[[], None]], None]


@dataclass(frozen=True, slots=True)
class StartResult:
    """Result of starting an indexing run."""

    run_id: str
    already_running: bool


class IndexingScheduler:
    """Scheduler for running indexing tasks."""

    def __init__(
        self,
        *,
        run_indexing: RunIndexingFn,
        run_repository: IndexingRunRepositoryPort,
        executor: Executor,
        id_factory: Callable[[], str] = lambda: str(uuid.uuid4()),
    ) -> None:
        """Initialize the scheduler with indexing function and executor."""
        self._run_indexing = run_indexing
        self._run_repository = run_repository
        self._executor = executor
        self._id_factory = id_factory
        self._lock = threading.Lock()
        self._current_run_id: str | None = None

    def start_if_idle(self) -> StartResult:
        """Start a new indexing run if no run is currently active."""
        with self._lock:
            if self._current_run_id is not None:
                return StartResult(run_id=self._current_run_id, already_running=True)
            run_id = self._id_factory()
            self._current_run_id = run_id

        def run_and_clear() -> None:
            try:
                self._run_indexing(run_id=run_id)
            except Exception:
                log.exception("indexing scheduler task failed")
            finally:
                with self._lock:
                    if self._current_run_id == run_id:
                        self._current_run_id = None

        self._executor(run_and_clear)
        return StartResult(run_id=run_id, already_running=False)

    def is_running(self) -> bool:
        """Check if an indexing run is currently active."""
        with self._lock:
            return self._current_run_id is not None

    def current_run_status(self) -> IndexingRun | None:
        """Get the current run status or the latest completed run."""
        with self._lock:
            run_id = self._current_run_id
        if run_id is not None:
            run = self._run_repository.get(run_id=run_id)
            if run is not None:
                return run
        return self._run_repository.latest()
