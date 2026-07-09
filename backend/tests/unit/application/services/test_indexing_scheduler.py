import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime

from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.domain.indexing_run import IndexingRun, IndexingRunItem, RunStatus


class FakeRunRepo:
    def __init__(self) -> None:
        self.runs: dict[str, IndexingRun] = {}
        self.latest_run: IndexingRun | None = None

    def get(self, *, run_id: str) -> IndexingRun | None:
        return self.runs.get(run_id)

    def latest(self) -> IndexingRun | None:
        return self.latest_run

    def create(self, *, run: IndexingRun) -> None:
        self.runs[run.id] = run
        self.latest_run = run

    def update_counts(
        self, *, run_id: str, total: int, processed: int, skipped: int, failed: int
    ) -> None:
        if run_id in self.runs:
            self.runs[run_id] = replace(
                self.runs[run_id],
                total=total,
                processed=processed,
                skipped=skipped,
                failed=failed,
            )

    def mark_succeeded(self, *, run_id: str, finished_at: datetime) -> None:
        if run_id in self.runs:
            self.runs[run_id] = replace(
                self.runs[run_id], status=RunStatus.SUCCEEDED, finished_at=finished_at
            )
            self.latest_run = self.runs[run_id]

    def mark_failed(
        self, *, run_id: str, finished_at: datetime, error_reason: str
    ) -> None:
        if run_id in self.runs:
            self.runs[run_id] = replace(
                self.runs[run_id],
                status=RunStatus.FAILED,
                finished_at=finished_at,
                error_reason=error_reason,
            )
            self.latest_run = self.runs[run_id]

    def add_item(self, *, item: IndexingRunItem) -> None:
        pass


class ThreadedExecutor:
    def __init__(self) -> None:
        self.threads: list[threading.Thread] = []

    def __call__(self, fn: Callable[[], None]) -> None:
        thread = threading.Thread(target=fn)
        thread.start()
        self.threads.append(thread)

    def join(self) -> None:
        for thread in self.threads:
            thread.join(timeout=2)


def _run(run_id: str, status: RunStatus = RunStatus.RUNNING) -> IndexingRun:
    return IndexingRun(
        id=run_id,
        started_at=datetime(2026, 5, 15, tzinfo=UTC),
        finished_at=None,
        status=status,
        total=1,
        processed=0,
        skipped=0,
        failed=0,
    )


def test_indexing_scheduler__no_run_active__starts_run_when_idle() -> None:
    repo = FakeRunRepo()
    calls: list[str | None] = []

    def run_indexing(*, run_id: str | None = None) -> IndexingRun:
        calls.append(run_id)
        run = replace(
            _run(run_id or "missing"), status=RunStatus.SUCCEEDED, processed=1
        )
        repo.runs[run.id] = run
        repo.latest_run = run
        return run

    scheduler = IndexingScheduler(
        run_indexing=run_indexing,
        run_repository=repo,
        executor=lambda fn: fn(),
        id_factory=lambda: "run-1",
    )

    result = scheduler.start_if_idle()

    assert result.already_running is False
    assert result.run_id == "run-1"
    assert calls == ["run-1"]
    assert scheduler.is_running() is False


def test_indexing_scheduler__start_if_idle__returns_already_running_when_in_progress() -> (
    None
):
    repo = FakeRunRepo()
    started = threading.Event()
    release = threading.Event()

    def run_indexing(*, run_id: str | None = None) -> IndexingRun:
        run = _run(run_id or "missing")
        repo.runs[run.id] = run
        started.set()
        release.wait(timeout=2)
        done = replace(run, status=RunStatus.SUCCEEDED, processed=1)
        repo.runs[done.id] = done
        repo.latest_run = done
        return done

    executor = ThreadedExecutor()
    scheduler = IndexingScheduler(
        run_indexing=run_indexing,
        run_repository=repo,
        executor=executor,
        id_factory=lambda: "run-1",
    )

    first = scheduler.start_if_idle()
    assert started.wait(timeout=2)
    second = scheduler.start_if_idle()
    release.set()
    executor.join()

    assert first.already_running is False
    assert second.already_running is True
    assert second.run_id == first.run_id
    assert scheduler.is_running() is False


def test_indexing_scheduler__current_run_status__returns_active_run() -> None:
    repo = FakeRunRepo()
    started = threading.Event()
    release = threading.Event()

    def run_indexing(*, run_id: str | None = None) -> IndexingRun:
        run = _run(run_id or "missing")
        repo.runs[run.id] = run
        started.set()
        release.wait(timeout=2)
        return run

    executor = ThreadedExecutor()
    scheduler = IndexingScheduler(
        run_indexing=run_indexing,
        run_repository=repo,
        executor=executor,
        id_factory=lambda: "run-1",
    )

    scheduler.start_if_idle()
    assert started.wait(timeout=2)

    assert scheduler.current_run_status() == repo.runs["run-1"]

    release.set()
    executor.join()


def test_indexing_scheduler__current_run_status__falls_back_to_latest_when_idle() -> (
    None
):
    repo = FakeRunRepo()
    repo.latest_run = _run("latest", RunStatus.SUCCEEDED)

    def run_latest(*, run_id: str | None = None) -> IndexingRun:
        assert repo.latest_run is not None
        return repo.latest_run

    scheduler = IndexingScheduler(
        run_indexing=run_latest,
        run_repository=repo,
        executor=lambda fn: fn(),
    )

    assert scheduler.current_run_status() == repo.latest_run


def test_indexing_scheduler__completion__clears_current_even_on_error() -> None:
    repo = FakeRunRepo()
    calls = 0

    def run_indexing(*, run_id: str | None = None) -> IndexingRun:
        nonlocal calls
        calls += 1
        raise RuntimeError("boom")

    scheduler = IndexingScheduler(
        run_indexing=run_indexing,
        run_repository=repo,
        executor=lambda fn: fn(),
        id_factory=lambda: f"run-{calls + 1}",
    )

    first = scheduler.start_if_idle()
    second = scheduler.start_if_idle()

    assert first.already_running is False
    assert second.already_running is False
    assert calls == 2
