"""LLM API router for querying runtime status."""

from typing import Annotated

from fastapi import APIRouter, Depends

from local_rag.api.deps import get_llm_runtime_status_probe
from local_rag.api.schemas.llm import LlmStatusResponse
from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatusPort

router = APIRouter(prefix="/llm", tags=["llm"])

LlmRuntimeStatusProbeDep = Annotated[
    LlmRuntimeStatusPort, Depends(get_llm_runtime_status_probe)
]


@router.get("/status", response_model=LlmStatusResponse)
def get_llm_status(probe: LlmRuntimeStatusProbeDep) -> LlmStatusResponse:
    """Get LLM runtime status and available models."""
    status = probe.check()
    return LlmStatusResponse(
        reachable=status.reachable,
        models=list(status.models),
        start_command=status.start_command,
        error=status.error_detail,
    )
