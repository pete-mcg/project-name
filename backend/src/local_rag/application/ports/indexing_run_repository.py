from datetime import datetime
from typing import Protocol

from local_rag.domain.indexing_run import IndexingRun, IndexingRunItem


class IndexingRunRepositoryPort(Protocol):
    def create(self, *, run: IndexingRun) -> None: ...

    def update_counts(
        self, *, run_id: str, total: int, processed: int, skipped: int, failed: int
    ) -> None: ...

    def mark_succeeded(self, *, run_id: str, finished_at: datetime) -> None: ...

    def mark_failed(self, *, run_id: str, finished_at: datetime, error_reason: str) -> None: ...

    def add_item(self, *, item: IndexingRunItem) -> None: ...

    def get(self, *, run_id: str) -> IndexingRun | None: ...
