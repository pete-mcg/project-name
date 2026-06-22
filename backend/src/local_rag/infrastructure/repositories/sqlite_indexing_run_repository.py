"""SQLite-backed indexing run repository."""

import sqlite3
from collections.abc import Callable
from datetime import datetime

from local_rag.domain.indexing_run import IndexingRun, IndexingRunItem, RunStatus

ConnectionFactory = Callable[[], sqlite3.Connection]


class SqliteIndexingRunRepository:
    """Persists and retrieves document indexing run metadata."""

    def __init__(self, connect: ConnectionFactory) -> None:
        """Initialize repository with database connection factory."""
        self._connect = connect

    def create(self, *, run: IndexingRun) -> None:
        """Save a new indexing run."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO indexing_runs(
                        id, started_at, finished_at, status, total, processed,
                        skipped, failed, error_reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run.id,
                        run.started_at.isoformat(),
                        run.finished_at.isoformat() if run.finished_at else None,
                        run.status.value,
                        run.total,
                        run.processed,
                        run.skipped,
                        run.failed,
                        run.error_reason,
                    ),
                )
        finally:
            conn.close()

    def update_counts(
        self, *, run_id: str, total: int, processed: int, skipped: int, failed: int
    ) -> None:
        """Update document processing counters for a run."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    UPDATE indexing_runs
                    SET total = ?, processed = ?, skipped = ?, failed = ?
                    WHERE id = ?
                    """,
                    (total, processed, skipped, failed, run_id),
                )
        finally:
            conn.close()

    def mark_succeeded(self, *, run_id: str, finished_at: datetime) -> None:
        """Mark a run as succeeded."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "UPDATE indexing_runs SET status = 'succeeded', finished_at = ? WHERE id = ?",
                    (finished_at.isoformat(), run_id),
                )
        finally:
            conn.close()

    def mark_failed(
        self, *, run_id: str, finished_at: datetime, error_reason: str
    ) -> None:
        """Mark a run as failed with an error reason."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    UPDATE indexing_runs
                    SET status = 'failed', finished_at = ?, error_reason = ?
                    WHERE id = ?
                    """,
                    (finished_at.isoformat(), error_reason, run_id),
                )
        finally:
            conn.close()

    def add_item(self, *, item: IndexingRunItem) -> None:
        """Record a document processing outcome for a run."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO indexing_run_items(run_id, path, outcome, reason)
                    VALUES (?, ?, ?, ?)
                    """,
                    (item.run_id, item.path, item.outcome.value, item.reason),
                )
        finally:
            conn.close()

    def get(self, *, run_id: str) -> IndexingRun | None:
        """Retrieve a run by ID."""
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT id, started_at, finished_at, status, total, processed,
                       skipped, failed, error_reason
                FROM indexing_runs
                WHERE id = ?
                """,
                (run_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return self._map_row(row)

    def latest(self) -> IndexingRun | None:
        """Retrieve the most recent indexing run."""
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT id, started_at, finished_at, status, total, processed,
                       skipped, failed, error_reason
                FROM indexing_runs
                ORDER BY started_at DESC, rowid DESC
                LIMIT 1
                """
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return self._map_row(row)

    @staticmethod
    def _map_row(row: sqlite3.Row) -> IndexingRun:
        """Convert a database row to an IndexingRun domain object."""
        return IndexingRun(
            id=row["id"],
            started_at=datetime.fromisoformat(row["started_at"]),
            finished_at=datetime.fromisoformat(row["finished_at"])
            if row["finished_at"]
            else None,
            status=RunStatus(row["status"]),
            total=row["total"],
            processed=row["processed"],
            skipped=row["skipped"],
            failed=row["failed"],
            error_reason=row["error_reason"],
        )
