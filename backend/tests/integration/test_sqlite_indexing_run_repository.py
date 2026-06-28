from datetime import UTC, datetime, timedelta
from pathlib import Path

from local_rag.domain.indexing_run import IndexingRun, RunStatus
from local_rag.infrastructure.db.migrator import run_migrations
from local_rag.infrastructure.db.sqlite import connect
from local_rag.infrastructure.repositories.sqlite_indexing_run_repository import (
    SqliteIndexingRunRepository,
)


def _repo(tmp_path: Path) -> SqliteIndexingRunRepository:
    db_path = tmp_path / "data" / "app.sqlite3"
    run_migrations(db_path)
    return SqliteIndexingRunRepository(connect=lambda: connect(db_path))


def _run(run_id: str, started_at: datetime) -> IndexingRun:
    return IndexingRun(
        id=run_id,
        started_at=started_at,
        finished_at=None,
        status=RunStatus.RUNNING,
        total=0,
        processed=0,
        skipped=0,
        failed=0,
    )


def test_sqlite_indexing_run_repository__latest__returns_none_when_empty(
    tmp_path: Path,
) -> None:
    assert _repo(tmp_path).latest() is None


def test_sqlite_indexing_run_repository__latest__returns_newest_run_by_started_at(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    base = datetime(2026, 5, 15, tzinfo=UTC)
    old = _run("old", base)
    new = _run("new", base + timedelta(seconds=1))
    repo.create(run=old)
    repo.create(run=new)

    assert repo.latest() == new
