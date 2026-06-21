"""Settings request and response schemas."""

from local_rag.api.schemas.base import ApiSchema


class ChatModelResponse(ApiSchema):
    """Response with the currently selected chat model."""

    name: str


class ChatModelUpdateRequest(ApiSchema):
    """Request to update the selected chat model."""

    name: str


class AvailableChatModelsResponse(ApiSchema):
    """Response with available chat models from the LLM runtime."""

    reachable: bool
    models: list[str]
    start_command: str
