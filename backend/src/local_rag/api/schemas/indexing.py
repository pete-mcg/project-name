from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class RunStatusResponse(BaseModel):
    id: str
    status: Literal["running", "succeeded", "failed"]
    total: int
    processed: int
    skipped: int
    failed: int
    started_at: datetime
    finished_at: datetime | None
    error_reason: str | None


class AlreadyRunningResponse(BaseModel):
    detail: str
    run_id: str


class DocumentCountResponse(BaseModel):
    count: int
