from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RunStatus(Enum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class ItemOutcome(Enum):
    INDEXED = "indexed"
    SKIPPED = "skipped"
    FAILED = "failed"
    FOLDER_MISSING = "folder_missing"


@dataclass(frozen=True, slots=True)
class IndexingRunItem:
    run_id: str
    path: str
    outcome: ItemOutcome
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class IndexingRun:
    id: str
    started_at: datetime
    finished_at: datetime | None
    status: RunStatus
    total: int
    processed: int
    skipped: int
    failed: int
    error_reason: str | None = None
