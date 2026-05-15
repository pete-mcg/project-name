from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from local_rag.api.deps import get_indexing_scheduler
from local_rag.api.schemas.indexing import DocumentCountResponse, RunStatusResponse
from local_rag.application.services.indexing_scheduler import IndexingScheduler
from local_rag.domain.indexing_run import IndexingRun

router = APIRouter(prefix="/indexing", tags=["indexing"])

SchedulerDep = Annotated[IndexingScheduler, Depends(get_indexing_scheduler)]


def _status_response(run: IndexingRun) -> RunStatusResponse:
    return RunStatusResponse(
        id=run.id,
        status=run.status.value,
        total=run.total,
        processed=run.processed,
        skipped=run.skipped,
        failed=run.failed,
        started_at=run.started_at,
        finished_at=run.finished_at,
        error_reason=run.error_reason,
    )


@router.post("/runs", status_code=status.HTTP_201_CREATED, response_model=RunStatusResponse)
def start_run(scheduler: SchedulerDep) -> RunStatusResponse | JSONResponse:
    result = scheduler.start_if_idle()
    if result.already_running:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "indexing already running", "run_id": result.run_id},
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
    run = scheduler.current_run_status()
    if run is None:
        raise HTTPException(status_code=404, detail="no indexing runs yet")
    return _status_response(run)


@router.get("/documents/count", response_model=DocumentCountResponse)
def get_document_count(request: Request) -> DocumentCountResponse:
    settings = request.app.state.settings
    vector_store = request.app.state.vector_store
    collection = vector_store.get_or_create_collection(name=settings.chroma_collection)
    return DocumentCountResponse(count=vector_store.count_distinct_source_paths(collection))
