import dataclasses
from datetime import UTC, datetime

import pytest

from local_rag.domain.indexing_run import (
    IndexingRun,
    IndexingRunItem,
    ItemOutcome,
    RunStatus,
)


def test_indexing_run__enum_values__match_sql_constraints() -> None:
    assert {status.value for status in RunStatus} == {"running", "succeeded", "failed"}
    assert {outcome.value for outcome in ItemOutcome} == {
        "indexed",
        "skipped",
        "failed",
        "folder_missing",
    }


def test_indexing_run__item__is_frozen() -> None:
    item = IndexingRunItem(
        run_id="run-1", path="/tmp/doc.txt", outcome=ItemOutcome.INDEXED
    )
    field_name = "path"

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(item, field_name, "/tmp/other.txt")


def test_indexing_run__default_case__roundtrip() -> None:
    started = datetime(2026, 5, 15, tzinfo=UTC)
    run = IndexingRun(
        id="run-1",
        started_at=started,
        finished_at=None,
        status=RunStatus.RUNNING,
        total=1,
        processed=0,
        skipped=0,
        failed=0,
    )

    assert run.id == "run-1"
    assert run.started_at == started
    assert run.status == RunStatus.RUNNING
