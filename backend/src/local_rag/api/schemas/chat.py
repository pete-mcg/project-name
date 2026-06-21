"""Chat message request and event payload schemas."""

from typing import Literal

from pydantic import Field

from local_rag.api.schemas.base import ApiSchema


class ChatHistoryMessage(ApiSchema):
    """A message from chat history."""

    role: Literal["user", "assistant"]
    content: str


class ChatMessageRequest(ApiSchema):
    """Request to create a chat message and get an answer."""

    conversation_id: str | None = None
    question: str
    history: list[ChatHistoryMessage] = Field(default_factory=list)


class ChatTokenEventPayload(ApiSchema):
    """Event payload for a single token from the answer stream."""

    message_id: str
    token: str
    conversation_id: str | None = None


class ChatCitationEventPayload(ApiSchema):
    """Event payload for a citation in the answer."""

    message_id: str
    source_filename: str
    snippet: str
    source_path: str
    chunk_id: str
    ordinal: int | None


class ChatErrorEventPayload(ApiSchema):
    """Event payload for an error during message generation."""

    code: str
    message: str
    recoverable: bool
    hint: str | None = None


class ChatDoneEventPayload(ApiSchema):
    """Event payload indicating message generation is complete."""

    message_id: str
    status: Literal["complete", "stopped"]


class ChatWarningEventPayload(ApiSchema):
    """Event payload for a warning during message generation."""

    code: str
    message: str
