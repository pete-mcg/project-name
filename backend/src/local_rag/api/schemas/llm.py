"""LLM request and response schemas."""

from pydantic import BaseModel


class LlmStatusResponse(BaseModel):
    """Response with LLM runtime status and available models."""

    reachable: bool
    models: list[str]
    start_command: str
    error: str | None = None
