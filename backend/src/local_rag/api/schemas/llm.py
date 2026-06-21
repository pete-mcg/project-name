"""LLM request and response schemas."""

from local_rag.api.schemas.base import ApiSchema


class LlmStatusResponse(ApiSchema):
    """Response with LLM runtime status and available models."""

    reachable: bool
    models: list[str]
    start_command: str
    error: str | None = None
