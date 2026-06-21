"""Conversation request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import Field

from local_rag.api.schemas.base import ApiSchema


class ConversationSummaryResponse(ApiSchema):
    """Response with a summary of a conversation."""

    id: str
    title: str
    last_message_at: datetime


class ConversationCitationResponse(ApiSchema):
    """Response representing a citation in a conversation."""

    source_filename: str
    snippet: str
    source_path: str
    chunk_id: str
    ordinal: int | None


class ConversationMessageResponse(ApiSchema):
    """Response representing a message in a conversation."""

    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    status: Literal["complete", "stopped", "errored"]
    citations: list[ConversationCitationResponse] = Field(default_factory=list)


class ConversationDetailResponse(ApiSchema):
    """Response with full details of a conversation."""

    id: str
    created_at: datetime
    last_message_at: datetime
    messages: list[ConversationMessageResponse]
