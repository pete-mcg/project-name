"""Indexing API router for managing document indexing runs."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from local_rag.api.deps import get_indexing_scheduler, get_queryable_document_count
from local_rag.api.schemas.indexing import (
    AlreadyRunningResponse,
    DocumentCountResponse,
    RunStatusResponse,
)
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.domain.indexing_run import IndexingRun, RunStatus

router = APIRouter(prefix="/indexing", tags=["indexing"])

SchedulerDep = Annotated[IndexingScheduler, Depends(get_indexing_scheduler)]
QueryableDocumentCountDep = Annotated[int, Depends(get_queryable_document_count)]


def _status_response(run: IndexingRun) -> RunStatusResponse:
    """Convert an IndexingRun domain object to a response."""
    return RunStatusResponse(
        id=run.id,
        status=_status_value(run.status),
        total=run.total,
        processed=run.processed,
        skipped=run.skipped,
        failed=run.failed,
        started_at=run.started_at,
        finished_at=run.finished_at,
        error_reason=run.error_reason,
    )


def _status_value(status: RunStatus) -> Literal["running", "succeeded", "failed"]:
    match status:
        case RunStatus.RUNNING:
            return "running"
        case RunStatus.SUCCEEDED:
            return "succeeded"
        case RunStatus.FAILED:
            return "failed"


@router.post(
    "/runs", status_code=status.HTTP_201_CREATED, response_model=RunStatusResponse
)
def start_run(scheduler: SchedulerDep) -> RunStatusResponse | JSONResponse:
    """Start a new document indexing run."""
    result = scheduler.start_if_idle()
    if result.already_running:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=AlreadyRunningResponse(
                detail="indexing already running",
                run_id=result.run_id,
            ).model_dump(by_alias=True, mode="json"),
        )
    run = scheduler.current_run_status()
    if run is None:
        return RunStatusResponse(
            id=result.run_id,
            status="running",
            total=0,
            processed=0,
            skipped=0,
            failed=0,
            started_at=datetime.now(UTC),
            finished_at=None,
            error_reason=None,
        )
    return _status_response(run)


@router.get("/runs/current", response_model=RunStatusResponse)
def get_current_run(scheduler: SchedulerDep) -> RunStatusResponse:
    """Get the current or most recent indexing run status."""
    run = scheduler.current_run_status()
    if run is None:
        raise HTTPException(status_code=404, detail="no indexing runs yet")
    return _status_response(run)


@router.get("/documents/count", response_model=DocumentCountResponse)
def get_document_count(
    queryable_document_count: QueryableDocumentCountDep,
) -> DocumentCountResponse:
    """Get the count of queryable documents in the vector store."""
    return DocumentCountResponse(count=queryable_document_count)
