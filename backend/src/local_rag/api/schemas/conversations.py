from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ConversationSummaryResponse(BaseModel):
    id: str
    title: str
    last_message_at: datetime


class ConversationCitationResponse(BaseModel):
    source_filename: str
    snippet: str
    source_path: str
    chunk_id: str
    ordinal: int | None


class ConversationMessageResponse(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    status: Literal["complete", "stopped", "errored"]
    citations: list[ConversationCitationResponse] = Field(default_factory=list)


class ConversationDetailResponse(BaseModel):
    id: str
    created_at: datetime
    last_message_at: datetime
    messages: list[ConversationMessageResponse]
