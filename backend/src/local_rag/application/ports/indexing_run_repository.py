"""Indexing run repository infrastructure port."""

from datetime import datetime
from typing import Protocol

from local_rag.domain.indexing_run import IndexingRun, IndexingRunItem


class IndexingRunRepositoryPort(Protocol):
    """Persistence adapter for document indexing run records."""

    def create(self, *, run: IndexingRun) -> None:
        """Create a new indexing run."""
        ...

    def update_counts(
        self, *, run_id: str, total: int, processed: int, skipped: int, failed: int
    ) -> None:
        """Update processing counts for a run."""
        ...

    def mark_succeeded(self, *, run_id: str, finished_at: datetime) -> None:
        """Mark a run as successfully completed."""
        ...

    def mark_failed(
        self, *, run_id: str, finished_at: datetime, error_reason: str
    ) -> None:
        """Mark a run as failed with an error reason."""
        ...

    def add_item(self, *, item: IndexingRunItem) -> None:
        """Add a document processing result to a run."""
        ...

    def get(self, *, run_id: str) -> IndexingRun | None:
        """Retrieve an indexing run by ID."""
        ...

    def latest(self) -> IndexingRun | None:
        """Retrieve the most recent indexing run."""
        ...
