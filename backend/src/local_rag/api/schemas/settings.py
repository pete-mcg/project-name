"""Settings request and response schemas."""

from pydantic import BaseModel


class ChatModelResponse(BaseModel):
    """Response with the currently selected chat model."""

    name: str


class ChatModelUpdateRequest(BaseModel):
    """Request to update the selected chat model."""

    name: str


class AvailableChatModelsResponse(BaseModel):
    """Response with available chat models from the LLM runtime."""

    reachable: bool
    models: list[str]
    start_command: str
