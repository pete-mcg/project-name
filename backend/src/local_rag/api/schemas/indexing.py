"""Indexing request and response schemas."""

from datetime import datetime
from typing import Literal

from local_rag.api.schemas.base import ApiSchema


class RunStatusResponse(ApiSchema):
    """Response with the status of an indexing run."""

    id: str
    status: Literal["running", "succeeded", "failed"]
    total: int
    processed: int
    skipped: int
    failed: int
    started_at: datetime
    finished_at: datetime | None
    error_reason: str | None


class AlreadyRunningResponse(ApiSchema):
    """Response indicating an indexing run is already in progress."""

    detail: str
    run_id: str


class DocumentCountResponse(ApiSchema):
    """Response with the count of queryable documents."""

    count: int
